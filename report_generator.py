"""Report generation for plagiarism analysis results."""


def generate_report(score: float, blocks: list) -> str:
    report_lines = [f"Similarity: {score:.2f}%", "Matched blocks:"]
    report_lines += [" ".join(block) for block in blocks]
    return "\n".join(report_lines)
