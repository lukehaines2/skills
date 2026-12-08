#!/usr/bin/env python3
"""Copy formatted gh-rename names without a trailing newline."""

import re
import subprocess
import sys


def main():
    names = sys.argv[1:]
    if not names or any(
        re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", name) is None
        for name in names
    ):
        sys.exit("Provide formatted names containing only letters, digits and single separating hyphens.")
    try:
        subprocess.run(["/usr/bin/pbcopy"], input="\n".join(names).encode("ascii"), check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Could not copy to clipboard: {error}")
    print("Copied to clipboard.")


if __name__ == "__main__":
    main()
