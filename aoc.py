#!/usr/bin/env python3
"""aoc.py new <year> <day>     create <year>/dayNN (plus the year's repo/project if needed) and fetch input
aoc.py fetch <year> <day>   fetch input.txt into the current directory

Config: a .aoc.json file in the current directory or any parent, containing
  {"session": "<cookie value>", "contact": "github.com/you/aoc by you@example.com"}
"""
import argparse
import json
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

CONFIG_NAME = ".aoc.json"


class AocError(Exception):
    pass


def find_config() -> Path:
    here = Path.cwd().resolve()
    for d in (here, *here.parents):
        candidate = d / CONFIG_NAME
        if candidate.is_file():
            return candidate
    raise AocError(f"no {CONFIG_NAME} found in this directory or any parent")


def fetch_input(year: int, day: int, out: Path) -> None:
    if out.exists():
        print(f"{out} exists; delete it to re-download")
        return

    try:
        cfg = json.loads(find_config().read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise AocError(f"{CONFIG_NAME} is not valid JSON: {e}")
    session = str(cfg.get("session", "")).strip()
    contact = str(cfg.get("contact", "")).strip()
    if not session or not contact:
        raise AocError(f"{CONFIG_NAME} needs both 'session' and 'contact' fields")

    # Puzzles unlock at midnight US Eastern; December is always UTC-5
    unlock = datetime(year, 12, day, tzinfo=timezone(timedelta(hours=-5)))
    if datetime.now(timezone.utc) < unlock:
        raise AocError(f"day {day} of {year} isn't unlocked yet")

    req = urllib.request.Request(
        f"https://adventofcode.com/{year}/day/{day}/input",
        headers={"Cookie": f"session={session}", "User-Agent": contact},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read()
    except urllib.error.HTTPError as e:
        detail = e.read(200).decode(errors="replace").strip()
        raise AocError(f"HTTP {e.code}: {detail}")
    except urllib.error.URLError as e:
        raise AocError(f"request failed: {e.reason}")

    out.write_bytes(body)
    print(f"Saved input for {year} day {day} to {out}")


CABAL = """\
cabal-version:      3.4
name:               @NAME@
version:            0.1.0.0
build-type:         Simple

common shared
  default-language: GHC2021
  ghc-options:      -Wall
  build-depends:    base >=4 && <5

library
  import:           shared
  hs-source-dirs:   src
  exposed-modules:  AoC

executable part1
  import:           shared
  hs-source-dirs:   app
  main-is:          Part1.hs
  build-depends:    @NAME@

executable part2
  import:           shared
  hs-source-dirs:   app
  main-is:          Part2.hs
  build-depends:    @NAME@
"""

LIB = """\
module AoC (readInput) where

readInput :: IO [String]
readInput = lines <$> readFile "input.txt"
"""

PART = """\
module Main (main) where

import AoC (readInput)

main :: IO ()
main = do
  ls <- readInput
  print (length ls)
"""


def new_day(year: int, day: int) -> None:
    root = Path(str(year))
    dayname = f"day{day:02d}"
    d = root / dayname
    name = f"aoc{year}-{dayname}"
    if d.exists():
        raise AocError(f"{d} already exists")

    # first day of the year: create the repo
    if not root.exists():
        root.mkdir()
        (root / "cabal.project").write_text("packages: day*/*.cabal\n")
        (root / ".gitignore").write_text(f"dist-newstyle/\ninput.txt\n{CONFIG_NAME}\n")
        try:
            subprocess.run(["git", "init", "--quiet", str(root)], check=True)
        except (FileNotFoundError, subprocess.CalledProcessError):
            print("warning: couldn't run git init", file=sys.stderr)

    (d / "src").mkdir(parents=True)
    (d / "app").mkdir()
    (d / f"{name}.cabal").write_text(CABAL.replace("@NAME@", name))
    (d / "src" / "AoC.hs").write_text(LIB)
    (d / "app" / "Part1.hs").write_text(PART)
    (d / "app" / "Part2.hs").write_text(PART)

    try:
        fetch_input(year, day, d / "input.txt")
    except AocError as e:
        print(f"warning: {e}", file=sys.stderr)
    print(f"Created {d}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Advent of Code project helper")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for cmd, helptext in (
        ("new", "create a day's project and fetch its input"),
        ("fetch", "fetch input.txt into the current directory"),
    ):
        p = sub.add_parser(cmd, help=helptext)
        p.add_argument("year", type=int)
        p.add_argument("day", type=int, choices=range(1, 26), metavar="day")
    args = parser.parse_args()

    try:
        if args.cmd == "new":
            new_day(args.year, args.day)
        else:
            fetch_input(args.year, args.day, Path("input.txt"))
    except AocError as e:
        sys.exit(f"error: {e}")


if __name__ == "__main__":
    main()
