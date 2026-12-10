---
name: publish-skill-github
description: Publish a completed Codex skill to a GitHub skills repository using terminal Git. Use when the user asks to add or update a skill in GitHub and verify the pushed result. Do not use to design the skill itself or publish without explicit authorization.
---

# Publish a Skill to GitHub

Prefer terminal Git and GitHub CLI. Use the browser uploader only when the local Git or authentication path is unavailable.

## Workflow

1. Locate the completed skill and the intended repository. Read the repository guidance and discover its skill-directory convention; do not assume a path when the repository states one.
2. Check `git status`, the current branch, its upstream, and the remote URL. Preserve unrelated changes and never stage the whole repository by default.
3. Update the requested skill directory only. Keep `SKILL.md` and its referenced `agents/`, `scripts/`, `references/`, or `assets/` files together.
4. Run the repository's skill validator and any tests relevant to the changed skill. Stop on validation failure.
5. Review the intended diff with `git diff --check`, `git diff --stat`, and a path-scoped `git diff`. Check for credentials, private data, absolute personal paths, temporary files, and generated build products.
6. Stage only the intended skill paths and any explicitly requested catalog entry. Show or summarize the staged diff before committing.
7. Commit with a concise message, push the tracked branch, and verify the remote commit and CI status. Report the repository path, commit, and validation result.

## Safety and stopping conditions

- Creating or installing a skill does not authorize publishing it. Obtain explicit authorization before the push or other remote mutation.
- Do not force-push, rewrite history, delete branches, bypass protection, or include unrelated changes unless the user explicitly requests it.
- If the remote advanced, authentication failed, the target path is ambiguous, secrets are detected, or validation fails, stop and resolve that condition before publishing.
- Use `gh auth status` to check authentication. Ask before installing Git, GitHub CLI, or other system software.
