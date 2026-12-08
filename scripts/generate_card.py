#!/usr/bin/env python3
"""Entrypoint invoked by GitHub Actions to refresh the OLED hero profile card."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_profile import generate_hero


def main() -> None:
    out_path = os.environ.get("OUT_PATH", "assets/profile.svg")
    generate_hero(out_path, theme="dark")


if __name__ == "__main__":
    main()
