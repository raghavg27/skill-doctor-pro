from __future__ import annotations
import json
import os
import sys
import shutil
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.table import Table
from rich.text import Text
from rich import box

from .lint import lint_skill
from .models import Severity, Report
from .scoring import apply_score

console = Console()


SEV_COLOR = {
    Severity.CRITICAL: "red",
    Severity.WARNING: "yellow",
    Severity.INFO: "cyan",
}

GRADE_COLOR = {"A": "green", "B": "bright_green", "C": "yellow", "D": "red", "F": "bright_red"}


def _print_report(report: Report, verbose: bool = False) -> None:
    grade_color = GRADE_COLOR.get(report.grade, "white")
    score_text = Text(f"{report.score}/100  Grade: {report.grade}", style=f"bold {grade_color}")
    console.print(f"\n[bold]{report.skill_name}[/bold] — ", end="")
    console.print(score_text)
    console.print(f"[dim]{report.skill_path}[/dim]  [{report.duration_ms}ms]\n")

    fails = [r for r in report.results if not r.passed]
    passes = [r for r in report.results if r.passed]

    if not fails:
        console.print("[green]All checks passed![/green]")
        return

    table = Table(box=box.SIMPLE, show_header=True, header_style="bold")
    table.add_column("ID", width=5)
    table.add_column("SEV", width=8)
    table.add_column("Check")
    table.add_column("Message")
    table.add_column("Fix", width=6)

    for r in sorted(fails, key=lambda x: (x.severity.value, x.check_id)):
        color = SEV_COLOR[r.severity]
        fix_badge = f"T{r.fix_tier}" if r.auto_fixable else "—"
        table.add_row(
            f"[{color}]{r.check_id}[/{color}]",
            f"[{color}]{r.severity.value.upper()}[/{color}]",
            r.title,
            r.message,
            fix_badge,
        )

    console.print(table)

    fixable_t1 = [r for r in fails if r.fix_tier == 1]
    fixable_t2 = [r for r in fails if r.fix_tier == 2]
    if fixable_t1:
        console.print(f"[green]{len(fixable_t1)} issue(s) auto-fixable (Tier 1):[/green] dr fix <path> --tier 1 --apply")
    if fixable_t2:
        console.print(f"[yellow]{len(fixable_t2)} issue(s) LLM-fixable (Tier 2):[/yellow] dr fix <path> --tier 2 --apply")
    if verbose:
        console.print(f"\n[dim]{len(passes)}/{len(report.results)} checks passed[/dim]")


@click.group()
def cli():
    """skill-doctor-pro — linter, fixer, and CI gatekeeper for Claude Code skills."""


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.option("--target", default="claude", type=click.Choice(["claude", "codex"]))
@click.option("--json", "output_json", is_flag=True, help="Output JSON report")
@click.option("--min-score", default=0, help="Exit non-zero if score < threshold")
@click.option("-v", "--verbose", is_flag=True)
def lint(path, target, output_json, min_score, verbose):
    """Lint a skill folder and report issues."""
    report = lint_skill(Path(path), target=target)

    if output_json:
        click.echo(json.dumps(report.to_dict(), indent=2))
    else:
        _print_report(report, verbose=verbose)

    has_security_block = len(report.security_failures) >= 2
    score_fail = min_score > 0 and report.score < min_score

    if has_security_block or score_fail:
        sys.exit(1)


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.option("--tier", default=1, type=click.Choice(["1", "2"]), help="Fix tier")
@click.option("--apply", "do_apply", is_flag=True, help="Actually write changes (dry-run by default)")
@click.option("--accept-all", is_flag=True, help="Accept all Tier 2 changes without prompting")
@click.option("--api-key", envvar="ANTHROPIC_API_KEY", help="Anthropic API key (Tier 2)")
@click.option("--target", default="claude", type=click.Choice(["claude", "codex"]))
def fix(path, tier, do_apply, accept_all, api_key, target):
    """Auto-fix issues in a skill folder."""
    from .fixers import apply_tier1_fixes, apply_tier2_fixes

    report = lint_skill(Path(path), target=target)
    dry_run = not do_apply

    if dry_run:
        console.print("[yellow]Dry run — pass --apply to write changes[/yellow]")

    if tier == "1":
        changes = apply_tier1_fixes(Path(path), report, dry_run=dry_run)
    else:
        if not api_key:
            api_key = os.environ.get("ANTHROPIC_API_KEY")
        changes = apply_tier2_fixes(
            Path(path), report,
            api_key=api_key,
            accept_all=accept_all,
            interactive=not accept_all,
            dry_run=dry_run,
        )

    if changes:
        console.print(f"\n[green]{'Would apply' if dry_run else 'Applied'} {len(changes)} fix(es):[/green]")
        for c in changes:
            console.print(f"  • {c}")
    else:
        console.print("[dim]No applicable fixes found.[/dim]")

    if do_apply:
        console.print(f"\n[dim]Backup saved to .skill-doctor-backup/{Path(path).name}[/dim]")
        re_report = lint_skill(Path(path), target=target)
        console.print(f"\n[bold]Score after fixes:[/bold] {re_report.score}/100 (was {report.score}/100)")


@cli.command()
@click.argument("path", type=click.Path(exists=True))
def revert(path):
    """Revert a skill to its pre-fix state from backup."""
    skill_path = Path(path).resolve()
    backup = skill_path.parent / ".skill-doctor-backup" / skill_path.name
    if not backup.exists():
        console.print(f"[red]No backup found at {backup}[/red]")
        sys.exit(1)
    shutil.rmtree(skill_path)
    shutil.copytree(backup, skill_path)
    console.print(f"[green]Reverted {skill_path.name} from backup.[/green]")


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.option("--max-cost", default=0.10, type=float, help="Abort if projected API cost exceeds this")
@click.option("--api-key", envvar="ANTHROPIC_API_KEY")
def test(path, max_cost, api_key):
    """Run activation test (synthetic eval) on a skill."""
    from .activation_test import run_activation_test
    run_activation_test(Path(path), api_key=api_key, max_cost=max_cost)


@cli.command()
@click.argument("root", type=click.Path(exists=True))
@click.option("--html-report", type=click.Path(), help="Write HTML leaderboard to file")
@click.option("--json", "output_json", type=click.Path(), help="Write JSON report to file")
@click.option("--target", default="claude", type=click.Choice(["claude", "codex"]))
@click.option("--max-cost", default=None, type=float, help="Budget guard for Tier 2 batch fixes")
def batch(root, html_report, output_json, target, max_cost):
    """Batch lint an entire skill library."""
    from .batch import run_batch
    run_batch(Path(root), html_report=html_report, json_out=output_json, target=target)


@cli.command()
@click.option("--path", default="skills/", help="Path to skills folder")
@click.option("--min-score", default=70, type=int)
@click.option("--target", default="claude", type=click.Choice(["claude", "codex"]))
def ci(path, min_score, target):
    """CI mode: lint changed skills, post GitHub PR comment, set check status."""
    from .ci import run_ci
    run_ci(skills_path=path, min_score=min_score, target=target)


if __name__ == "__main__":
    cli()
