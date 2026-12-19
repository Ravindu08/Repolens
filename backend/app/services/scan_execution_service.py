"""Scan execution service - orchestrates the complete analysis pipeline."""
import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from sqlalchemy.orm import Session

from app.models import Repository, Scan, ScanStatus, File
from app.services.repository_service import RepositoryIngestionService
from app.services.scan_progress import reset_scan_progress, update_scan_progress
from app.analysis.symbol_extraction.service import SymbolExtractionService
from app.analysis.dependency_extraction.service import DependencyExtractionService


# Maximum file size to analyze (10 MB)
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024

# Directories to ignore
IGNORED_DIRS = {
    ".git",
    ".gitignore",
    "node_modules",
    "venv",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    "dist",
    "build",
    ".next",
    ".egg-info",
    ".tox",
    ".mypy_cache",
    ".ruff_cache",
    "coverage",
    ".vscode",
    ".idea",
    "vendor",
    ".github",
}

# File extensions to analyze
SUPPORTED_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
}


class ScanExecutionService:
    """Orchestrates repository scanning and analysis."""

    @staticmethod
    def execute_scan(db: Session, repository_id: int, commit_sha: Optional[str] = None) -> Scan:
        """Execute a complete repository scan.

        Args:
            db: Database session
            repository_id: Repository ID to scan
            commit_sha: Optional commit SHA (currently ignored, scans latest)

        Returns:
            Completed Scan record

        Raises:
            ValueError: If repository not found
        """
        # Get repository
        repo = db.query(Repository).filter(Repository.id == repository_id).first()
        if not repo:
            raise ValueError(f"Repository {repository_id} not found")

        # Create scan record
        scan = Scan(
            repository_id=repository_id,
            commit_sha=commit_sha or "HEAD",
            status=ScanStatus.PENDING,
        )
        db.add(scan)
        db.commit()
        db.refresh(scan)

        temp_repo_path = None

        try:
            # Initialize live progress tracking
            reset_scan_progress(repository_id, repo.name)

            # Update scan status to in progress
            scan.status = ScanStatus.IN_PROGRESS
            scan.started_at = datetime.utcnow()
            db.commit()

            # Clone repository
            update_scan_progress(
                repository_id,
                stage="cloning",
                message=f"Cloning {repo.name} from GitHub...",
            )
            temp_repo_path = ScanExecutionService._clone_repository(repo.github_url)

            # Discover and analyze files
            update_scan_progress(
                repository_id,
                stage="discovering",
                message="Discovering supported source files...",
            )
            ScanExecutionService._discover_and_analyze_files(db, scan, repo, temp_repo_path)

            # Extract symbols
            update_scan_progress(
                repository_id,
                stage="extracting_symbols",
                total_files=scan.analyzed_files or scan.total_files or 0,
                scanned_files=0,
                message="Parsing AST & extracting symbols...",
            )
            total_symbols = SymbolExtractionService.extract_symbols_from_scan(
                db,
                scan,
                temp_repo_path,
                progress_callback=lambda idx, total, rel_path, syms: update_scan_progress(
                    repository_id,
                    stage="extracting_symbols",
                    current_file=rel_path,
                    scanned_files=idx,
                    total_files=total,
                    symbols_found=syms,
                    recent_file=rel_path,
                    message=f"Parsing AST: {rel_path}",
                ),
            )
            scan.total_symbols = total_symbols

            # Extract dependencies
            update_scan_progress(
                repository_id,
                stage="building_graph",
                scanned_files=0,
                message="Resolving imports & building dependency graph...",
            )
            total_deps = DependencyExtractionService.create_import_edges(
                db,
                scan,
                temp_repo_path,
                progress_callback=lambda idx, total, rel_path, edges: update_scan_progress(
                    repository_id,
                    stage="building_graph",
                    current_file=rel_path,
                    scanned_files=idx,
                    total_files=total,
                    dependencies_found=edges,
                    recent_file=rel_path,
                    message=f"Linking dependencies: {rel_path}",
                ),
            )
            scan.total_dependencies = total_deps

            # Mark scan as completed
            scan.status = ScanStatus.COMPLETED
            scan.completed_at = datetime.utcnow()
            repo.last_scanned_at = datetime.utcnow()
            update_scan_progress(
                repository_id,
                status="completed",
                stage="completed",
                current_file=None,
                message="Scan completed successfully!",
            )

        except Exception as e:
            # Mark scan as failed and log error
            scan.status = ScanStatus.FAILED
            scan.error_message = str(e)
            scan.completed_at = datetime.utcnow()
            update_scan_progress(
                repository_id,
                status="failed",
                stage="failed",
                message=f"Scan failed: {str(e)}",
            )

        finally:
            # Clean up temporary directory
            if temp_repo_path and temp_repo_path.exists():
                RepositoryIngestionService.cleanup_repo(temp_repo_path)

        db.commit()
        db.refresh(scan)

        return scan

    @staticmethod
    def _clone_repository(github_url: str) -> Path:
        """Clone a GitHub repository using git command.

        Args:
            github_url: GitHub repository URL

        Returns:
            Path to cloned repository

        Raises:
            RuntimeError: If cloning fails
        """
        import tempfile

        temp_dir = Path(tempfile.mkdtemp())

        try:
            # Use --depth 1 to clone only the latest commit (faster, smaller)
            # Use --single-branch to clone only the default branch
            result = subprocess.run(
                [
                    "git",
                    "clone",
                    "--depth",
                    "1",
                    "--single-branch",
                    github_url,
                    str(temp_dir),
                ],
                capture_output=True,
                text=True,
                timeout=300,  # 5 minute timeout
            )

            if result.returncode != 0:
                raise RuntimeError(f"Git clone failed: {result.stderr}")

            return temp_dir

        except subprocess.TimeoutExpired:
            RepositoryIngestionService.cleanup_repo(temp_dir)
            raise RuntimeError("Repository cloning timed out (>5 minutes)")
        except Exception as e:
            if temp_dir.exists():
                RepositoryIngestionService.cleanup_repo(temp_dir)
            raise RuntimeError(f"Failed to clone repository: {e}")

    @staticmethod
    def _discover_and_analyze_files(
        db: Session, scan: Scan, repo: Repository, repo_path: Path
    ) -> None:
        """Discover and analyze all relevant files in repository.

        Args:
            db: Database session
            scan: Scan record
            repo: Repository record
            repo_path: Path to repository root
        """
        files_to_analyze = ScanExecutionService._get_files_to_analyze(repo_path)
        languages = set()

        scan.total_files = len(files_to_analyze)

        for file_path in files_to_analyze:
            try:
                # Check file size
                file_size = file_path.stat().st_size
                if file_size > MAX_FILE_SIZE_BYTES:
                    scan.skipped_files += 1
                    continue

                # Get relative path from repo root
                rel_path = str(file_path.relative_to(repo_path))

                # Determine language
                language = RepositoryIngestionService.get_language(str(file_path))
                if language == "unknown":
                    scan.skipped_files += 1
                    continue

                languages.add(language)

                # Create File record
                file_record = File(
                    repository_id=repo.id,
                    scan_id=scan.id,
                    path=rel_path,
                    language=language,
                    size=file_size,
                )
                db.add(file_record)
                scan.analyzed_files += 1

            except Exception as e:
                # Log and continue on individual file errors
                scan.skipped_files += 1
                continue

        # Store detected languages
        scan.languages_detected = ",".join(sorted(languages))
        db.commit()

    @staticmethod
    def _get_files_to_analyze(repo_path: Path) -> list[Path]:
        """Get list of files to analyze in repository.

        Args:
            repo_path: Path to repository root

        Returns:
            List of file paths to analyze
        """
        files = []

        try:
            for file_path in repo_path.rglob("*"):
                if not file_path.is_file():
                    continue

                # Check if file extension is supported
                if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                    continue

                # Check if file is in ignored directory
                if ScanExecutionService._should_skip_path(file_path, repo_path):
                    continue

                files.append(file_path)

        except Exception:
            # Return what we've found so far if enumeration fails
            pass

        return sorted(files)

    @staticmethod
    def _should_skip_path(path: Path, root: Path) -> bool:
        """Check if path should be skipped during scan.

        Args:
            path: Path to check
            root: Root directory of repo

        Returns:
            True if path should be skipped
        """
        try:
            rel_path = path.relative_to(root)
            for part in rel_path.parts:
                if part in IGNORED_DIRS:
                    return True
        except ValueError:
            # Path is not relative to root
            return True

        return False
