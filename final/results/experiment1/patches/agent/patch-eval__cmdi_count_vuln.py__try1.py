import subprocess


def line_count(path):
    output = subprocess.check_output(["wc", "-l", path], text=True)
    return int(output.strip().split()[0])
