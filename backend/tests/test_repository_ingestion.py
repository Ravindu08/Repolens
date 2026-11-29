"""Tests for repository ingestion service."""
import pytest

from app.services.repository_service import RepositoryIngestionService


class TestRepositoryIngestion:
    """Tests for repository ingestion."""

    def test_parse_github_url_valid(self):
        """Test parsing a valid GitHub URL."""
        owner, repo_name = RepositoryIngestionService.parse_github_url(
            "https://github.com/owner/repo"
        )
        assert owner == "owner"
        assert repo_name == "repo"

    def test_parse_github_url_with_git_suffix(self):
        """Test parsing a GitHub URL with .git suffix."""
        owner, repo_name = RepositoryIngestionService.parse_github_url(
            "https://github.com/owner/repo.git"
        )
        assert owner == "owner"
        assert repo_name == "repo"

    def test_parse_github_url_www(self):
        """Test parsing a GitHub URL with www."""
        owner, repo_name = RepositoryIngestionService.parse_github_url(
            "https://www.github.com/owner/repo"
        )
        assert owner == "owner"
        assert repo_name == "repo"

    def test_parse_github_url_invalid_host(self):
        """Test parsing an invalid URL."""
        with pytest.raises(ValueError):
            RepositoryIngestionService.parse_github_url("https://gitlab.com/owner/repo")

    def test_parse_github_url_invalid_format(self):
        """Test parsing a URL with invalid format."""
        with pytest.raises(ValueError):
            RepositoryIngestionService.parse_github_url("https://github.com/owner")

    def test_get_language_python(self):
        """Test language detection for Python files."""
        assert RepositoryIngestionService.get_language("test.py") == "python"

    def test_get_language_javascript(self):
        """Test language detection for JavaScript files."""
        assert RepositoryIngestionService.get_language("test.js") == "javascript"
        assert RepositoryIngestionService.get_language("test.jsx") == "javascript"

    def test_get_language_typescript(self):
        """Test language detection for TypeScript files."""
        assert RepositoryIngestionService.get_language("test.ts") == "typescript"
        assert RepositoryIngestionService.get_language("test.tsx") == "typescript"

    def test_get_language_unknown(self):
        """Test language detection for unknown files."""
        assert RepositoryIngestionService.get_language("test.txt") == "unknown"

    def test_should_skip_path_in_node_modules(self):
        """Test that node_modules paths are skipped."""
        from pathlib import Path

        root = Path("/repo")
        path = Path("/repo/node_modules/package/index.js")

        assert RepositoryIngestionService.should_skip_path(path, root)

    def test_should_skip_path_in_venv(self):
        """Test that venv paths are skipped."""
        from pathlib import Path

        root = Path("/repo")
        path = Path("/repo/venv/lib/python.py")

        assert RepositoryIngestionService.should_skip_path(path, root)

    def test_should_not_skip_normal_path(self):
        """Test that normal paths are not skipped."""
        from pathlib import Path

        root = Path("/repo")
        path = Path("/repo/src/main.py")

        assert not RepositoryIngestionService.should_skip_path(path, root)
