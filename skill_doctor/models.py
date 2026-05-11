from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Literal


class Severity(str, Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


@dataclass
class Location:
    file: Path
    line: int | None = None
    col: int | None = None

    def __str__(self) -> str:
        s = str(self.file)
        if self.line:
            s += f":{self.line}"
            if self.col:
                s += f":{self.col}"
        return s


@dataclass
class CheckResult:
    check_id: str
    severity: Severity
    title: str
    passed: bool
    message: str
    detail: str | None = None
    auto_fixable: bool = False
    fix_tier: int | None = None
    location: Location | None = None


@dataclass
class Report:
    skill_path: Path
    skill_name: str
    target: Literal["claude", "codex"] = "claude"
    score: int = 0
    grade: Literal["A", "B", "C", "D", "F"] = "F"
    results: list[CheckResult] = field(default_factory=list)
    duration_ms: int = 0
    schema_version: str = "1.0"

    @property
    def critical_failures(self) -> list[CheckResult]:
        return [r for r in self.results if not r.passed and r.severity == Severity.CRITICAL]

    @property
    def security_failures(self) -> list[CheckResult]:
        return [r for r in self.results if not r.passed and r.check_id.startswith("E")]

    @property
    def fixable(self) -> list[CheckResult]:
        return [r for r in self.results if not r.passed and r.auto_fixable]

    def to_dict(self) -> dict:
        return {
            "skill_path": str(self.skill_path),
            "skill_name": self.skill_name,
            "target": self.target,
            "score": self.score,
            "grade": self.grade,
            "duration_ms": self.duration_ms,
            "schema_version": self.schema_version,
            "results": [
                {
                    "check_id": r.check_id,
                    "severity": r.severity.value,
                    "title": r.title,
                    "passed": r.passed,
                    "message": r.message,
                    "detail": r.detail,
                    "auto_fixable": r.auto_fixable,
                    "fix_tier": r.fix_tier,
                    "location": str(r.location) if r.location else None,
                }
                for r in self.results
            ],
        }
