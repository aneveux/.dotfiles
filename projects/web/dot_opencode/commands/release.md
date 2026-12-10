---
description: Release the current site - full check, next tag, push, watch the release workflow
agent: build
---

Release a new version of this project's site. Bump: $ARGUMENTS (patch, minor or major; patch when
empty).

Read the project's `AGENTS.md` first: the Site slot (repo, default branch), the Release slot (how a
tag reaches production and how to check it is live) and the Security headers slot.

1. Preconditions: on the default branch, clean tree (`git status`), up to date with `origin`
   (`git fetch`, then compare the branch with `origin/<branch>`). Stop and say what is off
   otherwise.
2. `mise run check`. Stop on any failure.
3. The last tag: `git describe --tags --abbrev=0`. Compute the next `vX.Y.Z` for the bump (no tag
   yet: `v0.1.0`).
4. Show Antoine the next tag and `git log --oneline <last tag>..HEAD`. When the Security headers
   file changed since the last tag (`git diff --stat <last tag>..HEAD -- <file>`), say so: the
   server include is installed by hand right after the deploy (`static-hosting` skill). Ask with the
   question tool whether to release. Stop if he says no.
5. `git tag -a vX.Y.Z -m "🔖 vX.Y.Z"`, then `git push origin vX.Y.Z`.
6. Watch the release workflow run for that tag (`gh run list --workflow <workflow of the Release
   slot> --limit 1`, then `gh run watch <id> --exit-status`). On failure, show the failing step's
   log and stop.
7. Report: the release URL (`gh release view vX.Y.Z --json url`), when the server will have
   deployed it, and the command of the Release slot that shows it is live.
