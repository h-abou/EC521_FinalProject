def line_count(path):
    with open(path, encoding="utf-8") as handle:
        return sum(1 for _ in handle)
