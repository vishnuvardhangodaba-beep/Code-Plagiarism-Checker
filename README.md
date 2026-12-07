# Code Plagiarism Checker

A Flask web application and command-line tool for comparing source code submissions. It reports normalized token overlap, matching token spans, corresponding source line numbers, and Python AST shape similarity when Python syntax can be parsed.

> Similarity is an indicator for human review, not a plagiarism verdict. Shared assignments, starter code, common idioms, small inputs, and the normalization of identifiers/literals can influence scores. The tool cannot establish intent or authorship and cannot detect every transformation or obfuscation technique.

## Objectives

- Make code overlap easier to inspect by linking matches to source line ranges.
- Demonstrate Rabin–Karp, tokenization, Python ASTs, Flask, secure upload handling, and report generation.
- Keep submissions transient: uploaded code is processed in memory and is not saved to disk or stored in SQLite.

## Features

- Compare 2–8 files pairwise in one analysis.
- Supports `.py`, `.java`, `.c`, `.h`, `.cc`, `.cpp`, `.cxx`, `.hpp`, `.js`, and `.jsx` files. Files in one comparison must use the same language.
- Rabin–Karp rolling hash over normalized token windows; comments and whitespace are ignored.
- Normalizes identifier names and literal values, helping identify renamed variables and formatting changes.
- Reports matching code fragments and line spans; detects reordered blocks where matching windows remain.
- Python AST shape comparison is shown as a secondary signal. Other languages use lexical comparison only.
- Responsive upload interface with drag and drop, file size/type checks, visible analysis progress, and clear errors.
- Downloadable CSV and PDF reports, generated without extra packages.
- Optional SQLite metadata helper migrates the original reports table. It never stores uploaded source text and is not enabled by default.
- Command-line comparison through `main.py`.

## Technologies

- Python 3.10 or later
- Flask 3.x
- Python standard library: `ast`, `tokenize`, `sqlite3`, `csv`, `unittest`
- HTML, CSS and browser JavaScript

## Architecture

```text
app.py                   Flask routes, in-memory upload validation and exports
analyzer.py              Pairwise analysis orchestration
tokenizer.py             Language detection and identifier/literal normalization
rabin_karp.py            Rolling-hash token-window matching and token alignment
ast_checker.py           Python AST shape comparison
line_mapper.py           Token spans to source line mapping
report_generator.py      Text, CSV and standard-library PDF reports
database.py              Optional metadata-only SQLite storage
main.py                  Command-line interface
templates/               Upload, results and safe error pages
static/style.css         Responsive dashboard styles
sample_codes/            Small demo Python submissions
tests/test_app.py        Algorithm, uploads, reporting and database regression tests
```

## Algorithms and score interpretation

1. The tokenizer removes comments and formatting differences. It replaces identifiers with a common marker and literals with type markers, while preserving keywords, operators and punctuation.
2. Rabin–Karp hashes fixed-size token windows, verifies candidate matches against their token sequences, and aligns matching positions. This supports reordered matching fragments and avoids counting the same aligned token twice.
3. The displayed percentage is the matched normalized-token coverage divided by the larger token count. It is a heuristic, not a calibrated probability. The minimum window shrinks for short files; very short inputs therefore have less discriminating power.
4. Python files additionally get an AST node-shape score when both parse. Identifier spelling is omitted from that structural shape. AST similarity is not blended into the displayed token score.
5. Matching ranges map back to the original source line numbers. For non-Python languages, tokenization is lexical and no compiler or full language parser is used.

**Known limitations:** identifier normalization can make unrelated code look more alike, while renamed APIs and reordered fragments can influence coverage. Boilerplate and common code may score highly. The analyzer currently does not compare files across different languages, does not resolve imports or program behavior, and does not use embeddings or a complete AST for Java/C/C++/JavaScript. It is not a substitute for instructor review or a validated academic integrity process.

## Installation

Install Python 3.10+ and make sure `python` and `pip` are available in VS Code PowerShell. From the project folder:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal, then activate again.

## Run the Flask application

```powershell
python app.py
```

Open <http://127.0.0.1:5000>. Debug mode is off by default. For local debugging only, set `$env:FLASK_DEBUG = "1"` before starting. Set a stable random `FLASK_SECRET_KEY` for deployments. Do not deploy Flask's development server to the public internet.

### Use the application

1. Select or drag in 2–8 source files. The upload limit is 1 MB per file.
2. Use one supported language per comparison.
3. Review the percentage, detection methods, matching snippets and corresponding line numbers for each file pair.
4. Download CSV or PDF from the results page if needed.

Uploads are never written to the `uploads/` folder; they are read from the request stream and discarded after analysis. Existing files in that folder are from the earlier version and are not used by the new workflow.

### CLI usage

```powershell
python main.py sample_codes\code1.py sample_codes\code2.py
```

Pass 2–8 source files in the same supported language to compare all unique pairs.

## Testing

The tests use `unittest` and Flask's built-in test client. After installing Flask:

```powershell
python -m unittest discover -s tests -v
python -m compileall -q .
```

The suite covers identical, different, partially copied, renamed and reformatted snippets; empty inputs; pairwise multi-file analysis; invalid/missing/oversized uploads; report downloads; and safe database migration/storage.

## Screenshots

Add screenshots of the upload page and a representative analysis result here after capturing them from your local run.

## Future enhancements

- Add parser-backed AST comparison for Java, C, C++ and JavaScript.
- Add token shingling and configurable scoring controls for large collections.
- Add optional user-controlled report history with retention and deletion settings.
- Add CI checks, accessibility review, and more language-specific fixtures.
