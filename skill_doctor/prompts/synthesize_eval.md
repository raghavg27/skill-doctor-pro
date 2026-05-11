Generate a synthetic evaluation set for a Claude Code skill activation test.

Given a skill name and description, produce exactly 20 test queries:
- 12 "should_trigger": queries where a user would expect this skill to activate
- 8 "should_not_trigger": plausible near-miss queries where this skill should NOT activate

Return valid JSON:
{
  "queries": [
    {"text": "...", "expected": "trigger"},
    {"text": "...", "expected": "no_trigger"}
  ]
}

Rules:
- should_trigger queries must be substantive (not format/style requests)
- should_not_trigger queries must be plausible (not obviously unrelated)
- No duplicate queries
- Each query 5–40 words
