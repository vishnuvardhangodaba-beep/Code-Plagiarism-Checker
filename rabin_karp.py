"""Rabin-Karp token-window matching with source positions."""

from __future__ import annotations

from collections import defaultdict


def _window_hashes(tokens: list[str], size: int) -> list[int]:
    if size <= 0 or len(tokens) < size:
        return []
    base, modulus = 1_000_003, 2**61 - 1
    token_values = [hash(token) % modulus for token in tokens]
    highest = pow(base, size - 1, modulus)
    current = 0
    for token in token_values[:size]:
        current = (current * base + token) % modulus
    result = [current]
    for index in range(size, len(token_values)):
        current = ((current - token_values[index - size] * highest) * base
                   + token_values[index]) % modulus
        result.append(current)
    return result


def rabin_karp(tokens1: list[str], tokens2: list[str], window_size: int = 5):
    """Return coverage similarity and exact matching normalized token blocks.

    The original two-value return shape is preserved for ``main.py`` callers.
    A window of one is used for short inputs so a copied short fragment can match.
    """
    if window_size < 1:
        raise ValueError("window_size must be at least 1")
    if not tokens1 or not tokens2:
        return 0.0, []
    runs = match_token_positions(tokens1, tokens2, window_size)
    matched = sum(run["token1_end"] - run["token1_start"] for run in runs)
    score = 100.0 * matched / max(len(tokens1), len(tokens2))
    blocks = [tokens1[run["token1_start"]:run["token1_end"]] for run in runs]
    return round(score, 2), blocks


def match_token_positions(tokens1: list[str], tokens2: list[str], window_size: int = 5):
    """Return paired token index runs, preserving positions in both sources."""
    if not tokens1 or not tokens2:
        return []
    width = min(max(window_size, 1), len(tokens1), len(tokens2))
    by_hash: dict[int, list[int]] = defaultdict(list)
    for j, value in enumerate(_window_hashes(tokens2, width)):
        by_hash[value].append(j)
    aligned: dict[int, int] = {}
    reverse: dict[int, int] = {}
    for i, value in enumerate(_window_hashes(tokens1, width)):
        for j in by_hash.get(value, ()):
            if tokens1[i:i + width] != tokens2[j:j + width]:
                continue
            if any((i + offset in aligned and aligned[i + offset] != j + offset)
                   or (j + offset in reverse and reverse[j + offset] != i + offset)
                   for offset in range(width)):
                continue
            for offset in range(width):
                aligned[i + offset] = j + offset
                reverse[j + offset] = i + offset
            break
    pairs = sorted(aligned.items())
    runs = []
    for i, j in pairs:
        if runs and i == runs[-1]["token1_end"] and j == runs[-1]["token2_end"]:
            runs[-1]["token1_end"] += 1
            runs[-1]["token2_end"] += 1
        else:
            runs.append({"token1_start": i, "token1_end": i + 1,
                         "token2_start": j, "token2_end": j + 1})
    return runs
