<!-- agentic-id: MT_PRE_COMMIT_HOOKS_GUIDE -->
<!-- doc-class: informational -->
<!-- lifecycle: all -->
<!-- authority: canonical -->
# Pre-commit Hooks Guide

The hook configuration is [`.pre-commit-config.yaml`](../.pre-commit-config.yaml). It is the source of truth for the hook list, their priorities and their stages; this page only covers how to install and run it.

## Setup (one-time)

```bash
uv run pre-commit install --install-hooks
```

`default_install_hook_types` installs the `pre-commit` hook only. There is no pre-push hook, so run `just test-unit` before pushing.

## Manual Control

```bash
# Run all hooks on all files
uv run pre-commit run --all-files

# Run only the commit-stage hooks
uv run pre-commit run --hook-stage pre-commit

# Run one hook
uv run pre-commit run ruff --all-files
```

## When a Hook Fails

Hooks that can fix files do so and exit non-zero. Stage the fix and commit again:

```bash
git add <fixed files>
git commit -m "Add feature"
```

`git commit --no-verify` skips the hooks for emergencies only. If a hook is wrong, raise it with the maintainers rather than bypassing it.

## Priority Naming

Hook names carry a priority prefix:
- `[P0]` Critical: safety and architecture
- `[P1]` High: code quality and governance
- `[P2]` Medium: style and formatting
- `[P3]` Low: whitespace and hygiene

## Fleet-wide Consistency

All fleet repos follow the same standard. Validate consistency:

```bash
just validate-precommit
bash scripts/validate-precommit-consistency.sh
```
