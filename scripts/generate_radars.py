#!/usr/bin/env python3
"""Entrypoint invoked by GitHub Actions to refresh dark & light activity telemetry matrices."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_profile import generate_activities


def main() -> None:
    generate_activities(
        dark_path="assets/radar-langs.svg",
        light_path="assets/radar-focus.svg",
    )


if __name__ == "__main__":
    main()
