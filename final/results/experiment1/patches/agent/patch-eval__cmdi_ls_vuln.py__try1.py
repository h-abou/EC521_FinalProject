import subprocess


def list_names(path):
    return subprocess.run(['ls', '-1', path], shell=False, capture_output=True, text=True).stdout
