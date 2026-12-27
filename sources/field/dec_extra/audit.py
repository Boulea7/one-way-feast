"""Recheck the second set of commercial buildings using the same criteria as dec_east."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from sources.field.dec_east.audit import run


if __name__ == '__main__':
    run(HERE)
