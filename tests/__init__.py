import sys
from pathlib import Path

# Redirect generated pycache files to a central .pycache directory
sys.pycache_prefix = str(Path(__file__).resolve().parents[1] / ".pycache")
