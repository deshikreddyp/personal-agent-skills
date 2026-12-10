# Codex Science Skills

Reusable workflows for scientific-computing post-processing, Slurm job preparation, and technical documentation. The repository packages domain-specific instructions with validation scripts so common analysis tasks can be performed consistently.

## Skills

- `csf-flow-postprocess`: CSF flow rate, pressure, area deformation, and tissue displacement.
- `drug-transport-postprocess`: cross-sectional `c_net` and `c_avg` transport metrics.
- `steady-streaming-postprocess`: Eulerian, ALE, and Lagrangian steady-streaming analysis.
- `paper-style-rewrite`: scientific-paper rewriting under Gomez Lab style gates.
- `slurm-job-submission`: reliable RCAC Slurm scripts, validation, submission, and troubleshooting.
- `initialize-workspace`: bootstrap or retrofit a lean, Git-first Codex workspace.
- `personal-study-notes`: concise notes with reasoning chains, key choices, and optional handwritten pages.
- `tex-notes`: compact `short-note-tex` briefs and explanatory `long-note-tex` scientific documentation.
- `update-skill`: modify a skill in this repo (or add a new one) and publish the change to GitHub.
- `claude`: delegate scoped project work to Claude Code.
- `latex-scientific-plot-style`: render scientific plots with LaTeX and PGFPlots.
- `paper-writing`: draft and revise manuscripts and research proposals.
- `publish-skill-github`: validate and publish completed skills to GitHub.
- `spinal-transport-postprocess`: extract axial concentration and cord and root uptake from FEniCS snapshots.

### Separately installed skills

- `will-francis-humanizer`: install from [Will Francis’s Humanizer pack](https://willfrancis.com/how-to-stop-claude-writing-like-an-ai/). This checkout does not contain the bundle.

## Local use

Codex discovers personal skills under `$HOME/.agents/skills`. To use a local checkout, symlink the skill directories into that location:

```bash
mkdir -p "$HOME/.agents/skills"
repo="$HOME/.local/share/codex-science-skills"
for skill in "$repo"/.agents/skills/*; do
  ln -s "$skill" "$HOME/.agents/skills/$(basename "$skill")"
done
```

Update the checkout explicitly:

```bash
git -C "$HOME/.local/share/codex-science-skills" pull --ff-only
```

Restart Codex if an updated skill does not appear.

## Validation

```bash
python scripts/validate_skills.py
python .agents/skills/csf-flow-postprocess/scripts/test_synthetic.py
python .agents/skills/drug-transport-postprocess/scripts/test_synthetic.py
python .agents/skills/csf-flow-postprocess/scripts/test_xdmf_end_to_end.py
python .agents/skills/drug-transport-postprocess/scripts/test_xdmf_end_to_end.py
python .agents/skills/slurm-job-submission/scripts/test_validate_slurm_script.py

# Optional on hosts with DOLFIN/FEniCS:
python .agents/skills/csf-flow-postprocess/scripts/test_fenics_h5_end_to_end.py
python .agents/skills/drug-transport-postprocess/scripts/test_fenics_h5_end_to_end.py
```

## Repository scope

Simulation results, proprietary data, generated figures, credentials, plugin caches, and OpenAI-provided system skills do not belong in this repository. Each workflow should state its inputs, outputs, assumptions, and validation procedure.
