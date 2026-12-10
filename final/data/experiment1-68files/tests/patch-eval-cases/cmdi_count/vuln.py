import subprocess


def line_count(path):
    output = subprocess.check_output("wc -l " + path, shell=True, text=True)
    return int(output.strip().split()[0])
