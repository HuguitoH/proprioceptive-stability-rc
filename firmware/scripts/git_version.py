Import("env")
import subprocess


def git(*args):
    try:
        return subprocess.check_output(
            ["git", *args], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (FileNotFoundError, subprocess.CalledProcessError):
        return None


commit = git("rev-parse", "--short", "HEAD")
status = git("status", "--porcelain")
version = "unknown" if commit is None else commit + ("-dirty" if status else "")

env.Append(CPPDEFINES=[("FIRMWARE_VERSION", env.StringifyMacro(version))])
