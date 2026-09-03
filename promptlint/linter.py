"""Rule implementations for promptlint."""

from __future__ import annotations

from pathlib import Path

from .model import Finding, Heading, LintConfig, PromptFile, estimate_tokens


def load_prompt(path: Path) -> PromptFile:
    """Read a prompt file as UTF-8 and split it into lines."""
    text = path.read_text(encoding="utf-8")
    return PromptFile(path=path, lines=text.splitlines())


def check_missing_title(prompt: PromptFile, headings: list[Heading]) -> list[Finding]:
    """Report files that never open with a level 1 heading."""
    if any(heading.level == 1 for heading in headings):
        return []
    return [Finding(str(prompt.path), 1, "missing-title", "prompt has no level 1 heading")]


def check_empty_sections(prompt: PromptFile, headings: list[Heading]) -> list[Finding]:
    """Report headings whose body runs straight into the next heading."""
    findings: list[Finding] = []
    for index, heading in enumerate(headings):
        stop = len(prompt.lines)
        for later in headings[index + 1:]:
            if later.level <= heading.level:
                stop = later.line - 1
                break
        body = prompt.lines[heading.line:stop]
        if not any(line.strip() for line in body):
            findings.append(
                Finding(
                    str(prompt.path),
                    heading.line,
                    "empty-section",
                    f"section '{heading.text}' has no body text",
                )
            )
    return findings


def check_duplicate_headings(
    prompt: PromptFile, headings: list[Heading], config: LintConfig
) -> list[Finding]:
    """Report repeated heading text unless the config allows it."""
    if config.allow_duplicate_headings:
        return []
    seen: dict[str, Heading] = {}
    findings: list[Finding] = []
    for heading in headings:
        first = seen.get(heading.key)
        if first is None:
            seen[heading.key] = heading
            continue
        findings.append(
            Finding(
                str(prompt.path),
                heading.line,
                "duplicate-heading",
                f"heading '{heading.text}' repeats line {first.line}",
            )
        )
    return findings


def check_long_lines(prompt: PromptFile, config: LintConfig) -> list[Finding]:
    """Report single lines over the configured character limit."""
    findings: list[Finding] = []
    for number, line in enumerate(prompt.lines, start=1):
        if len(line) > config.max_line_length:
            findings.append(
                Finding(
                    str(prompt.path),
                    number,
                    "long-line",
                    f"line is {len(line)} chars, limit {config.max_line_length}",
                )
            )
    return findings


def check_token_budget(prompt: PromptFile, config: LintConfig) -> list[Finding]:
    """Report files whose rough token estimate exceeds the budget."""
    total = estimate_tokens(prompt.text)
    if total <= config.max_tokens:
        return []
    return [
        Finding(
            str(prompt.path),
            1,
            "token-budget",
            f"prompt is about {total} tokens, limit {config.max_tokens}",
        )
    ]


def lint_prompt(prompt: PromptFile, config: LintConfig | None = None) -> list[Finding]:
    """Run every rule over an in-memory prompt and sort the findings."""
    settings = config or LintConfig()
    headings = prompt.headings()
    findings: list[Finding] = []
    findings.extend(check_missing_title(prompt, headings))
    findings.extend(check_empty_sections(prompt, headings))
    findings.extend(check_duplicate_headings(prompt, headings, settings))
    findings.extend(check_long_lines(prompt, settings))
    findings.extend(check_token_budget(prompt, settings))
    findings.sort(key=lambda item: (item.line, item.rule))
    return findings


def lint_file(path: Path, config: LintConfig | None = None) -> list[Finding]:
    """Load a file from disk and lint it."""
    return lint_prompt(load_prompt(path), config)
