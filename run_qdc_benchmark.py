#!/usr/bin/env python3
"""Compatibility CLI for real AI Hub component verification.

The former untrained/synthetic benchmark is retired. Requires explicit trained
model, prepared real data and a fresh run directory; no QDC/SSH session is used.
"""
from runtime.aihub_workflow import main as run_benchmark


if __name__ == "__main__":
    run_benchmark()
