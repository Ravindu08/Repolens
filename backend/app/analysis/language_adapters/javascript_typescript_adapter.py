"""JavaScript/TypeScript language adapter using regex-based parsing."""
import re
from pathlib import Path

from app.analysis.language_adapters.adapter import LanguageAdapter, register_adapter


class JavaScriptTypeScriptAdapter(LanguageAdapter):
    """JavaScript/TypeScript adapter using regex-based parsing.

    Note: This is a simplified implementation for MVP. It uses regex patterns
    to extract symbols and imports. For production use, consider integrating
    a proper AST parser like esprima or @babel/parser.
    """

    @property
    def language(self) -> str:
        return "javascript"

    def extract_symbols(self, file_path: Path, content: str) -> list[dict]:
        """Extract symbols from JavaScript/TypeScript code using regex.

        Args:
            file_path: Path to JS/TS file
            content: Source code

        Returns:
            List of symbol dictionaries
        """
        symbols = []

        # Remove comments to avoid matching inside them
        content_no_comments = self._remove_comments(content)

        # Track line numbers
        lines = content_no_comments.split("\n")

        # Extract function declarations
        for match in re.finditer(
            r"(?:async\s+)?function\s+(\w+)\s*\(",
            content_no_comments,
        ):
            name = match.group(1)
            line_num = content_no_comments[: match.start()].count("\n") + 1
            symbols.append({
                "name": name,
                "type": "async_function" if "async" in match.group(0) else "function",
                "line_start": line_num,
                "line_end": line_num + 5,  # Approximate end
                "parent_name": None,
            })

        # Extract arrow functions (const/let/var name = (...) => ...)
        for match in re.finditer(
            r"(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?\([^)]*\)\s*=>",
            content_no_comments,
        ):
            name = match.group(1)
            line_num = content_no_comments[: match.start()].count("\n") + 1
            symbols.append({
                "name": name,
                "type": "function",
                "line_start": line_num,
                "line_end": line_num + 3,  # Approximate end
                "parent_name": None,
            })

        # Extract class declarations
        for match in re.finditer(
            r"(?:export\s+)?(?:abstract\s+)?class\s+(\w+)",
            content_no_comments,
        ):
            name = match.group(1)
            line_num = content_no_comments[: match.start()].count("\n") + 1
            symbols.append({
                "name": name,
                "type": "class",
                "line_start": line_num,
                "line_end": line_num + 20,  # Approximate end
                "parent_name": None,
            })

        # Extract methods (simplified - methods inside classes)
        class_pattern = r"class\s+(\w+)\s*[{:]"
        for class_match in re.finditer(class_pattern, content_no_comments):
            class_name = class_match.group(1)
            class_start = class_match.start()

            # Find methods within the class (very simplified)
            method_pattern = r"(?:async\s+)?(\w+)\s*\([^)]*\)\s*[:{]"
            for method_match in re.finditer(method_pattern, content_no_comments[class_start:]):
                # Only add if it looks like it's within the class
                method_name = method_match.group(1)
                if method_name not in ("if", "for", "while", "switch", "catch"):
                    line_num = content_no_comments[: class_start + method_match.start()].count("\n") + 1
                    symbols.append({
                        "name": method_name,
                        "type": "method",
                        "line_start": line_num,
                        "line_end": line_num + 3,
                        "parent_name": class_name,
                    })

        return symbols

    def extract_imports(self, file_path: Path, content: str) -> list[dict]:
        """Extract import statements from JavaScript/TypeScript code.

        Args:
            file_path: Path to JS/TS file
            content: Source code

        Returns:
            List of import dictionaries
        """
        imports = []

        # Remove comments
        content_no_comments = self._remove_comments(content)

        # ES6 import statements: import x from 'module' or import { x } from 'module'
        for match in re.finditer(
            r"import\s+(?:{[^}]*}|[\w$*]+|\*\s+as\s+\w+)\s+from\s+['\"]([^'\"]+)['\"]",
            content_no_comments,
        ):
            module = match.group(1)
            line_num = content_no_comments[: match.start()].count("\n") + 1
            imports.append({
                "module": module,
                "source": line_num,
            })

        # CommonJS require: const x = require('module')
        for match in re.finditer(
            r"(?:const|let|var)\s+[\w{$].*?=\s*require\(['\"]([^'\"]+)['\"]\)",
            content_no_comments,
        ):
            module = match.group(1)
            line_num = content_no_comments[: match.start()].count("\n") + 1
            imports.append({
                "module": module,
                "source": line_num,
            })

        return imports

    @staticmethod
    def _remove_comments(content: str) -> str:
        """Remove single-line and multi-line comments from code.

        Args:
            content: Source code

        Returns:
            Code with comments removed
        """
        # Remove multi-line comments /* ... */
        content = re.sub(r"/\*.*?\*/", "", content, flags=re.DOTALL)

        # Remove single-line comments //
        content = re.sub(r"//.*?$", "", content, flags=re.MULTILINE)

        return content


# Register adapters for both JavaScript and TypeScript
class TypeScriptAdapter(JavaScriptTypeScriptAdapter):
    """TypeScript adapter - uses same implementation as JavaScript."""

    @property
    def language(self) -> str:
        return "typescript"


register_adapter(JavaScriptTypeScriptAdapter)
register_adapter(TypeScriptAdapter)
