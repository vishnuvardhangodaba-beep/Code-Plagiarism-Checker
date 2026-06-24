def similarity(tokens1, tokens2):
    matches = 0

    for token in tokens1:
        if token in tokens2:
            matches += 1

    return (matches / max(len(tokens1), len(tokens2))) * 100