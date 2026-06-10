LocAgent provides localization hints for the current issue (suggested files / entities).

Commands:
- `locagent locate --format markdown` — readable hint (default)
- `locagent locate --format json` — structured hint

When to use:
- Early in the task, before editing, to see which files/functions are plausibly relevant.
- When `grep` returns too many hits and you need a narrower starting point.

Example:
```bash
locagent locate --format markdown
```

Hints are precomputed for this instance. Treat them as suggestions only; verify in the repo before changing code.
