"""Tests for JavaScript/TypeScript symbol extraction."""
import pytest

from app.analysis.language_adapters.javascript_typescript_adapter import (
    JavaScriptTypeScriptAdapter,
)


class TestJavaScriptTypeScriptSymbolExtraction:
    """Tests for JavaScript/TypeScript symbol extraction."""

    def setup_method(self):
        """Set up test fixtures."""
        self.adapter = JavaScriptTypeScriptAdapter()

    def test_extract_function_declaration(self):
        """Test extracting a function declaration."""
        code = """
function hello(name) {
    return `Hello ${name}`;
}
"""
        symbols = self.adapter.extract_symbols(None, code)

        assert len(symbols) >= 1
        assert any(s["name"] == "hello" for s in symbols)

    def test_extract_arrow_function(self):
        """Test extracting an arrow function."""
        code = """
const greet = (name) => {
    return `Hello ${name}`;
};
"""
        symbols = self.adapter.extract_symbols(None, code)

        assert any(s["name"] == "greet" for s in symbols)

    def test_extract_class(self):
        """Test extracting a class."""
        code = """
class MyClass {
    constructor() {
        this.value = 0;
    }

    getValue() {
        return this.value;
    }
}
"""
        symbols = self.adapter.extract_symbols(None, code)

        # Should have class and method
        assert any(s["name"] == "MyClass" and s["type"] == "class" for s in symbols)

    def test_extract_exports(self):
        """Test extracting exported functions and classes."""
        code = """
export function exportedFunc() {
    return true;
}

export class ExportedClass {
}
"""
        symbols = self.adapter.extract_symbols(None, code)

        assert any(s["name"] == "exportedFunc" for s in symbols)
        assert any(s["name"] == "ExportedClass" for s in symbols)

    def test_extract_es6_imports(self):
        """Test extracting ES6 import statements."""
        code = """
import React from 'react';
import { useState } from 'react';
import * as utils from './utils';
"""
        imports = self.adapter.extract_imports(None, code)

        assert len(imports) >= 1

        import_modules = [imp["module"] for imp in imports]
        assert "react" in import_modules

    def test_extract_commonjs_requires(self):
        """Test extracting CommonJS require statements."""
        code = """
const express = require('express');
const { Router } = require('express');
"""
        imports = self.adapter.extract_imports(None, code)

        import_modules = [imp["module"] for imp in imports]
        assert "express" in import_modules

    def test_extract_async_function(self):
        """Test extracting async functions."""
        code = """
async function fetchData() {
    return await getData();
}
"""
        symbols = self.adapter.extract_symbols(None, code)

        assert any(s["name"] == "fetchData" for s in symbols)

    def test_handle_comments(self):
        """Test that comments are handled correctly."""
        code = """
// This is a comment with function word
const myFunc = () => {
    /* This is a block comment
       function nested() {} */
    return true;
};
"""
        # Should not extract anything from comments
        content_no_comments = self.adapter._remove_comments(code)
        assert "function word" not in content_no_comments
        assert "function nested" not in content_no_comments

    def test_extract_multiple_exports(self):
        """Test extracting multiple exports."""
        code = """
export function func1() {}
export function func2() {}
export class Class1 {}
"""
        symbols = self.adapter.extract_symbols(None, code)

        func_symbols = [s for s in symbols if s["type"] == "function"]
        class_symbols = [s for s in symbols if s["type"] == "class"]

        assert len(func_symbols) >= 2
        assert len(class_symbols) >= 1
