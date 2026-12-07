"""Language-aware lexical normalization for source-code comparison."""

from __future__ import annotations

import io
import keyword
import re
import tokenize as python_tokenize
from pathlib import Path
from bisect import bisect_right

SUPPORTED_EXTENSIONS = {
    ".py": "python", ".java": "java", ".c": "c", ".h": "c",
    ".cc": "cpp", ".cpp": "cpp", ".cxx": "cpp", ".hpp": "cpp",
    ".js": "javascript", ".jsx": "javascript",
}

_COMMON_KEYWORDS = set("""if else for while do switch case default break continue return
class struct enum public private protected static final void int long short float
double char bool boolean byte new this super extends implements import package
try catch finally throw throws const let var function async await true false null
undefined None True False def lambda pass yield with as from and or not is in
""".split()) | set(keyword.kwlist)
_TOKEN_PATTERN = re.compile(
    r"//[^\n]*|/\*[\s\S]*?\*/|"  # comments
    r"(?:\"\"\"[\s\S]*?\"\"\"|'''[\s\S]*?'''|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')|"
    r"[A-Za-z_$][\w$]*|\d+(?:\.\d+)?|"
    r"===|!==|==|!=|<=|>=|->|=>|\+\+|--|&&|\|\||\+=|-=|\*=|/=|"
    r"[^\s]"
)


def detect_language(filename: str) -> str | None:
    """Return a supported language based on a filename's extension."""
    return SUPPORTED_EXTENSIONS.get(Path(filename).suffix.lower())


def _normalize(token: str) -> str:
    if token.startswith(("\"", "'")) or token.startswith(('"""', "'''")):
        return "<STRING>"
    if token[0].isdigit():
        return "<NUMBER>"
    if re.match(r"^[A-Za-z_$]", token):
        return token if token in _COMMON_KEYWORDS else "<IDENT>"
    return token


def tokenize_with_lines(code: str, language: str = "python") -> list[tuple[str, int]]:
    """Return normalized tokens paired with their 1-based source line."""
    if not isinstance(code, str):
        raise TypeError("Source code must be text.")
    if language == "python":
        items = []
        try:
            for item in python_tokenize.generate_tokens(io.StringIO(code).readline):
                if item.type in (python_tokenize.ENCODING, python_tokenize.ENDMARKER,
                                 python_tokenize.NEWLINE, python_tokenize.NL,
                                 python_tokenize.INDENT, python_tokenize.DEDENT,
                                 python_tokenize.COMMENT):
                    continue
                value = item.string
                if item.type == python_tokenize.STRING:
                    value = "<STRING>"
                elif item.type == python_tokenize.NUMBER:
                    value = "<NUMBER>"
                elif item.type == python_tokenize.NAME and not keyword.iskeyword(value):
                    value = "<IDENT>"
                items.append((value, item.start[0]))
        except (python_tokenize.TokenError, IndentationError):
            # Keep malformed submissions analyzable; the lexical fallback is conservative.
            fallback_code = re.sub(r"(?m)^\s*#.*$", "", code)
            newlines = [i for i, character in enumerate(fallback_code) if character == "\n"]
            return [(_normalize(m.group()), bisect_right(newlines, m.start()) + 1)
                    for m in _TOKEN_PATTERN.finditer(fallback_code) if not m.group().startswith(("//", "/*"))]
        return items

    # The fallback scanner is intentionally lexical, not a full parser. It strips
    # comments and whitespace while retaining operators and language keywords.
    newlines = [i for i, character in enumerate(code) if character == "\n"]
    items = []
    for match in _TOKEN_PATTERN.finditer(code):
        value = match.group()
        if value.startswith(("//", "/*")):
            continue
        items.append((_normalize(value), bisect_right(newlines, match.start()) + 1))
    return items


def tokenize(code: str, language: str = "python") -> list[str]:
    """Return normalized lexical tokens (compatible with the original API)."""
    return [value for value, _line in tokenize_with_lines(code, language)]
