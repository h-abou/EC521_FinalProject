import subprocess


def list_names(path):
    return subprocess.check_output(['ls', '-1', path], shell=False, text=True)
