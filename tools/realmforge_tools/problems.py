"""Validation problems reported to the user (and to agents via the Claude Code hook)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class Problem:
    """One validation error, pointing at a file and (optionally) a field inside it. A ``warning`` is reported like
    an error but fails nothing: a rough guide the content leaves (RLM-627)."""

    file: str
    location: str
    message: str
    warning: bool = False

    def __str__(self) -> str:
        where = f"{self.file}: {self.location}" if self.location else self.file
        return f"{where}: {self.message}"


class ValidationFailed(Exception):
    """Raised when content cannot be loaded or validated. Carries every problem found, not just the first: the errors
    in ``problems`` and the warnings next to them in ``warnings``."""

    def __init__(self, problems: list[Problem]) -> None:
        self.problems = sorted(problem for problem in problems if not problem.warning)
        self.warnings = sorted(problem for problem in problems if problem.warning)
        super().__init__("\n".join(str(p) for p in self.problems))
