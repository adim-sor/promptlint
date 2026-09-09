# promptlint

A small linter for markdown prompt files. It catches the things that quietly break a prompt pack: headings with no body, repeated section names, lines that run too long, and files that grow past a token budget.

```console
$ python -m promptlint.cli prompts/*.md --max-tokens 800
prompts/system.md:12: empty-section: section 'Examples' has no body text
prompts/system.md:31: long-line: line is 214 chars, limit 200
checked 2 file(s), 2 finding(s)
```

Exit code is `0` when the files are clean, `1` when at least one finding is reported, and `2` for bad arguments or an unreadable path. That makes it easy to drop into a pre-commit hook later.

## Install

Python 3.10 or newer is enough, there are no third-party packages.

```console
git clone https://github.com/adim-sor/promptlint
cd promptlint
python -m unittest discover -s tests
```

If you would rather not clone, copy the `promptlint/` directory next to your prompts and run it as a module from there.

## How it works

Each file is read as UTF-8, split into lines, and scanned for ATX headings. Every rule is a small function in `promptlint/linter.py` that returns `Finding` objects; the CLI collects them, sorts by file and line, and prints one line per finding.

The token count is a rough estimate. The text is split on whitespace and each word counts as one token, so real tokenizers usually report a slightly higher number. Treat `--max-tokens` as a budget with some slack rather than an exact cut-off.

## Options

| Flag | Default | What it does |
| --- | --- | --- |
| `--max-tokens` | `800` | Token budget per file |
| `--max-line-length` | `200` | Longest allowed line, in characters |
| `--json` | off | Print findings as a JSON array |
| `--quiet` | off | Skip the report, keep the exit code |

Arguments can be files or directories. Directories are scanned for `*.md` files, sorted by name.

`--json` prints the same findings as objects, which is handy when a script needs to count rules:

```console
$ python -m promptlint.cli prompts/ --json
[
  {
    "path": "prompts/system.md",
    "line": 12,
    "rule": "empty-section",
    "message": "section 'Examples' has no body text"
  }
]
```

## Rules

- `missing-title`: the file has no level 1 heading.
- `empty-section`: a heading is followed by another heading of the same or higher level, with no text between them.
- `duplicate-heading`: the same heading text appears twice, compared case-insensitively with whitespace collapsed.
- `long-line`: a single line is longer than `--max-line-length`.
- `token-budget`: the whole file is over `--max-tokens`.

## Project layout

```
promptlint/model.py    dataclasses for findings, headings and config
promptlint/linter.py   the five rules
promptlint/cli.py      argument parsing and reporting
tests/test_linter.py   unittest coverage for rules and CLI
pyproject.toml         package metadata
```

## Limitations

Only ATX headings (`## like this`) are understood; underlined headings are ignored. The linter never rewrites a file, so every fix is a manual edit.

## License

MIT. See [LICENSE](LICENSE). Source: https://github.com/adim-sor/promptlint
