"""Symbol extraction service."""
from pathlib import Path

from sqlalchemy.orm import Session

from app.models import File, Symbol, SymbolType
from app.analysis.language_adapters.adapter import get_language_adapter


class SymbolExtractionService:
    """Service for extracting symbols from source code files."""

    @staticmethod
    def extract_symbols_from_file(db: Session, file_record: File, file_path: Path) -> list[Symbol]:
        """Extract symbols from a single file.

        Args:
            db: Database session
            file_record: File database record
            file_path: Path to the file on disk

        Returns:
            List of extracted Symbol records
        """
        try:
            content = file_path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            # Skip files that can't be read as text
            return []

        # Get adapter for the file's language
        adapter = get_language_adapter(file_record.language)
        if adapter is None:
            return []

        # Extract symbols using the adapter
        symbol_dicts = adapter.extract_symbols(file_path, content)

        # Create Symbol records
        symbol_records = []
        parent_symbols = {}  # Map of parent_name to Symbol record for methods

        # First pass: create top-level symbols (functions and classes)
        for symbol_dict in symbol_dicts:
            if symbol_dict.get("parent_name") is None:
                symbol_type = SymbolType(symbol_dict["type"])

                symbol_record = Symbol(
                    file_id=file_record.id,
                    scan_id=file_record.scan_id,
                    name=symbol_dict["name"],
                    type=symbol_type,
                    line_start=symbol_dict["line_start"],
                    line_end=symbol_dict["line_end"],
                    parent_id=None,
                )

                db.add(symbol_record)
                symbol_records.append(symbol_record)
                parent_symbols[symbol_dict["name"]] = symbol_record

        # Commit to assign IDs to parent symbols
        db.flush()

        # Second pass: create child symbols (methods)
        for symbol_dict in symbol_dicts:
            parent_name = symbol_dict.get("parent_name")
            if parent_name is not None:
                parent = parent_symbols.get(parent_name)
                if parent is None:
                    continue

                symbol_type = SymbolType(symbol_dict["type"])

                symbol_record = Symbol(
                    file_id=file_record.id,
                    scan_id=file_record.scan_id,
                    name=symbol_dict["name"],
                    type=symbol_type,
                    line_start=symbol_dict["line_start"],
                    line_end=symbol_dict["line_end"],
                    parent_id=parent.id,
                )

                db.add(symbol_record)
                symbol_records.append(symbol_record)

        db.commit()

        return symbol_records

    @staticmethod
    def extract_symbols_from_scan(db: Session, scan, repo_path: Path, progress_callback=None) -> int:
        """Extract symbols from all files in a scan.

        Args:
            db: Database session
            scan: Scan record
            repo_path: Path to repository root
            progress_callback: Optional callback(index, total, rel_path, total_symbols)

        Returns:
            Total number of symbols extracted
        """
        from app.models import File

        total_symbols = 0

        # Get all files from this scan
        files = db.query(File).filter(File.scan_id == scan.id).all()
        total_files = len(files)

        for idx, file_record in enumerate(files, start=1):
            file_path = repo_path / file_record.path

            if file_path.exists():
                symbols = SymbolExtractionService.extract_symbols_from_file(
                    db, file_record, file_path
                )
                total_symbols += len(symbols)

            if progress_callback:
                progress_callback(idx, total_files, Path(file_record.path).as_posix(), total_symbols)

        return total_symbols
