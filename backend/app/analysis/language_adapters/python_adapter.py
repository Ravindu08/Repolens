"""Python language adapter using AST."""
import ast
from pathlib import Path

from app.analysis.language_adapters.adapter import LanguageAdapter, register_adapter


class PythonAdapter(LanguageAdapter):
    """Python language adapter using built-in AST module."""

    @property
    def language(self) -> str:
        return "python"

    def extract_symbols(self, file_path: Path, content: str) -> list[dict]:
        """Extract symbols from Python code using AST.

        Args:
            file_path: Path to Python file
            content: Python source code

        Returns:
            List of symbol dictionaries
        """
        symbols = []

        try:
            tree = ast.parse(content)
        except SyntaxError:
            # If parsing fails, return empty list
            return symbols

        # Only walk top-level nodes (direct children of Module)
        for node in tree.body:
            if isinstance(node, ast.FunctionDef):
                symbols.append({
                    "name": node.name,
                    "type": "function",
                    "line_start": node.lineno,
                    "line_end": node.end_lineno or node.lineno,
                    "parent_name": None,
                })
            elif isinstance(node, ast.AsyncFunctionDef):
                symbols.append({
                    "name": node.name,
                    "type": "async_function",
                    "line_start": node.lineno,
                    "line_end": node.end_lineno or node.lineno,
                    "parent_name": None,
                })
            elif isinstance(node, ast.ClassDef):
                symbols.append({
                    "name": node.name,
                    "type": "class",
                    "line_start": node.lineno,
                    "line_end": node.end_lineno or node.lineno,
                    "parent_name": None,
                })

                # Extract methods from class
                for item in node.body:
                    if isinstance(item, ast.FunctionDef):
                        symbols.append({
                            "name": item.name,
                            "type": "method",
                            "line_start": item.lineno,
                            "line_end": item.end_lineno or item.lineno,
                            "parent_name": node.name,
                        })
                    elif isinstance(item, ast.AsyncFunctionDef):
                        symbols.append({
                            "name": item.name,
                            "type": "async_method",
                            "line_start": item.lineno,
                            "line_end": item.end_lineno or item.lineno,
                            "parent_name": node.name,
                        })

        return symbols

    def extract_imports(self, file_path: Path, content: str) -> list[dict]:
        """Extract import statements from Python code.

        Args:
            file_path: Path to Python file
            content: Python source code

        Returns:
            List of import dictionaries
        """
        imports = []

        try:
            tree = ast.parse(content)
        except SyntaxError:
            return imports

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append({
                        "module": alias.name,
                        "imported_name": alias.name,
                        "source": node.lineno,
                    })
            elif isinstance(node, ast.ImportFrom):
                level = node.level or 0
                prefix = ("." * level) if level > 0 else ""
                base_mod = f"{prefix}{node.module}" if node.module else prefix
                for alias in node.names:
                    # For 'from X import Y', record as X.Y
                    if base_mod and not base_mod.endswith("."):
                        full_name = f"{base_mod}.{alias.name}"
                    else:
                        full_name = f"{base_mod}{alias.name}"
                    imports.append({
                        "module": full_name,
                        "base_module": base_mod,
                        "imported_name": alias.name,
                        "source": node.lineno,
                    })

        return imports


# Register the Python adapter
register_adapter(PythonAdapter)
