---
name: spinal-transport-postprocess
description: Reduce spinal CSF FEniCS result snapshots to axial c_net, c_avg, bound cord and root occupancy, and cumulative normalized internalization. Use when the result HDF5 has nodal states and the reference mesh has the cord and root facet tags, including for high-fidelity versus axial-surrogate comparisons.
---

# Spinal transport post-processing

Use [extract.py](scripts/extract.py) for single-grid FEniCS XDMF files with one HDF5 file per snapshot. It extends the fixed axial planes and deformed fluid geometry convention of [drug-transport-postprocess](../drug-transport-postprocess/SKILL.md) to four surface fields.

1. Identify the actual output paths, saved frames, fluid label, normalization, FM coordinate, reference mesh and optional parent-vertex map. Match undeformed coordinates before applying displacement. Check the full mapped fluid tetrahedron connectivity once and the coordinate order of subsequent files. Use reference facet tags 100 and 101 with their triangle connectivity.
2. Integrate the P1 concentration over fixed deformed-CSF planes. With saved `c/C0` and coordinates in mm, multiply its plane integral by `C0/1000` for `cnet` in vg/mm. Divide the plane integral by its area and multiply by `C0` for `cavg` in vg/mL.
3. Cut the physical cord and root triangles into axial slabs centered on the same distances. Compute area-weighted `b=B/Bmax` and `i=I/Bmax` on the corresponding tag. Store areas and NaNs where a surface or fluid section is absent. Compute full surface mass counters with the reference triangle areas used by the solver.
4. Compare on saved timestamps and common spatial support. Use one scale per field across models. Report field errors, integrated pool differences and rankings at shared endpoints. Check initial inventory and axial alignment before attributing differences to the surrogate.

Keep simulation and reference inputs read-only. Place the NPZ archives in an independent output directory. Use a single short end-to-end run before bulk extraction. On Gautschi, when requested, use `sinteractive -A ACCOUNT -p cpu -q standby` with explicit resources and walltime. Retain the same shell for the smoke test and extraction, then exit it.

See [the extraction example and output schema](references/gautschi.md).
