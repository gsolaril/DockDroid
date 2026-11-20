"""Run the command line as `python -m src`."""

import sys

from .main import CLI

if __name__ == "__main__":
    sys.exit(CLI.run())
