"""Language adapter interface and registry."""
from abc import ABC, abstractmethod
from pathlib import Path


class LanguageAdapter(ABC):
    """Base class for language-specific analysis adapters."""

    @property
    @abstractmethod
    def language(self) -> str:
        """Language identifier (e.g., 'python', 'javascript')."""
        pass

    @abstractmethod
    def extract_symbols(self, file_path: Path, content: str) -> list[dict]:
        """Extract symbols from source code.

        Args:
            file_path: Path to the source file
            content: File content as string

        Returns:
            List of symbol dictionaries with keys:
                - name: Symbol name
                - type: Symbol type (function, class, method, etc.)
                - line_start: Starting line number
                - line_end: Ending line number
                - parent_name: Name of parent symbol if applicable (for methods)
        """
        pass

    @abstractmethod
    def extract_imports(self, file_path: Path, content: str) -> list[dict]:
        """Extract import statements from source code.

        Args:
            file_path: Path to the source file
            content: File content as string

        Returns:
            List of import dictionaries with keys:
                - module: Imported module name
                - source: Line number of import
        """
        pass


# Registry of language adapters
_ADAPTERS: dict[str, type[LanguageAdapter]] = {}


def register_adapter(adapter_class: type[LanguageAdapter]) -> None:
    """Register a language adapter.

    Args:
        adapter_class: Language adapter class to register
    """
    adapter = adapter_class()
    _ADAPTERS[adapter.language] = adapter_class


def get_language_adapter(language: str) -> LanguageAdapter | None:
    """Get language adapter by language identifier.

    Args:
        language: Language identifier

    Returns:
        Language adapter instance or None if not found
    """
    adapter_class = _ADAPTERS.get(language)
    if adapter_class is None:
        return None

    return adapter_class()


def list_supported_languages() -> list[str]:
    """List all supported languages.

    Returns:
        List of language identifiers
    """
    return list(_ADAPTERS.keys())
