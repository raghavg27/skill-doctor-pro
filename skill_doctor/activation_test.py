from __future__ import annotations
import json
import os
import time
from pathlib import Path

from rich.console import Console

console = Console()
MODEL = "claude-haiku-4-5-20251001"
EVAL_CACHE = "evals/auto.json"


def _load_skill(skill_path: Path) -> tuple[str, str]:
    import yaml
    skill_file = skill_path / "SKILL.md"
    text = skill_file.read_text(encoding="utf-8", errors="replace")
    if text.startswith("---"):
        parts = text.split("---", 2)
        fm = yaml.safe_load(parts[1]) or {}
        body = parts[2] if len(parts) > 2 else ""
    else:
        fm, body = {}, text
    return fm.get("description", ""), body


def _generate_eval_set(client, description: str, body: str) -> list[dict]:
    prompt_file = Path(__file__).parent / "prompts" / "synthesize_eval.md"
    system = prompt_file.read_text() if prompt_file.exists() else ""
    user = f"Skill description:\n{description}\n\nSkill body (excerpt):\n{body[:1500]}"

    message = client.messages.create(
        model=MODEL,
        max_tokens=1200,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    raw = message.content[0].text.strip()
    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = "\n".join(raw.split("\n")[1:])
        raw = raw.rsplit("```", 1)[0]
    return json.loads(raw).get("queries", [])


def _predict_triggers(client, description: str, queries: list[dict], n_trials: int = 3) -> list[dict]:
    results = []
    for q in queries:
        trigger_count = 0
        for _ in range(n_trials):
            msg = client.messages.create(
                model=MODEL,
                max_tokens=10,
                system=(
                    f"You have access to one skill with this description:\n\"{description}\"\n\n"
                    "Reply ONLY with 'yes' if you would activate the skill for the user query, "
                    "or 'no' if you would not."
                ),
                messages=[{"role": "user", "content": q["text"]}],
            )
            reply = msg.content[0].text.strip().lower()
            if reply.startswith("yes"):
                trigger_count += 1
        trigger_rate = trigger_count / n_trials
        results.append({**q, "trigger_rate": trigger_rate, "trials": n_trials})
        time.sleep(0.3)
    return results


def run_activation_test(skill_path: Path, api_key: str | None = None, max_cost: float = 0.10) -> None:
    try:
        import anthropic
    except ImportError:
        console.print("[red]anthropic package not installed[/red]")
        return

    api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        console.print("[red]No ANTHROPIC_API_KEY set[/red]")
        return

    client = anthropic.Anthropic(api_key=api_key)
    description, body = _load_skill(skill_path)

    if not description:
        console.print("[red]No description found in SKILL.md[/red]")
        return

    eval_path = skill_path / EVAL_CACHE
    if eval_path.exists():
        console.print(f"[dim]Loading cached eval set from {eval_path}[/dim]")
        queries = json.loads(eval_path.read_text())
    else:
        console.print("Generating synthetic eval set (12 trigger + 8 non-trigger)...")
        queries = _generate_eval_set(client, description, body)
        eval_path.parent.mkdir(exist_ok=True)
        eval_path.write_text(json.dumps(queries, indent=2))
        console.print(f"[dim]Eval set saved to {eval_path}[/dim]")

    console.print(f"Running {len(queries)} queries × 3 trials each...")
    results = _predict_triggers(client, description, queries)

    should_trigger = [r for r in results if r["expected"] == "trigger"]
    should_not = [r for r in results if r["expected"] == "no_trigger"]

    tp = sum(1 for r in should_trigger if r["trigger_rate"] >= 0.5)
    fp = sum(1 for r in should_not if r["trigger_rate"] >= 0.5)
    fn = len(should_trigger) - tp
    tn = len(should_not) - fp

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

    console.print(f"\n[bold]Activation Test Results[/bold]")
    console.print(f"  Precision: {precision:.2f}  Recall: {recall:.2f}  F1: {f1:.2f}")
    console.print(f"  TP={tp} FP={fp} TN={tn} FN={fn}")

    report = {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "queries": results,
    }
    out_path = skill_path / "activation_report.json"
    out_path.write_text(json.dumps(report, indent=2))
    console.print(f"[dim]Full report → {out_path}[/dim]")

    if recall < 0.7:
        console.print(f"[yellow]Recall {recall:.2f} < 0.7 — consider running `dr fix --tier 2` to rewrite description[/yellow]")
    if precision < 0.8:
        console.print(f"[yellow]Precision {precision:.2f} < 0.8 — description may be too broad[/yellow]")
