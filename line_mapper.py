def map_lines(code1, code2):
    lines1 = code1.split("\n")
    lines2 = code2.split("\n")

    copied_lines = []

    for line in lines1:
        if line.strip() in [l.strip() for l in lines2]:
            copied_lines.append(line.strip())

    return copied_lines