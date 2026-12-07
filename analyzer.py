"""Orchestrate pairwise token, Rabin-Karp, and optional AST analysis."""

from ast_checker import check_ast
from line_mapper import map_lines
from rabin_karp import match_token_positions, rabin_karp
from tokenizer import tokenize_with_lines


def compare_sources(name1: str, code1: str, name2: str, code2: str) -> dict:
    from tokenizer import detect_language

    language1, language2 = detect_language(name1), detect_language(name2)
    if language1 is None or language2 is None:
        raise ValueError("Unsupported file type. Upload .py, .java, .c, .h, .cpp, .cc, .cxx, .hpp, .js, or .jsx files.")
    if language1 != language2:
        raise ValueError(f"Cannot compare {language1} with {language2}. Compare files written in the same language.")

    tagged1 = tokenize_with_lines(code1, language1)
    tagged2 = tokenize_with_lines(code2, language2)
    values1, values2 = [t[0] for t in tagged1], [t[0] for t in tagged2]
    score, _blocks = rabin_karp(values1, values2)
    runs = match_token_positions(values1, values2)
    all_spans = map_lines(code1, code2, tagged1, tagged2, runs)
    max_sections = 20
    matches = []
    for span in all_spans[:max_sections]:
        def snippet(source: str, start: int, end: int) -> str:
            value = "\n".join(source.splitlines()[start - 1:end])
            return value if len(value) <= 2000 else value[:1997] + "..."
        matches.append({
            **span,
            "code1": snippet(code1, span["line1_start"], span["line1_end"]),
            "code2": snippet(code2, span["line2_start"], span["line2_end"]),
        })

    ast_result = None
    if language1 == "python":
        try:
            ast_result = check_ast(code1, code2)
        except (SyntaxError, ValueError, RecursionError):
            ast_result = {"similarity": None, "note": "AST analysis unavailable: one or both files have invalid Python syntax."}

    return {
        "file1": name1, "file2": name2, "language": language1,
        "similarity": score,
        "status": "Strong overlap" if score >= 70 else "Some overlap" if score >= 25 else "Low overlap",
        "token_count1": len(values1), "token_count2": len(values2),
        "matches": matches, "matches_truncated": len(all_spans) > max_sections,
        "methods": ["Rabin-Karp token-window matching", "Identifier and literal normalization"]
                    + (["Python AST shape comparison"] if ast_result is not None else []),
        "ast": ast_result,
        "summary": (f"Compared {len(values1)} and {len(values2)} normalized tokens. "
                    f"Found {len(all_spans)} aligned matching section(s)."
                    + (f" Showing the first {max_sections}." if len(all_spans) > max_sections else "")),
    }


def compare_many(files: list[tuple[str, str]]) -> list[dict]:
    """Compare every unique pair in a collection of (name, source) files."""
    if len(files) < 2:
        raise ValueError("Select at least two source files.")
    if len(files) > 8:
        raise ValueError("A maximum of 8 files can be compared at once.")
    return [compare_sources(name1, code1, name2, code2)
            for i, (name1, code1) in enumerate(files)
            for name2, code2 in files[i + 1:]]
