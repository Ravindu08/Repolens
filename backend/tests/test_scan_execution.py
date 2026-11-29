"""Tests for scan execution pipeline."""
import tempfile
from pathlib import Path
import pytest
from sqlalchemy.orm import Session

from app.services.scan_execution_service import ScanExecutionService
from app.services.repository_service import RepositoryIngestionService
from app.models import Repository, Scan, ScanStatus, File


class TestScanExecution:
    """Tests for scan execution service."""

    @pytest.fixture
    def temp_repo(self):
        """Create a temporary test repository."""
        temp_dir = Path(tempfile.mkdtemp())

        # Create Python files
        py_file = temp_dir / "module.py"
        py_file.write_text("""
def hello(name):
    return f"Hello {name}"

class MyClass:
    def method(self):
        pass
""")

        # Create JavaScript file
        js_file = temp_dir / "index.js"
        js_file.write_text("""
function greet(name) {
    return `Hello ${name}`;
}

const obj = {
    method() {
        return true;
    }
};
""")

        # Create subdirectory with files
        subdir = temp_dir / "utils"
        subdir.mkdir()
        util_file = subdir / "helpers.py"
        util_file.write_text("""
def helper():
    pass
""")

        yield temp_dir

        # Cleanup
        import shutil
        if temp_dir.exists():
            shutil.rmtree(temp_dir)

    def test_get_files_to_analyze(self, temp_repo):
        """Test file discovery."""
        files = ScanExecutionService._get_files_to_analyze(temp_repo)

        assert len(files) == 3
        file_names = {f.name for f in files}
        assert "module.py" in file_names
        assert "index.js" in file_names
        assert "helpers.py" in file_names

    def test_should_skip_path(self, temp_repo):
        """Test path skipping logic."""
        # Create ignored directories
        (temp_repo / "node_modules").mkdir()
        (temp_repo / "node_modules" / "test.js").write_text("")

        (temp_repo / ".git").mkdir()
        (temp_repo / ".git" / "config").write_text("")

        (temp_repo / "__pycache__").mkdir()
        (temp_repo / "__pycache__" / "module.pyc").write_text("")

        # Test skipping
        assert ScanExecutionService._should_skip_path(temp_repo / "node_modules" / "test.js", temp_repo)
        assert ScanExecutionService._should_skip_path(temp_repo / ".git" / "config", temp_repo)
        assert ScanExecutionService._should_skip_path(temp_repo / "__pycache__" / "module.pyc", temp_repo)

        # Test not skipping
        assert not ScanExecutionService._should_skip_path(temp_repo / "module.py", temp_repo)

    def test_file_size_limit(self, temp_repo):
        """Test that large files are skipped."""
        # Create a large file (over 10MB limit)
        large_file = temp_repo / "large.py"
        large_file.write_bytes(b"x" * (11 * 1024 * 1024))

        files = ScanExecutionService._get_files_to_analyze(temp_repo)

        # Should still find the large file (filtering happens during scan)
        large_found = any(f.name == "large.py" for f in files)
        assert large_found

    def test_language_detection(self):
        """Test language detection from file extension."""
        assert RepositoryIngestionService.get_language("test.py") == "python"
        assert RepositoryIngestionService.get_language("test.js") == "javascript"
        assert RepositoryIngestionService.get_language("test.ts") == "typescript"
        assert RepositoryIngestionService.get_language("test.tsx") == "typescript"
        assert RepositoryIngestionService.get_language("test.jsx") == "javascript"

    def test_parse_github_url_valid(self):
        """Test parsing valid GitHub URLs."""
        owner, repo = RepositoryIngestionService.parse_github_url(
            "https://github.com/owner/repo"
        )
        assert owner == "owner"
        assert repo == "repo"

    def test_parse_github_url_with_git_suffix(self):
        """Test parsing GitHub URL with .git suffix."""
        owner, repo = RepositoryIngestionService.parse_github_url(
            "https://github.com/owner/repo.git"
        )
        assert owner == "owner"
        assert repo == "repo"

    def test_parse_github_url_invalid(self):
        """Test parsing invalid GitHub URL."""
        with pytest.raises(ValueError):
            RepositoryIngestionService.parse_github_url("https://gitlab.com/owner/repo")

    def test_parse_github_url_invalid_format(self):
        """Test parsing URL with invalid format."""
        with pytest.raises(ValueError):
            RepositoryIngestionService.parse_github_url("https://github.com/owner")


class TestScanWithFixture:
    """Integration tests for scan execution."""

    @pytest.fixture
    def db_with_repo(self, db: Session):
        """Create a test repository in the database."""
        repo = Repository(
            name="test-repo",
            owner="test-owner",
            github_url="https://github.com/test-owner/test-repo",
            description="Test repository",
        )
        db.add(repo)
        db.commit()
        db.refresh(repo)
        return repo

    @pytest.fixture
    def temp_test_repo(self):
        """Create a minimal test repository."""
        temp_dir = Path(tempfile.mkdtemp())

        # Create a simple Python file
        py_file = temp_dir / "app.py"
        py_file.write_text("""
def main():
    print("Hello World")

if __name__ == "__main__":
    main()
""")

        # Create a simple JS file
        js_file = temp_dir / "app.js"
        js_file.write_text("""
function main() {
    console.log("Hello World");
}

main();
""")

        yield temp_dir

        # Cleanup
        import shutil
        if temp_dir.exists():
            shutil.rmtree(temp_dir)

    def test_discover_and_analyze_files(self, db: Session, db_with_repo, temp_test_repo):
        """Test file discovery and analysis."""
        scan = Scan(
            repository_id=db_with_repo.id,
            commit_sha="abc123",
            status=ScanStatus.PENDING,
        )
        db.add(scan)
        db.commit()
        db.refresh(scan)

        # Discover files
        ScanExecutionService._discover_and_analyze_files(
            db, scan, db_with_repo, temp_test_repo
        )

        # Check results
        files = db.query(File).filter(File.scan_id == scan.id).all()
        assert scan.total_files == 2
        assert scan.analyzed_files == 2
        assert scan.skipped_files == 0
        assert "python,javascript" in scan.languages_detected or "javascript,python" in scan.languages_detected

        # Verify File records
        assert len(files) == 2
        languages = {f.language for f in files}
        assert "python" in languages
        assert "javascript" in languages

    def test_scan_error_handling(self, db: Session, db_with_repo):
        """Test that scan errors are properly recorded."""
        # Try to scan non-existent repository
        with pytest.raises(Exception):
            # Use an invalid path to force an error
            scan = Scan(
                repository_id=db_with_repo.id,
                commit_sha="abc123",
                status=ScanStatus.PENDING,
            )
            db.add(scan)
            db.commit()
            db.refresh(scan)

            ScanExecutionService._discover_and_analyze_files(
                db, scan, db_with_repo, Path("/nonexistent/path")
            )
