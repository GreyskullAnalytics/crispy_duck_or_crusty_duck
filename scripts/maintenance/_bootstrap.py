# Importing this file lets the scripts in this folder import common.py, by adding
# its folder to the list of places Python searches.

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "flights" / "crispy-duck-refresh" / "src"))
