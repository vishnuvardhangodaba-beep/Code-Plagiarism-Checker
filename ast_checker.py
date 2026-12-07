"""Structural comparison for Python source using the built-in AST parser."""

import ast
from difflib import SequenceMatcher


def _shape(code: str) -> list[str]:
    tree = ast.parse(code)
    shape = []
    for node in ast.walk(tree):
        shape.append(type(node).__name__)
        if isinstance(node, ast.Constant):
            shape.append("Constant:" + type(node.value).__name__)
    return shape


def check_ast(code1: str, code2: str) -> dict:
    """Compare Python syntax-tree shapes while ignoring identifier spelling."""
    shape1, shape2 = _shape(code1), _shape(code2)
    ratio = SequenceMatcher(None, shape1, shape2, autojunk=False).ratio()
    return {"nodes1": len(shape1), "nodes2": len(shape2),
            "similarity": round(ratio * 100, 2)}
