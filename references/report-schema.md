# Report JSON Schema

```json
{
  "skill_path": "string (absolute path)",
  "skill_name": "string",
  "target": "claude | codex",
  "score": "integer 0–100",
  "grade": "A | B | C | D | F",
  "duration_ms": "integer",
  "schema_version": "string",
  "results": [
    {
      "check_id": "string (e.g. B01)",
      "severity": "critical | warning | info",
      "title": "string",
      "passed": "boolean",
      "message": "string",
      "detail": "string | null",
      "auto_fixable": "boolean",
      "fix_tier": "1 | 2 | null",
      "location": "string (file:line) | null"
    }
  ]
}
```
