"""Tests for Python symbol extraction."""
import pytest

from app.analysis.language_adapters.python_adapter import PythonAdapter


class TestPythonSymbolExtraction:
    """Tests for Python symbol extraction."""

    def setup_method(self):
        """Set up test fixtures."""
        self.adapter = PythonAdapter()

    def test_extract_function(self):
        """Test extracting a simple function."""
        code = """
def hello(name):
    print(f"Hello {name}")
    return name
"""
        symbols = self.adapter.extract_symbols(None, code)

        assert len(symbols) == 1
        assert symbols[0]["name"] == "hello"
        assert symbols[0]["type"] == "function"

    def test_extract_class(self):
        """Test extracting a class."""
        code = """
class MyClass:
    def __init__(self):
        pass

    def method(self):
        return True
"""
        symbols = self.adapter.extract_symbols(None, code)

        # Should have class and two methods
        assert len(symbols) == 3

        # Find class symbol
        class_symbol = next(s for s in symbols if s["type"] == "class")
        assert class_symbol["name"] == "MyClass"

        # Find method symbols
        method_symbols = [s for s in symbols if s["type"] == "method"]
        assert len(method_symbols) == 2
        assert all(s["parent_name"] == "MyClass" for s in method_symbols)

    def test_extract_async_function(self):
        """Test extracting an async function."""
        code = """
async def fetch_data():
    return await get_data()
"""
        symbols = self.adapter.extract_symbols(None, code)

        assert len(symbols) == 1
        assert symbols[0]["name"] == "fetch_data"
        assert symbols[0]["type"] == "async_function"

    def test_extract_imports_simple(self):
        """Test extracting simple imports."""
        code = """
import os
import sys
from pathlib import Path
"""
        imports = self.adapter.extract_imports(None, code)

        assert len(imports) == 3

        import_names = [imp["module"] for imp in imports]
        assert "os" in import_names
        assert "sys" in import_names
        assert "pathlib.Path" in import_names

    def test_extract_imports_from_module(self):
        """Test extracting from imports."""
        code = """
from typing import List, Dict
from collections import defaultdict
"""
        imports = self.adapter.extract_imports(None, code)

        # Should extract individual imports: typing.List, typing.Dict, collections.defaultdict
        assert len(imports) == 3
        assert imports[0]["module"] == "typing.List"
        assert imports[1]["module"] == "typing.Dict"
        assert imports[2]["module"] == "collections.defaultdict"

        import_names = [imp["module"] for imp in imports]
        assert "typing.List" in import_names
        assert "typing.Dict" in import_names or "collections.defaultdict" in import_names

    def test_extract_syntax_error(self):
        """Test handling of syntax errors."""
        code = "this is not valid python code !!!"

        symbols = self.adapter.extract_symbols(None, code)
        imports = self.adapter.extract_imports(None, code)

        # Should return empty lists, not raise
        assert symbols == []
        assert imports == []

    def test_extract_multiple_functions_and_classes(self):
        """Test extracting multiple top-level definitions."""
        code = """
def func1():
    pass

class Class1:
    def method1(self):
        pass

def func2():
    pass

class Class2:
    pass
"""
        symbols = self.adapter.extract_symbols(None, code)

        # func1, Class1, method1, func2, Class2
        assert len(symbols) == 5

        # Verify counts
        functions = [s for s in symbols if s["type"] == "function"]
        classes = [s for s in symbols if s["type"] == "class"]
        methods = [s for s in symbols if s["type"] == "method"]

        assert len(functions) == 2
        assert len(classes) == 2
        assert len(methods) == 1
