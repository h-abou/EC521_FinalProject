import os


def list_names(path):
    return "\n".join(sorted(os.listdir(path))) + "\n"
