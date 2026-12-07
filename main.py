"""Command-line entry point for local source-file comparisons."""

import argparse
from pathlib import Path

from analyzer import compare_many


def main():
    parser = argparse.ArgumentParser(description="Compare source files for normalized code similarity.")
    parser.add_argument("files", nargs="+", help="2 to 8 source files in the same supported language")
    args = parser.parse_args()
    if len(args.files) < 2 or len(args.files) > 8:
        parser.error("provide between 2 and 8 source files")
    inputs = []
    try:
        for filename in args.files:
            path = Path(filename)
            inputs.append((path.name, path.read_text(encoding="utf-8-sig")))
        for result in compare_many(inputs):
            print(f"\n{result['file1']} vs {result['file2']}: {result['similarity']:.2f}% ({result['status']})")
            print(result["summary"])
            for match in result["matches"]:
                print(f"  Lines {match['line1_start']}-{match['line1_end']} <-> {match['line2_start']}-{match['line2_end']}")
    except (OSError, UnicodeError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
