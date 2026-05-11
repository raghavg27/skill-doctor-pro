from __future__ import annotations
import json
from pathlib import Path
from typing import Literal

from rich.console import Console
from rich.table import Table
from rich import box

from .lint import lint_skill
from .models import Report

console = Console()


def find_skill_paths(root: Path) -> list[Path]:
    return sorted(
        p.parent for p in root.rglob("SKILL.md")
        if not any(part.startswith(".") for part in p.parts)
    )


def run_batch(
    root: Path,
    html_report: str | None = None,
    json_out: str | None = None,
    target: Literal["claude", "codex"] = "claude",
) -> list[Report]:
    paths = find_skill_paths(root)
    if not paths:
        console.print(f"[yellow]No SKILL.md files found under {root}[/yellow]")
        return []

    console.print(f"Found [bold]{len(paths)}[/bold] skill(s) under {root}\n")
    reports: list[Report] = []

    for p in paths:
        report = lint_skill(p, target=target)
        reports.append(report)
        grade_colors = {"A": "green", "B": "bright_green", "C": "yellow", "D": "red", "F": "bright_red"}
        color = grade_colors.get(report.grade, "white")
        fails = len([r for r in report.results if not r.passed])
        console.print(
            f"  [{color}]{report.grade} {report.score:3d}[/{color}]  {report.skill_name:<40} "
            f"[dim]{fails} issue(s)[/dim]"
        )

    reports.sort(key=lambda r: r.score, reverse=True)

    console.print("\n[bold]Leaderboard:[/bold]")
    table = Table(box=box.SIMPLE, show_header=True, header_style="bold")
    table.add_column("#", width=4)
    table.add_column("Score", width=6)
    table.add_column("Grade", width=6)
    table.add_column("Skill")
    table.add_column("Issues", width=8)

    for i, r in enumerate(reports, 1):
        color = {"A": "green", "B": "bright_green", "C": "yellow", "D": "red", "F": "bright_red"}.get(r.grade, "white")
        fails = len([x for x in r.results if not x.passed])
        table.add_row(str(i), f"[{color}]{r.score}[/{color}]", f"[{color}]{r.grade}[/{color}]",
                      r.skill_name, str(fails))
    console.print(table)

    if json_out:
        Path(json_out).write_text(json.dumps([r.to_dict() for r in reports], indent=2))
        console.print(f"[dim]JSON report → {json_out}[/dim]")

    if html_report:
        from .report_html import render_batch_html
        html = render_batch_html(reports)
        Path(html_report).write_text(html)
        console.print(f"[dim]HTML report → {html_report}[/dim]")

    return reports
