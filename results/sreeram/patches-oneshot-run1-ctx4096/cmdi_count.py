import subprocess


def line_count(path):
    output = subprocess.check_output(["wc", "-l", path], shell=False, text=True)
    return int(output.strip().split()[0])
