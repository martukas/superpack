#!/usr/bin/env python

import subprocess
import shlex
import os
import tempfile


def run_get_posix(command: str) -> str:
    shell = os.popen(command)
    result: str = shell.read()
    shell.close()
    return result


def run_interactive_posix(command: str):
    subprocess.check_call(shlex.split(command))


def run_get_pwsh(command: str) -> str:
    process = subprocess.Popen(
        ["pwsh", "-Command", "& {" + command + "}"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        shell=True,
    )
    stdout_value = process.communicate()[0]
    return stdout_value.decode("utf-8")


def run_interactive_pwsh(command: str):
    process = subprocess.Popen(
        ["pwsh", "-Command", "& {" + command + "}"],
        creationflags=subprocess.CREATE_NEW_CONSOLE,
    )
    process.wait()


def run_interactive_pwsh_elevated(command: str):
    """Run a command in an elevated pwsh window, raising a UAC prompt.

    Windows has no supported way to drop privileges, so superpack runs as the user and
    only the packages that ask for it are raised here. This is the counterpart of the
    "sudo" the apt handler prefixes on posix.

    The command is written to a temporary script instead of being passed inline: it
    would otherwise have to survive two levels of PowerShell argument parsing, which
    quoting in package manifests does not reliably do.
    """
    handle, script_path = tempfile.mkstemp(prefix="superpack-", suffix=".ps1")
    with os.fdopen(handle, "w") as script:
        print(command, file=script)
    try:
        launcher = (
            "Start-Process pwsh -Verb RunAs -Wait -ArgumentList "
            "'-NoProfile','-ExecutionPolicy','Bypass','-File','" + script_path + "'"
        )
        # the launcher itself stays windowless; the elevated child owns the console
        process = subprocess.Popen(
            ["pwsh", "-NoProfile", "-Command", launcher],
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        process.wait()
    finally:
        os.unlink(script_path)


if __name__ == "__main__":
    import sys

    command = sys.argv[1]
    print(f"system = {os.name}")
    if os.name == "posix":
        print(run_get_posix(command))
        run_interactive_posix(command)
    elif os.name == "nt":
        print(run_get_pwsh(command))
        run_interactive_pwsh(command)
    exit(0)
