import subprocess


def ping_host(host):
    return subprocess.check_output("echo pinging " + host, shell=True, text=True)
