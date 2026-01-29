# pr-context

**PR Context Snapshot** - Remember what you were thinking when you created that PR.

## The Problem

Code reviews take days. By the time you get feedback, you've completely forgotten:
- Why you made that change
- What issue it solves
- What you were trying to accomplish
- The mental model you had

You end up re-learning your own code just to respond to review comments.

## The Solution

`pr-context` captures rich context when you create a PR and resurfaces it days later when reviews come back. Think of it as "git stash for your brain."

## Installation

```bash
pip install pr-context
```

Or run directly:

```bash
chmod +x pr_context.py
./pr_context.py --help
```

## Usage

### Capture context when creating a PR

```bash
# Basic capture
pr-context capture

# With a note about what you're doing
pr-context capture --note "Refactoring auth flow to fix session timeout bug"

# Capture and immediately show
pr-context capture --show
```

### Restore context later

```bash
# Show context for current branch
pr-context show

# Show context for a specific branch
pr-context show feature/fix-auth
```

### Post as PR comment (requires gh CLI)

```bash
# Post context to the current PR
pr-context comment

# Post to a specific branch's PR
pr-context comment feature/fix-auth
```

## Example Output

```markdown
# PR Context: feature/refactor-auth

**Captured:** 2025-01-28T10:30:00
**Base:** main

## Note

Refactoring auth flow to fix session timeout bug. Breaking change in how we handle refresh tokens.

## Summary

- 8 files changed
- 234 insertions (+)
- 156 deletions (-)
- 6 commits

## Related Issues

- #123
- #145

## Commits

- Add refresh token rotation
- Update session middleware
- Fix token expiry logic
- Add tests for auth flow
- Update docs
- Bump API version to v2

## Changed Files

- `src/auth/middleware.js`
- `src/auth/token.js`
- `src/api/routes/auth.js`
- `tests/auth.test.js`
- `docs/authentication.md`
- `package.json`
- `CHANGELOG.md`
- `migrations/003_refresh_tokens.sql`
```

## What It Captures

- 📅 When the context was captured
- 🌿 Current branch and base branch
- 📊 Diff statistics (files, insertions, deletions)
- 📝 All commit messages
- 🔗 Related issue numbers (#123, fixes #45, etc.)
- 💭 Optional note about what you're doing
- 📁 List of changed files

## Workflow

### When creating a PR

```bash
git checkout -b feature/my-feature
# ... make changes ...
git commit -m "Add feature X"
pr-context capture --note "Adding X because Y"
gh pr create --title "Add feature X" --body "$(pr-context show)"
```

### When returning to a PR

```bash
git checkout feature/my-feature
pr-context show  # Refresh your memory
# Respond to review comments with full context
```

### Automatic PR comments

```bash
# After creating PR
pr-context comment  # Posts context as a PR comment
```

## Integration with gh CLI

Works seamlessly with GitHub CLI:

```bash
# Create PR with context in description
gh pr create --title "Fix auth bug" --body "$(pr-context show)"

# Or post as a comment after creation
pr-context comment
```

## Storage

Context is saved in `.pr-context/<branch-name>.json`. Add to `.gitignore`:

```gitignore
.pr-context/
```

## Requirements

- Git repository
- Python 3.7+
- `gh` CLI (optional, for `comment` command)

## Why This Instead of Just Reading the PR?

The PR shows *what* changed. This tool captures *why* and *how you were thinking about it*:

- The note you wrote when your mental model was fresh
- All the connected pieces (issues, commits, files) in one view
- A snapshot of your thought process, not just the code diff

## Future Ideas

- Integration with Jira/Linear for issue details
- AI-powered summary generation
- Diff snapshots with inline comments
- Team collaboration features
- Browser extension for inline context view

## License

MIT
