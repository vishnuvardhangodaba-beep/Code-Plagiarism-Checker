"""Compatibility wrapper around the project's Rabin-Karp coverage score."""

from rabin_karp import rabin_karp


def similarity(tokens1, tokens2):
    score, _matches = rabin_karp(tokens1, tokens2)
    return score
