def rabin_karp(tokens1, tokens2, window_size=3):
    matches = 0
    total = 0
    matched_blocks = []

    for i in range(len(tokens1) - window_size + 1):
        block1 = tokens1[i:i+window_size]
        total += 1

        for j in range(len(tokens2) - window_size + 1):
            block2 = tokens2[j:j+window_size]

            if block1 == block2:
                matches += 1
                matched_blocks.append(block1)
                break

    similarity = (matches / total) * 100 if total > 0 else 0

    return similarity, matched_blocks