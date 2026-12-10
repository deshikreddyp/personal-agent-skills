---
name: claude
description: Assign hands-on project work to Claude Code from the active project workspace when requested explicitly or routed by the user’s AGENTS.md instructions.
---

# Delegate to Claude Code

## Assign the work

- Treat `$claude`, `@claude`, `@ claude`, and a direct request to use Claude for the task as explicit delegation. A marker by itself applies to the active task. Ask what to delegate if there is no active task. Treat “if needed” as discretionary and launch when a delegated deliverable would materially help.
- Default to one Claude Code worker owning one bounded deliverable. Honor a user-specified scope or worker count. Give parallel workers distinct deliverables and write paths. Codex coordinates, integrates, and verifies the work.
- For an open assignment, give Claude the first feasible unfinished part of the requested deliverable. Prefer work that creates or changes a project artifact, such as writing a script, running post-processing to produce a results table, or generating a plot. If the task is already in progress, hand off an unfinished production step before doing it in Codex. If the work is tightly coupled, have Claude produce a bounded draft or complete a small deliverable and verify it in Codex.
- If implementation needs missing inputs, assign Claude a concrete prerequisite with a usable output, such as locating the relevant runs and writing an input manifest. Delegate review as the main assignment when the user asks for it or when the requested deliverable is already complete and verification is the remaining work.
- Tell the worker what to make, which inputs and outputs it owns, and which check to run. Ask it to report the artifacts and results. Let Claude carry its assignment through while Codex handles the remaining work. Exclude agent-spawning tools from the worker’s tool allowlist.

Example: For a plot comparing archived simulation variants, assign Claude to extract the mass histories and save the comparison table, or generate the plot from those histories. Codex checks the reference run, units, and resulting figures.

## Launch from the project

- Use the active project root as the working directory, or the root of the active Git worktree. Use the official Windows `claude` CLI from PATH or `%LOCALAPPDATA%\Microsoft\WinGet\Links\claude.exe`.
- Run `claude auth status` first and require `loggedIn=true`, `authMethod=claude.ai`, and `subscriptionType=team`. Use the Team subscription as the only billing route. If Team sign-in, workspace access, or an applicable approval blocks the launch, report the blocker and continue what can be done in Codex.
- Launch each worker with `claude -p --model claude-opus-5-5 --effort medium --output-format json` and collect its result. Apply a different model or effort level when the user explicitly requests it for the task. Pass prompt text as a process argument or through stdin with proper shell quoting. Use workspace-wide `Read`, `Glob`, and `Grep` for review and discovery under the user’s standing authorization. For production work, enable the workspace-scoped editing or execution tools needed to produce the assigned deliverable within the user’s authorization. Follow project data-sharing restrictions and applicable approvals.
- Verify the worker’s reported evidence or output against the project sources. Integrate the verified result and report what Claude handled in the final answer.
