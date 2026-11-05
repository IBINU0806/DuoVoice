"""Safe deterministic regressions. Never modifies user databases or downloads models.

Run real model integration separately with benchmarks/run_pipeline_replay.py.
"""
from pathlib import Path
import sys
import unittest


def run_tests():
    root = Path(__file__).resolve().parent
    suite = unittest.defaultTestLoader.discover(str(root / "tests"))
    return unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()


if __name__ == "__main__":
    sys.exit(0 if run_tests() else 1)
