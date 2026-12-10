# Spinal transport extraction example

The 3D solver writes one XDMF grid per snapshot. Each XDMF provides the field-to-dataset mapping and timestamp. The nodal fields are `Concentration`, `Displacement`, `b_cord`, `b_root`, `i_cord`, and `i_root`. The cellwise `Sub-domain` array identifies fluid cells. The reference fluid-only HDF5 stores tags in `boundaries/values`, triangular facets in `boundaries/topology`, and tetrahedra in `mesh/topology`. Use the companion `parent_vertex.npy` from the same preprocessing run when available.

On a compute node with Python, NumPy, SciPy, and h5py, set the variables below from the selected run and use its actual case directory names.

```bash
python scripts/extract.py \
  --input-root "$input_root" --reference "$reference_h5" \
  --parent-vertex "$parent_vertex_npy" --output "$output_dir" \
  --cases "$case_name" --fm-z-mm "$fm_z_mm" \
  --max-distance-mm "$max_distance_mm" --fluid-tag "$fluid_tag" \
  --step-s "$step_s" --end-s "$end_s" --interval-s "$interval_s" \
  --c0 "$c0_vg_per_ml" --bmax "$bmax_vg_per_m2"
```

The result index is the integration step. Use the actual saved-frame cadence and compare at a common cardiac phase when sampling periodic flow. The extractor always includes the earliest available frame and checks XML timestamps against the step index. Verify the last frame per case and compare at a common observed time when an endpoint is missing.

Each case NPZ contains `time_s`, `xdmf_time_s`, `distance_mm`, `surface_bin_edges_mm`, the six fields, and `sas_area_mm2`, `cord_area_mm2`, `root_area_mm2`. Field arrays have time rows and axial columns. It also holds `free_vg` from a full warped fluid integral and four reference-area pools in vg. Metadata records tag counts, coordinate discrepancy, and the displacement tolerance. Rebuild geometry operators if displacement changes. Cached geometry is reused only when the full fluid displacement agrees within 1e-9 mm.
