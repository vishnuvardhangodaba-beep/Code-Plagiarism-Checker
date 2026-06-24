import re

def tokenize(code):
    code = re.sub(r'#.*', '', code)
    code = re.sub(r'\s+', ' ', code)

    tokens = re.findall(r'\w+|[^\s\w]', code)

    normalized_tokens = []

    for token in tokens:
        if token.isidentifier() and token not in ["for", "in", "range", "print"]:
            normalized_tokens.append("VAR")
        else:
            normalized_tokens.append(token)

    return normalized_tokens