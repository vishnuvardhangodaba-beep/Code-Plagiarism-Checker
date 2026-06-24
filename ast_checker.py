"""AST-based source code analysis for plagiarism checking."""

import ast


def check_ast(code1: str, code2: str) -> dict:
    tree1 = ast.parse(code1)
    tree2 = ast.parse(code2)

    return {
        "nodes1": len(list(ast.walk(tree1))),
        "nodes2": len(list(ast.walk(tree2))),
        "similarity": 0.0,
    }
