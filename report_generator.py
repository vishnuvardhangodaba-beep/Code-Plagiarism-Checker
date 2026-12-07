"""Dependency-free CSV, text, and PDF report generation."""

import csv
import io
import textwrap


def generate_report(score: float, blocks: list) -> str:
    lines = [f"Similarity: {score:.2f}%", "Matched blocks:"]
    lines.extend([" ".join(block) for block in blocks])
    return "\n".join(lines)


def generate_csv(results: list[dict], analysis_date: str) -> bytes:
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["Code Plagiarism Checker analysis", analysis_date])
    writer.writerow(["File 1", "File 2", "Language", "Similarity (%)", "Summary", "Method", "File 1 lines", "File 2 lines", "Fragment 1", "Fragment 2"])
    for result in results:
        methods = "; ".join(result.get("methods", []))
        matches = result.get("matches", []) or [{}]
        for match in matches:
            writer.writerow([result.get("file1", ""), result.get("file2", ""), result.get("language", ""),
                result.get("similarity", 0), result.get("summary", ""), methods,
                f"{match.get('line1_start', '')}-{match.get('line1_end', '')}" if match else "",
                f"{match.get('line2_start', '')}-{match.get('line2_end', '')}" if match else "",
                match.get("code1", ""), match.get("code2", "")])
    return output.getvalue().encode("utf-8-sig")


def generate_pdf(results: list[dict], analysis_date: str) -> bytes:
    """Build a compact, text-only PDF using the standard library."""
    lines = ["Code Plagiarism Checker", f"Analysis date: {analysis_date}", ""]
    for index, result in enumerate(results, 1):
        lines.extend([f"Comparison {index}: {result.get('file1')} vs {result.get('file2')}",
            f"Language: {result.get('language')} | Similarity: {result.get('similarity')}%",
            f"Methods: {', '.join(result.get('methods', []))}", result.get("summary", "")])
        for match in result.get("matches", []):
            lines.append(f"Lines: {match['line1_start']}-{match['line1_end']} / {match['line2_start']}-{match['line2_end']}")
            lines.append("File 1: " + match.get("code1", "").replace("\n", " "))
            lines.append("File 2: " + match.get("code2", "").replace("\n", " "))
        lines.append("")
    # Built-in Helvetica uses WinAnsi; replace unsupported characters safely.
    wrapped = []
    for line in lines:
        safe = line.encode("cp1252", "replace").decode("cp1252")
        wrapped.extend(textwrap.wrap(safe, 92) or [""])
    pages = [wrapped[i:i + 48] for i in range(0, len(wrapped), 48)] or [[]]
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>"]
    page_refs = " ".join(f"{3 + i * 2} 0 R" for i in range(len(pages)))
    objects.append(f"<< /Type /Pages /Kids [{page_refs}] /Count {len(pages)} >>".encode())
    for page_index, page_lines in enumerate(pages):
        page_id = 3 + page_index * 2
        stream_id = page_id + 1
        content = ["BT", "/F1 10 Tf", "48 760 Td", "13 TL"]
        for line in page_lines:
            escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            content.extend([f"({escaped}) Tj", "T*"])
        content.append("ET")
        stream = "\n".join(content).encode("cp1252", "replace")
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 {3 + len(pages) * 2} 0 R >> >> /Contents {stream_id} 0 R >>".encode())
        objects.append(b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream")
    font_id = 3 + len(pages) * 2
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for index, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode())
    pdf.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode())
    return bytes(pdf)
