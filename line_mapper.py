"""Translate matched normalized token ranges back to source line ranges."""


def map_lines(code1: str, code2: str, tokens1=None, tokens2=None, runs=None):
    """Map token alignment runs to matching source lines.

    With the legacy two-argument call, return identical non-empty lines as before.
    """
    if tokens1 is None or tokens2 is None or runs is None:
        lines2 = {line.strip() for line in code2.splitlines() if line.strip()}
        return [line.strip() for line in code1.splitlines()
                if line.strip() and line.strip() in lines2]
    result = []
    for run in runs:
        start1, end1 = run["token1_start"], run["token1_end"]
        start2, end2 = run["token2_start"], run["token2_end"]
        if start1 >= len(tokens1) or start2 >= len(tokens2):
            continue
        result.append({
            "line1_start": tokens1[start1][1],
            "line1_end": tokens1[min(end1 - 1, len(tokens1) - 1)][1],
            "line2_start": tokens2[start2][1],
            "line2_end": tokens2[min(end2 - 1, len(tokens2) - 1)][1],
            "token_count": min(end1 - start1, end2 - start2),
        })
    return result
