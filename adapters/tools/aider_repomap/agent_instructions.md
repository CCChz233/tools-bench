Aider RepoMap provides a static repository map generated before the task starts.
It lists important files, classes, functions, and signatures selected by Aider's
RepoMap ranking.

Commands:
- `repomap show` - show the start of the generated repo map
- `repomap show --full` - show the full generated repo map
- `repomap search <term>` - search within the generated repo map
- `repomap search <term> --format json` - structured search results

When to use:
- At the start of exploration, inspect the map before broad grep/find commands.
- Search for a function, class, module, or filename mentioned in the PR.
- Use the map to choose which files to open and verify with normal shell tools.

Example:
```bash
repomap show
repomap search separability_matrix
```

Treat output as a navigation hint; confirm with `cat`, `sed`, or `grep` before
editing.
