"""Dependency extraction service."""
from pathlib import Path

from sqlalchemy.orm import Session

from app.models import Symbol, DependencyEdge, EdgeType, File
from app.analysis.language_adapters.adapter import get_language_adapter


class DependencyExtractionService:
    """Service for extracting dependencies between symbols."""

    @staticmethod
    def extract_imports_from_file(file_record: File, file_path: Path) -> list[dict]:
        """Extract imports from a single file.

        Args:
            file_record: File database record
            file_path: Path to the file on disk

        Returns:
            List of import dictionaries with keys: module, source (line number)
        """
        try:
            content = file_path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            return []

        adapter = get_language_adapter(file_record.language)
        if adapter is None:
            return []

        return adapter.extract_imports(file_path, content)

    @staticmethod
    def create_import_edges(db: Session, scan, repo_path: Path, progress_callback=None) -> int:
        """Create import dependency edges for all files in a scan.

        Args:
            db: Database session
            scan: Scan record
            repo_path: Path to repository root
            progress_callback: Optional callback(index, total, rel_path, edges_created)

        Returns:
            Total number of edges created
        """
        edges_created = 0

        # Get all files from this scan
        files = db.query(File).filter(File.scan_id == scan.id).all()
        total_files = len(files)

        # Build a map of file paths to File records for resolution (normalized POSIX)
        file_map = {Path(file_record.path).as_posix(): file_record for file_record in files}

        for idx, file_record in enumerate(files, start=1):
            file_path = repo_path / file_record.path

            if not file_path.exists():
                if progress_callback:
                    progress_callback(idx, total_files, Path(file_record.path).as_posix(), edges_created)
                continue

            # Extract imports from file
            imports = DependencyExtractionService.extract_imports_from_file(
                file_record, file_path
            )

            # For each import, try to find matching files/symbols in the repo
            for import_info in imports:
                module_name = import_info["module"]

                # Try to resolve the import to a file in this repository
                resolved_file_path = DependencyExtractionService._resolve_import(
                    module_name,
                    file_record,
                    repo_path,
                )

                if resolved_file_path:
                    try:
                        resolved_rel_path = Path(resolved_file_path).relative_to(repo_path).as_posix()
                    except ValueError:
                        continue

                    if resolved_rel_path in file_map:
                        target_file = file_map[resolved_rel_path]
                        imported_name = import_info.get("imported_name")

                        # Try to find target symbol matching imported name
                        target_symbol = None
                        if imported_name and target_file.symbols:
                            target_symbol = next(
                                (s for s in target_file.symbols if s.name == imported_name),
                                None
                            )
                        if not target_symbol and target_file.symbols:
                            target_symbol = target_file.symbols[0]

                        # Try to find source symbol in file_record enclosing line number
                        source_symbol = None
                        line_no = import_info.get("source", 0)
                        if file_record.symbols:
                            source_symbol = next(
                                (s for s in file_record.symbols if s.line_start <= line_no <= s.line_end),
                                None
                            )
                            if not source_symbol:
                                source_symbol = file_record.symbols[0]

                        edge = DependencyEdge(
                            scan_id=scan.id,
                            source_symbol_id=source_symbol.id if source_symbol else None,
                            target_symbol_id=target_symbol.id if target_symbol else None,
                            edge_type=EdgeType.IMPORT,
                        )
                        db.add(edge)
                        edges_created += 1

            if progress_callback:
                progress_callback(idx, total_files, Path(file_record.path).as_posix(), edges_created)

        db.commit()

        return edges_created

    @staticmethod
    def _resolve_import(module_name: str, from_file: File, repo_path: Path) -> Path | None:
        """Try to resolve an import to a file path.

        Args:
            module_name: Import module name
            from_file: File that imports
            repo_path: Repository root

        Returns:
            Path to resolved file or None
        """
        from_file_path = repo_path / from_file.path

        if module_name.startswith("."):
            # Relative import - resolve relative to current file's directory
            from_dir = from_file_path.parent

            # Count the number of leading dots
            level = 0
            for char in module_name:
                if char == ".":
                    level += 1
                else:
                    break

            # Go up directories based on dot count
            target_dir = from_dir
            for _ in range(level - 1):
                target_dir = target_dir.parent
                if not target_dir.is_relative_to(repo_path):
                    return None

            remaining = module_name[level:].strip(".")

            if not remaining:
                init_file = target_dir / "__init__.py"
                if init_file.exists():
                    return init_file
                return None

            if from_file.language == "python":
                parts = remaining.split(".")
                for i in range(len(parts), 0, -1):
                    prefix_parts = parts[:i]
                    cand = target_dir / ("/".join(prefix_parts) + ".py")
                    if cand.exists() and cand.is_relative_to(repo_path):
                        return cand
                    cand_init = target_dir / "/".join(prefix_parts) / "__init__.py"
                    if cand_init.exists() and cand_init.is_relative_to(repo_path):
                        return cand_init

            elif from_file.language in ("javascript", "typescript"):
                for ext in [".js", ".ts", ".jsx", ".tsx"]:
                    cand = (target_dir / f"{remaining}{ext}").resolve()
                    if cand.exists() and cand.is_relative_to(repo_path):
                        return cand
                    cand_init = (target_dir / remaining / f"index{ext}").resolve()
                    if cand_init.exists() and cand_init.is_relative_to(repo_path):
                        return cand_init

            return None

        # Absolute import - try to resolve from repo root or package root
        if from_file.language == "python":
            parts = module_name.split(".")
            roots_to_check = [repo_path]
            
            # Check ancestor folders of from_file (e.g. backend/, src/)
            curr = from_file_path.parent
            while curr != repo_path and curr.is_relative_to(repo_path):
                if curr not in roots_to_check:
                    roots_to_check.append(curr)
                curr = curr.parent

            # Also check common source folder subdirectories
            for sub in ["src", "backend", "app", "lib", "packages"]:
                sub_path = repo_path / sub
                if sub_path.is_dir() and sub_path not in roots_to_check:
                    roots_to_check.append(sub_path)

            for root in roots_to_check:
                for i in range(len(parts), 0, -1):
                    prefix_parts = parts[:i]
                    cand = root / ("/".join(prefix_parts) + ".py")
                    if cand.exists() and cand.is_relative_to(repo_path):
                        return cand
                    cand_init = root / "/".join(prefix_parts) / "__init__.py"
                    if cand_init.exists() and cand_init.is_relative_to(repo_path):
                        return cand_init

        elif from_file.language in ("javascript", "typescript"):
            clean_name = module_name.lstrip("./").lstrip("/")
            roots_to_check = [repo_path]
            curr = from_file_path.parent
            while curr != repo_path and curr.is_relative_to(repo_path):
                if curr not in roots_to_check:
                    roots_to_check.append(curr)
                curr = curr.parent
            for sub in ["src", "frontend", "client", "packages"]:
                sub_path = repo_path / sub
                if sub_path.is_dir() and sub_path not in roots_to_check:
                    roots_to_check.append(sub_path)

            for root in roots_to_check:
                for ext in [".js", ".ts", ".jsx", ".tsx"]:
                    cand = (root / f"{clean_name}{ext}").resolve()
                    if cand.exists() and cand.is_relative_to(repo_path):
                        return cand
                    cand_init = (root / clean_name / f"index{ext}").resolve()
                    if cand_init.exists() and cand_init.is_relative_to(repo_path):
                        return cand_init

        return None
