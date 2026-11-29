"""Repository ingestion service."""
import os
import shutil
import tempfile
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from sqlalchemy.orm import Session

from app.models import Repository, Scan, ScanStatus, File
from app.analysis.language_adapters.adapter import get_language_adapter


# Directories to ignore during scanning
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
    ".egg-info",
    ".tox",
    ".mypy_cache",
    ".ruff_cache",
    "coverage",
    ".vscode",
    ".idea",
}

# File extensions to analyze
SUPPORTED_EXTENSIONS = {
    ".py",
    ".js",
    ".ts",
    ".tsx",
    ".jsx",
}


class RepositoryIngestionService:
    """Service for ingesting GitHub repositories."""

    @staticmethod
    def parse_github_url(url: str) -> tuple[str, str]:
        """Extract owner and repo name from GitHub URL.

        Args:
            url: GitHub URL (e.g., https://github.com/owner/repo)

        Returns:
            Tuple of (owner, repo_name)

        Raises:
            ValueError: If URL is not a valid GitHub URL
        """
        parsed = urlparse(url)

        # Validate it's a GitHub URL
        if parsed.netloc not in ("github.com", "www.github.com"):
            raise ValueError(f"Not a GitHub URL: {url}")

        # Extract path components
        parts = parsed.path.strip("/").split("/")
        if len(parts) < 2:
            raise ValueError(f"Invalid GitHub URL format: {url}")

        owner = parts[0]
        repo_name = parts[1].rstrip(".git")

        if not owner or not repo_name:
            raise ValueError(f"Invalid GitHub URL format: {url}")

        return owner, repo_name

    @staticmethod
    def get_language(file_path: str) -> str:
        """Determine language from file extension.

        Args:
            file_path: Path to the file

        Returns:
            Language identifier
        """
        ext = Path(file_path).suffix.lower()

        if ext == ".py":
            return "python"
        elif ext in (".js", ".jsx"):
            return "javascript"
        elif ext in (".ts", ".tsx"):
            return "typescript"
        else:
            return "unknown"

    @staticmethod
    def should_skip_path(path: Path, root: Path) -> bool:
        """Check if path should be skipped during scan.

        Args:
            path: Path to check
            root: Root directory of repo

        Returns:
            True if path should be skipped
        """
        # Check if any part of the path is in ignored directories
        for part in path.relative_to(root).parts:
            if part in IGNORED_DIRS:
                return True

        return False

    @staticmethod
    def get_files_to_analyze(repo_path: Path) -> list[Path]:
        """Get list of files to analyze in repository.

        Args:
            repo_path: Path to repository root

        Returns:
            List of file paths to analyze
        """
        files = []

        for file_path in repo_path.rglob("*"):
            if file_path.is_file() and file_path.suffix in SUPPORTED_EXTENSIONS:
                if not RepositoryIngestionService.should_skip_path(file_path, repo_path):
                    files.append(file_path)

        return sorted(files)

    @staticmethod
    def clone_repository(github_url: str) -> Path:
        """Clone a GitHub repository to a temporary directory.

        Args:
            github_url: GitHub repository URL

        Returns:
            Path to the cloned repository

        Raises:
            RuntimeError: If cloning fails
        """
        try:
            import git
        except ImportError:
            raise RuntimeError("GitPython is required for repository cloning")

        temp_dir = Path(tempfile.mkdtemp())

        try:
            git.Repo.clone_from(github_url, str(temp_dir), depth=1)
            return temp_dir
        except Exception as e:
            shutil.rmtree(temp_dir)
            raise RuntimeError(f"Failed to clone repository: {e}")

    @staticmethod
    def cleanup_repo(repo_path: Path) -> None:
        """Clean up temporary repository directory safely across all platforms.

        Args:
            repo_path: Path to repository to clean up
        """
        if not repo_path.exists():
            return

        def _on_rm_error(func, path, exc_info):
            try:
                import stat
                os.chmod(path, stat.S_IWRITE)
                func(path)
            except Exception:
                pass

        try:
            shutil.rmtree(repo_path, onexc=_on_rm_error)
        except TypeError:
            shutil.rmtree(repo_path, onerror=_on_rm_error)
        except Exception:
            shutil.rmtree(repo_path, ignore_errors=True)

    @staticmethod
    def create_repository(db: Session, github_url: str, description: Optional[str] = None) -> Repository:
        """Create a repository record in the database.

        Args:
            db: Database session
            github_url: GitHub repository URL
            description: Optional repository description

        Returns:
            Created Repository instance
        """
        owner, name = RepositoryIngestionService.parse_github_url(github_url)

        repo = Repository(
            name=name,
            owner=owner,
            github_url=github_url,
            description=description,
        )

        db.add(repo)
        db.commit()
        db.refresh(repo)

        return repo

    @staticmethod
    def create_scan(db: Session, repository: Repository, commit_sha: str) -> Scan:
        """Create a scan record in the database.

        Args:
            db: Database session
            repository: Repository to scan
            commit_sha: Commit SHA to scan

        Returns:
            Created Scan instance
        """
        scan = Scan(
            repository_id=repository.id,
            commit_sha=commit_sha,
            status=ScanStatus.PENDING,
        )

        db.add(scan)
        db.commit()
        db.refresh(scan)

        return scan

    @staticmethod
    def ingest_files(db: Session, scan: Scan, repo_path: Path) -> list[File]:
        """Ingest files from repository into database.

        Args:
            db: Database session
            scan: Scan record
            repo_path: Path to repository root

        Returns:
            List of ingested File records
        """
        files = RepositoryIngestionService.get_files_to_analyze(repo_path)
        file_records = []

        for file_path in files:
            # Get relative path
            rel_path = file_path.relative_to(repo_path)
            language = RepositoryIngestionService.get_language(str(rel_path))
            size = file_path.stat().st_size

            file_record = File(
                repository_id=scan.repository_id,
                scan_id=scan.id,
                path=str(rel_path),
                language=language,
                size=size,
            )

            db.add(file_record)
            file_records.append(file_record)

        db.commit()

        return file_records
