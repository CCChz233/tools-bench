RepoGraph searches Python definitions and references in `/testbed` (the repository).

Commands:
- `repograph search <term>` — human-readable matches
- `repograph search <term> --format json` — structured output
- `search_repo <term>` — shorthand for `repograph search <term>`

When to use:
- Starting exploration: pick a function, class, or module name from the PR and search it before broad `grep`.
- Tracing callers/callees: search a symbol, then open the listed files/lines.

Example:
```bash
repograph search separability_matrix
repograph search MyClass --format json
```

Treat output as a navigation hint; confirm with `cat` / `grep` before editing.
