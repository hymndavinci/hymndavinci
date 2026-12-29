#!/usr/bin/env python3
"""Put the newest radar digest in the README, between the RADAR markers."""

import json
import re
import sys
import urllib.request

SOURCE = "https://raw.githubusercontent.com/hymndavinci/radar/main/radar.json"
DIGEST = "https://github.com/hymndavinci/radar/blob/main/digests/{date}.md"
BLOCK = re.compile(r"(<!-- RADAR:START -->\n).*?(\n<!-- RADAR:END -->)", re.S)


def render(data: dict) -> str:
    digest = max(data["digests"], key=lambda d: d["date"])
    date, names = digest["date"], [repo["name"] for repo in digest["repos"]]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date) or not names:
        raise ValueError(f"unexpected digest: {date!r} with {len(names)} repos")
    for name in names:
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", name, re.A):
            raise ValueError(f"unexpected repository name: {name!r}")
    links = ", ".join(f"[`{name}`](https://github.com/{name})" for name in names)
    return f"**{date}** · {links} — [Read digest]({DIGEST.format(date=date)})"


def main(path: str = "README.md") -> None:
    with urllib.request.urlopen(SOURCE, timeout=30) as response:
        line = render(json.load(response))
    with open(path, encoding="utf-8") as file:
        readme = file.read()
    updated, count = BLOCK.subn(lambda m: m[1] + line + m[2], readme)
    if count != 1:
        raise SystemExit(f"expected one RADAR block in {path}, found {count}")
    if updated != readme:
        with open(path, "w", encoding="utf-8") as file:
            file.write(updated)
    print(line)


if __name__ == "__main__":
    main(*sys.argv[1:])
