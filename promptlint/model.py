"""Dataclasses shared by the prompt linter and its CLI."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

HEADING_RULE = "#"


@dataclass(frozen=True)
class Finding:
    """A single lint result tied to a file and a line number."""

    path: str
    line: int
    rule: str
    message: str

    def as_dict(self) -> dict[str, object]:
        return {
            "path": self.path,
            "line": self.line,
            "rule": self.rule,
            "message": self.message,
        }

    def render(self) -> str:
        return f"{self.path}:{self.line}: {self.rule}: {self.message}"


@dataclass(frozen=True)
class Heading:
    """A markdown heading plus the 1-based line it was found on."""

    text: str
    level: int
    line: int

    @property
    def key(self) -> str:
        return " ".join(self.text.lower().split())


@dataclass
class PromptFile:
    """A prompt document split into lines."""

    path: Path
    lines: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(self.lines)

    def headings(self) -> list[Heading]:
        found: list[Heading] = []
        for number, raw in enumerate(self.lines, start=1):
            stripped = raw.strip()
            if not stripped.startswith(HEADING_RULE):
                continue
            level = len(stripped) - len(stripped.lstrip(HEADING_RULE))
            if level > 6:
                continue
            rest = stripped[level:]
            if rest and not rest.startswith(" "):
                continue
            title = rest.strip()
            if title:
                found.append(Heading(text=title, level=level, line=number))
        return found


@dataclass(frozen=True)
class LintConfig:
    """Thresholds applied to every prompt file."""

    max_tokens: int = 800
    max_line_length: int = 200
    allow_duplicate_headings: bool = False


def estimate_tokens(text: str) -> int:
    """Rough token estimate based on whitespace-separated words."""
    return len(text.split())
