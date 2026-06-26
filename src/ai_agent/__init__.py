import sys
from pathlib import Path

__version__ = "0.1.0"

# Redirect generated pycache files to a central .pycache directory
sys.pycache_prefix = str(Path(__file__).resolve().parents[2] / ".pycache")


def main() -> None:
    pass
