---
description: Release the current site with a full check, the next tag, the push, and a watch on the release workflow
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
3. The last tag: the highest version, `git tag --list 'v*' --sort=-v:refname | head -1` (not
   `git describe`, which after a rollback returns the nearest tag, not the highest). Compute the
   next `vX.Y.Z` for the bump (no tag yet: `v0.1.0`).
4. Show Antoine the next tag and `git log --oneline <last tag>..HEAD`. When the Security headers
   file changed since the last tag (`git diff <last tag>..HEAD -- <file>`), say how: a policy that
   only adds hashes or origins is installed on the server before the tag is pushed, one that
   removes some right after the deploy (`static-hosting` skill), so pages and policy never
   disagree. Ask with the question tool whether to release. Stop if he says no.
5. `git tag -a vX.Y.Z -m "🔖 vX.Y.Z"`, then `git push origin vX.Y.Z`.
6. Watch the release workflow run for that tag: `gh run list --workflow <workflow of the Release
   slot> --branch vX.Y.Z --event push --json databaseId --jq '.[0].databaseId'` (a tag's runs carry
   the tag as their branch), retried every few seconds until it returns an id, since the run takes
   a moment to register; then `gh run watch <id> --exit-status`. On failure, show the failing
   step's log and stop.
7. Report: the release URL (`gh release view vX.Y.Z --json url`), when the server will have
   deployed it, and the command of the Release slot that shows it is live.
