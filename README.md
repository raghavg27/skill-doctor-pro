# skill-doctor-pro

> **The auto-fixing linter, activation tester, and CI gatekeeper for Claude Code skills and Codex plugins. Stop shipping skills that never trigger.**

[![PyPI](https://img.shields.io/pypi/v/skill-doctor.svg)](https://pypi.org/project/skill-doctor/) [![CI](https://github.com/skill-doctor-pro/skill-doctor-pro/actions/workflows/ci.yml/badge.svg)](https://github.com/skill-doctor-pro/skill-doctor-pro/actions) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

```bash
pip install skill-doctor
dr lint ./my-skill        # 5 seconds. 30+ checks. 0 API calls.
dr fix  ./my-skill --apply # deterministic + LLM-assisted fixes
dr test ./my-skill         # synthetic activation eval
```

---

## The problem (this part is uncomfortable)

> **73% of popular Claude Code skills are silently broken.**
> — [thestack_ai, "I Audited 214 Claude Code Skills" (Mar 2026)](https://dev.to/thestack_ai/i-audited-214-claude-code-skills-73-were-silently-broken-2m9a)

156 of 214 popular skills audited had structural issues that **prevent activation**. The user installs the skill. Claude doesn't fire it. The user blames Claude. The author blames the user. Nobody sees the actual bug, which is in the SKILL.md frontmatter.

It gets worse. Claude Code v2.1.129 quietly shipped a setting called [`skillListingBudgetFraction`](https://claudefa.st/blog/guide/mechanics/skill-listing-budget) that **silently truncates skill descriptions exceeding ~1% of the context window**. Authors don't know their description was cut. Users don't know either. The skill activates inconsistently and nobody can explain why.

So we have:

- A trigger mechanism (the `description` field) that almost nobody writes correctly.
- A truncation mechanism that punishes long descriptions without telling anyone.
- A growing ecosystem of 1,000+ skills, most of which were never QA'd against either.
- One free linter (`pulser`) that **reports** problems but does not **fix** them.
- Anthropic's own [`skill-creator`](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview) which is excellent for *authoring* a new skill but doesn't audit existing ones, doesn't run in CI, and doesn't bulk-process libraries.

The skill ecosystem is one giant invisible bug. `skill-doctor-pro` is the diagnostic.

---

## Who this is for

### If you write skills

You spent two days building a skill. It works perfectly when you tell Claude *"use my skill to do X."* But when a real user types their natural request, Claude ignores it.

`skill-doctor-pro` tells you exactly why. The description is too long. Too short. Doesn't have an imperative. Doesn't include the trigger keywords. Starts with a passive voice opener Anthropic explicitly warns against. The frontmatter has a typo. The bundled script doesn't have a shebang. The folder name doesn't match the `name` field. There are 31 things that can go wrong; `dr lint` finds them in 5 seconds. `dr fix` fixes the deterministic ones in zero LLM tokens. `dr fix --tier 2` rewrites your description with Claude Haiku and shows you a diff before applying anything.

### If you maintain a marketplace or awesome-list

You curate skills. Right now you eyeball PRs. There are too many of them. You merge things that look fine and quietly degrade your list's quality.

Add `skill-doctor-pro/action@v1` to your repo's CI. Every PR gets a comment with a score and a list of issues. Anything below your threshold (default 70) is auto-blocked. Your list stays clean. Authors get fast, useful feedback. You get your evenings back.

### If you run an enterprise platform team

You maintain an internal skill registry that 1,000+ engineers depend on. Skills rot — descriptions drift as features change, scripts break when dependencies update, new skills get checked in without review.

Schedule `dr batch /our-registry --html-report weekly.html` in cron. Email the dashboard to skill owners. Track scores over time. Catch regressions before users hit them.

### If you just *use* skills (you are not forgotten)

You probably won't run `skill-doctor-pro` directly. But every time a marketplace adopts the CI Action, every time an author runs the linter before publishing, the next skill you install is more likely to actually work. That's the indirect benefit, and it's the whole reason this exists.

---

## How it works

### 30+ checks across 6 dimensions

| Group | Examples | Why it matters |
|---|---|---|
| **Frontmatter** | `name` matches folder, `description` exists, valid YAML | If frontmatter doesn't parse, the skill never loads. |
| **Description quality** | Length 30–1024 chars, contains "use when", imperative voice, no first-person, has trigger keywords | The description is the **sole signal** Claude uses to decide whether to consult the skill. Get this wrong and nothing else matters. |
| **Body content** | <500 lines, examples present, references resolve, no absolute paths | Anthropic's recommended ceiling. Broken references mean broken skills. |
| **Bundled assets** | Scripts have shebangs, no dead references, package builds | Distribution-time failures. |
| **Security** | No `curl \| sh`, no leaked API keys, no `eval(input())` | We refuse to ship skills with these patterns. |
| **Activation** *(optional)* | Synthetic eval: 12 should-trigger queries, 8 near-misses, 3x sampling | Confirms the description actually fires Claude. Costs ~5¢ per skill. |

Each check has a severity (CRITICAL / WARNING / INFO), an `auto_fixable` flag, and a documented rationale. Full catalog at [`references/checks-catalog.md`](references/checks-catalog.md).

### Three tiers of fixing — you choose how aggressive

```
Tier 1 (deterministic, free, instant)
  └─ Rename folder to kebab-case. Add shebangs. Format YAML. No LLM.

Tier 2 (LLM-assisted, ~$0.005/skill, with diff preview)
  └─ Rewrite description for triggering. Scaffold examples. You confirm every change.

Tier 3 (advisory only, never auto)
  └─ "Consider splitting this 800-line SKILL.md." We never touch it for you.
```

Every fix is preceded by a backup. `dr revert ./my-skill` always works.

### Activation test — the bit that's actually new

Other linters check structure. `skill-doctor-pro` also checks **whether your skill triggers**.

```bash
dr test ./my-skill
```

Generates 20 synthetic queries (Anthropic's recommended pattern: realistic, substantive, with file paths and casual phrasing — not "format this data"). 12 are should-trigger; 8 are should-not-trigger near-misses (the queries that share keywords with your skill but actually need something else). Runs each query 3 times. Reports precision, recall, F1.

If your activation rate is low, it points at the specific description fragments that are failing and offers a Tier 2 rewrite.

This is what `pulser` doesn't do. This is what `skill-creator` does — but only when you're actively authoring a new skill, not as a one-shot audit on a folder you cloned from GitHub.

---

## Quick start

### Audit a single skill

```bash
pip install skill-doctor
dr lint ./my-skill
```

Output:

```
skill-doctor-pro v0.1.0
Auditing: ./my-skill

Score: 64 / 100  (Grade: D)
Status: BLOCKING — 1 critical issue

CRITICAL  B01  Description is 1,247 characters (max 1,024 — will be silently truncated)
WARNING   B04  Description lacks imperative trigger phrase ("Use this skill when...")
WARNING   C07  No examples section found
INFO      D02  references/old-notes.md is not referenced from SKILL.md (dead weight)

Run `dr fix ./my-skill --tier 1 --apply` to fix 2 issues automatically.
Run `dr fix ./my-skill --tier 2` to preview LLM-assisted description rewrite.
```

### Auto-fix the deterministic issues

```bash
dr fix ./my-skill --tier 1 --apply
```

Shows a unified diff. Backs up the original. Applies the fix. Reruns the lint.

### Rewrite a struggling description

```bash
dr fix ./my-skill --tier 2
```

Calls Claude Haiku 4.5 with a frozen rewrite prompt. Shows you the before/after. You accept or reject. (`--apply` skips the confirmation prompt and accepts everything; `--interactive` walks you through change-by-change.)

### Test if it actually triggers

```bash
export ANTHROPIC_API_KEY=sk-ant-…
dr test ./my-skill --max-cost 0.10
```

Generates an eval set, prompts you to review/edit it (single-page HTML preview), runs 60 trigger predictions, prints precision/recall.

### Bulk-audit a library

```bash
git clone https://github.com/some/awesome-claude-skills
dr batch ./awesome-claude-skills --html-report leaderboard.html
open leaderboard.html
```

A sortable HTML dashboard. Click any skill for the full per-check breakdown.

### CI gate (the highest-leverage feature)

Add this to your skill marketplace's `.github/workflows/qa.yml`:

```yaml
name: Skill QA
on: [pull_request]
jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: skill-doctor-pro/action@v1
        with:
          path: skills/
          min-score: 70
          comment-pr: true
```

Every PR gets a public-facing comment, every PR below 70 gets blocked. That's it. Ship it once, never review another skill PR by hand.

---

## Why this matters

The skill ecosystem is the most leveraged part of Claude Code and Codex right now. A single good skill can save millions of users an hour each. A single broken skill — broken because of a 1,200-character description that gets silently truncated — wastes that hour for every one of those users.

The cost of fixing that broken skill at the source is **5 seconds of `dr lint`**.

The cost of *not* fixing it, multiplied across the ecosystem, is the reason 73% of skills are broken right now.

This tool exists to flip that ratio.

---

## Comparison with adjacent tools

| | **`skill-doctor-pro`** | `skill-creator` | `pulser` | Anthropic CLI |
|---|---|---|---|---|
| Authors a new skill from scratch | ❌ (use `skill-creator`) | ✅ | ❌ | ❌ |
| Lints existing skills | ✅ (34 checks) | ⚠️ (partial) | ✅ (~12 checks) | ❌ |
| **Auto-fixes** structural issues | ✅ Tier 1 | ❌ | ❌ (read-only) | ❌ |
| **LLM-rewrites** descriptions with diff preview | ✅ Tier 2 | ✅ (`run_loop.py`) | ❌ | ❌ |
| Activation eval | ✅ | ✅ | ❌ | ❌ |
| **CI / GitHub Action** | ✅ | ❌ | ❌ | ❌ |
| **Bulk library audit** | ✅ | ❌ | ❌ | ❌ |
| Codex plugin support | ✅ (v0.2) | ❌ | ❌ | n/a |

`skill-doctor-pro` and `skill-creator` are complementary. Use `skill-creator` to author. Use `skill-doctor-pro` to audit, fix at scale, and gate.

---

## Roadmap

- **v0.1** *(this release)*: 34 checks, Tier 1+2 auto-fix, activation test, CI Action, batch mode, Claude target.
- **v0.2**: Codex plugin manifest support. Pre-commit hook. Local-LLM fallback (Ollama).
- **v0.3**: VS Code extension with inline squiggles. Cursor/Windsurf/Gemini CLI targets.
- **v0.4**: Auto-PR mode — file fixes upstream against any skill repo with one command.
- **v1.0**: Marketplace verification badges. Skill dependency graph. Cost-leaderboard mode.

See the v0.2+ backlog in [`PRD.md`](PRD.md) §10.

---

## Contributing

We need help with:

1. **Real-world fixtures.** Anonymize a skill that's been giving you triggering trouble and PR it into `tests/fixtures/`. We use these to make sure the linter catches new failure modes.
2. **Codex plugin schema** (v0.2). Help us pin the `codex-plugin-cc` manifest schema — open an issue if you spot a divergence.
3. **Description quality checks for non-English skills.** Currently B-group regexes assume English; we want Spanish, Mandarin, Hindi, French, Japanese.
4. **Marketplace integrations.** If you maintain an awesome-list or marketplace, open an issue and we'll help you wire up the CI Action.

See [`CONTRIBUTING.md`](CONTRIBUTING.md).

---

## Acknowledgements

- The dev.to audit by **thestack_ai** that put a number on the problem.
- **claudefa.st** for documenting the `skillListingBudgetFraction` mechanic that almost nobody knew about.
- Anthropic's `skill-creator` skill, which we read deeply before writing a single check. We are not trying to compete with it; we are trying to live next to it.
- Every skill author who's ever asked *"why didn't Claude use my skill?"* — that frustration is the whole reason this exists.

## License

MIT. Use it freely. Ship it inside your enterprise registry. Fork it for Codex. Just don't ship a broken skill.

---

> *"A skill is just a markdown file. The whole ecosystem rises or falls on whether that markdown file is correct. We owe ourselves a tool that checks."*
