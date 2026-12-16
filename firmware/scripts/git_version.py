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
# If Git cannot verify cleanliness, mark the build dirty rather than claiming a clean tree.
is_dirty = git("status", "--porcelain", "--untracked-files=no") != ""
version = "unknown" if commit is None else commit + ("-dirty" if is_dirty else "")
print(f"Firmware version: {version}")

env.Append(CPPDEFINES=[("FIRMWARE_VERSION", env.StringifyMacro(version))])
