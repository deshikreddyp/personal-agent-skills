---
name: latex-scientific-plot-style
description: Create static scientific parameter-sweep and spatial-profile figures in a clean LaTeX/PGFPlots style with mathematical labels, honest scaling, and PDF, SVG, and PNG outputs. Use when the user asks to plot model or experimental data in this saved style; do not use for interactive dashboards or illustrative images.
---

# LaTeX Scientific Plot Style

Produce a readable scientific figure whose plotted definition, location, units, and amplitude convention are explicit.

## Workflow

1. Define each plotted quantity before calculating it: location, peak versus RMS versus harmonic amplitude, normalization, units, parameter range, and model assumptions.
2. Calculate values outside LaTeX and save the plotted data as CSV. Do not make PGFPlots evaluate complex model equations.
3. Adapt [assets/pgfplots_template.tex](assets/pgfplots_template.tex). Use `groupplots` with the same visual settings when multiple panels materially help comparison.
4. Render with [scripts/render_plot.ps1](scripts/render_plot.ps1). Produce PDF, SVG, and 180-dpi PNG unless the user requests another format.
5. Inspect the PNG for clipped labels, misleading limits, crowded legends, and visually hidden curves. Parse or otherwise verify the SVG and confirm that the output files exist.

## Saved visual style

- Use `standalone`, TikZ, PGFPlots, `lmodern`, and `amsmath` so variables and units render in LaTeX.
- Keep a white background, black axes and ticks, and a light gray major grid (`gray!20`).
- Use `#3366AA`, `very thick`, for the primary or physically regularized result.
- Use `#777777`, thin dashed, for an idealized comparator such as a lossless solution.
- Use `black!45`, dotted, for a reference modulus, threshold, or resonance marker.
- Use large bold panel titles, normal-size axis labels, and small tick and legend text.
- Place a compact legend inside an uncluttered corner for one panel. For grouped panels, prefer one shared legend below the panels.
- Use explicit logarithmic ticks when the parameter range spans several decades. Use a logarithmic response axis only for strictly positive data and when it reveals rather than hides the relationship.
- Write labels as a quantity followed by its symbol and units, for example `Stroke volume, $V_{\mathrm{stroke}}(L/2)$ ($\mathrm{mL}$)`.
- Keep annotations sparse. A short assumption line below the plot is appropriate when it prevents misinterpretation.

## Scientific safeguards

- Do not add smoothing, normalization, inferred values, or comparison curves unless they are requested or necessary to represent the stated model.
- Distinguish raw data, analytical limits, and regularized or damped predictions through labels and line styles.
- When an ideal equation has poles, do not present divergent spikes as physical predictions. Show the ideal result as a secondary curve and a finite loss model as the primary curve when available.
- For harmonic results, identify the harmonic. Do not call a single-frequency spatial pattern multimodal.
- For boundary-constrained variables, choose an informative evaluation location. For example, velocity at a closed end is identically zero, so use a stated interior location if the user wants a modulus response.
- State when a result is a toy-model scaling rather than a quantitative simulation prediction.

## Delivery

Display the PNG in the response and link the PDF and SVG. Link the CSV when numerical reuse is useful. Lead with the figure, then give only the assumptions and features needed to interpret it.
