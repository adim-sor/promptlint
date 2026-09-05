"""Command line entry point for promptlint."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .linter import lint_file
from .model import LintConfig


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="promptlint",
        description="Lint markdown prompt files for structural problems.",
    )
    parser.add_argument("paths", nargs="+", type=Path, help="files or directories to scan")
    parser.add_argument("--max-tokens", type=int, default=800, help="token budget per file")
    parser.add_argument("--max-line-length", type=int, default=200, help="longest allowed line")
    parser.add_argument("--json", action="store_true", dest="as_json", help="emit a JSON array")
    parser.add_argument("--quiet", action="store_true", help="only report the exit code")
    return parser


def collect_files(paths: list[Path]) -> list[Path]:
    files: list[Path] = []
    for path in paths:
        if path.is_dir():
            files.extend(sorted(path.glob("*.md")))
        else:
            files.append(path)
    return files


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.max_tokens < 1 or args.max_line_length < 1:
        print("promptlint: limits must be positive", file=sys.stderr)
        return 2
    config = LintConfig(max_tokens=args.max_tokens, max_line_length=args.max_line_length)
    files = collect_files(args.paths)
    findings = []
    for path in files:
        if not path.is_file():
            print(f"promptlint: cannot read {path}", file=sys.stderr)
            return 2
        findings.extend(lint_file(path, config))
    findings.sort(key=lambda item: (item.path, item.line, item.rule))
    if args.as_json:
        print(json.dumps([item.as_dict() for item in findings], indent=2))
    elif not args.quiet:
        for item in findings:
            print(item.render())
        print(f"checked {len(files)} file(s), {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
