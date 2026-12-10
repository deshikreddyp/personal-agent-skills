"""Reduce FEniCS XDMF/HDF5 snapshots to matched axial transport fields."""

import argparse
import json
import os
from pathlib import Path
import time
import xml.etree.ElementTree as ET

import h5py
import numpy as np
from scipy.spatial import cKDTree

from axial_operators import plane_operator, surface_operator, triangle_areas, volume_weights


FIELDS = ("Concentration", "b_cord", "b_root", "i_cord", "i_root")
NAMES = ("cnet", "cavg", "bcord", "broot", "icord", "iroot")


def describe(path):
    grid = ET.parse(path).find(".//Grid[Time]")
    if grid is None:
        raise ValueError(f"No time-stamped grid in {path}")
    refs = {"xyz": grid.find("Geometry/DataItem"), "tet": grid.find("Topology/DataItem")}
    refs.update({a.attrib["Name"]: a.find("DataItem") for a in grid.findall("Attribute")})
    links = {key: item.text.strip().split(":", 1) for key, item in refs.items()}
    files = {file for file, _ in links.values()}
    if len(files) != 1:
        raise ValueError(f"Expected one HDF5 file per result, found {files}")
    file = path.parent / files.pop()
    return float(grid.find("Time").attrib["Value"]), file, {key: ds for key, (_, ds) in links.items()}


def read_reference(path):
    with h5py.File(path, "r") as ref:
        points = ref["mesh/coordinates"][:]
        tetrahedra = ref["mesh/topology"][:].astype(np.intp)
        boundary = ref["boundaries"]
        np.testing.assert_array_equal(points, boundary["coordinates"][:])
        labels = boundary["values"][:].ravel()
        topology = boundary["topology"][:]
        facets = {tag: topology[labels == tag].astype(np.intp) for tag in (100, 101)}
    if any(len(triangles) == 0 for triangles in facets.values()):
        raise ValueError("Expected populated cord tag 100 and root tag 101")
    return points, tetrahedra, facets


def match_vertices(reference, full, parent, tolerance):
    if parent is not None:
        parent = np.load(parent)
        mode = "saved_parent_vertex"
    else:
        gap, nearest = cKDTree(full).query(reference, k=2)
        if np.any(gap[:, 1] <= tolerance):
            raise ValueError("Ambiguous nearest vertices within coordinate tolerance")
        parent, mode = nearest[:, 0], "coordinate_match"
    if (parent.shape != (len(reference),) or not np.issubdtype(parent.dtype, np.integer)
            or parent.min() < 0 or parent.max() >= len(full) or len(np.unique(parent)) != len(parent)):
        raise ValueError("Parent vertex map must be an in-range injection")
    gap = float(np.max(np.linalg.norm(full[parent] - reference, axis=1)))
    if gap > tolerance:
        raise ValueError(f"Undeformed coordinate gap {gap:g} mm exceeds tolerance {tolerance:g} mm")
    return parent, mode, gap


def canonical_tets(cells):
    ordered = np.sort(cells, axis=1)
    return ordered[np.lexsort(ordered.T[::-1])]


def verify_fluid_topology(h5, paths, parent, cells, full_count, fluid_tag):
    labels = h5[paths["Sub-domain"]][:].ravel()
    if np.count_nonzero(labels == fluid_tag) < len(cells):
        raise ValueError(f"Result marker {fluid_tag} has too few cells for the fluid reference")
    inverse = np.full(full_count, -1, dtype=np.int64)
    inverse[parent] = np.arange(len(parent))
    topology = h5[paths["tet"]]
    expected = []
    for start in range(0, len(topology), 200_000):
        stop = min(len(topology), start + 200_000)
        local = labels[start:stop] == fluid_tag
        if np.any(local):
            mapped = inverse[topology[start:stop][local]]
            expected.append(mapped[np.all(mapped >= 0, axis=1)])
    observed = np.concatenate(expected)
    np.testing.assert_array_equal(canonical_tets(observed), canonical_tets(cells))


class Operators:
    def __init__(self, reference, cells, facets, distances, fm_z, edges):
        self.reference, self.cells, self.facets = reference, cells, facets
        self.planes, self.fm_z, self.edges = fm_z - distances, fm_z, edges
        self.reference_surface = {
            tag: np.bincount(tris.ravel(), np.repeat(triangle_areas(reference[tris]) / 3, 3),
                             minlength=len(reference))
            for tag, tris in facets.items()
        }
        self.displacement = None
        self.builds = 0
        self.max_reused_gap = 0.0

    def update(self, displacement):
        if self.displacement is not None:
            gap = float(np.max(np.abs(displacement - self.displacement)))
            if gap <= 1e-9:
                self.max_reused_gap = max(self.max_reused_gap, gap)
                return
        self.displacement = displacement
        points = self.reference + displacement
        self.plane = plane_operator(points, self.cells, self.planes)
        self.volume = volume_weights(points, self.cells)
        self.surface = {
            tag: surface_operator(points, tris, self.fm_z, self.edges)
            for tag, tris in self.facets.items()
        }
        self.sas_area = np.asarray(self.plane.sum(axis=1)).ravel()
        self.surface_area = {tag: np.asarray(operator.sum(axis=1)).ravel()
                             for tag, (operator, _) in self.surface.items()}
        self.builds += 1
        print(f"Geometry operator {self.builds}: {self.sas_area.size} planes, "
              f"{np.count_nonzero(self.sas_area)} with fluid", flush=True)

    def reduce(self, field, c0, bmax):
        def mean(integral, area):
            return np.divide(integral, area, out=np.full_like(area, np.nan), where=area > 0)

        net = (self.plane @ field["Concentration"]) * c0 / 1000
        values = {"cnet": np.where(self.sas_area > 0, net, np.nan),
                  "cavg": mean(net, self.sas_area) * 1000, "sas_area_mm2": self.sas_area,
                  "free_vg": np.dot(self.volume, field["Concentration"]) * c0 / 1000}
        for tag, tissue in ((100, "cord"), (101, "root")):
            operator, physical_weights = self.surface[tag]
            area = self.surface_area[tag]
            values[tissue + "_area_mm2"] = area
            values[tissue + "_total_area_mm2"] = physical_weights.sum()
            for prefix, pool in (("b", "bound"), ("i", "internalized")):
                state = field[prefix + "_" + tissue]
                values[prefix + tissue] = mean(operator @ state, area)
                values[f"{tissue}_{pool}_vg"] = np.dot(self.reference_surface[tag], state) * bmax * 1e-6
        return values


def snapshots(folder, end_s, interval_s, step_s):
    paths = sorted(folder.glob("result*.xdmf"), key=lambda path: int(path.stem[6:]))
    selected = []
    for path in paths:
        step = int(path.stem[6:])
        nominal = step * step_s
        if nominal > end_s + 1e-7:
            break
        if selected and abs(nominal / interval_s - round(nominal / interval_s)) > 1e-7 and abs(nominal - end_s) > 1e-7:
            continue
        actual, data, attributes = describe(path)
        if abs(actual - nominal) > 1e-4:
            raise ValueError(f"XDMF timestamp {actual} differs from step-derived {nominal}")
        if data.is_file():
            selected.append((step, nominal, actual, data, attributes))
    if not selected:
        raise ValueError(f"No saved results in {folder}")
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-root", required=True, type=Path)
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--parent-vertex", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--cases", nargs="+", required=True)
    parser.add_argument("--fm-z-mm", type=float, required=True)
    parser.add_argument("--max-distance-mm", type=int, required=True)
    parser.add_argument("--fluid-tag", type=int, required=True)
    parser.add_argument("--end-s", type=float, required=True)
    parser.add_argument("--interval-s", type=float, default=60)
    parser.add_argument("--step-s", type=float, required=True)
    parser.add_argument("--c0", type=float, required=True, help="vg/mL per unit of saved normalized c")
    parser.add_argument("--bmax", type=float, required=True, help="vg/m² per unit of saved b or i")
    args = parser.parse_args()
    if min(args.interval_s, args.step_s, args.end_s, args.c0, args.bmax, args.max_distance_mm) <= 0:
        parser.error("Positive times, distance and normalization constants are required")
    if args.output.resolve().is_relative_to(args.input_root.resolve()):
        parser.error("Output must be outside the result tree")
    if any(Path(case).name != case or case in (".", "..") for case in args.cases):
        parser.error("Case names must be simple directory names")
    args.output.mkdir(parents=True, exist_ok=True)
    distances = np.arange(args.max_distance_mm + 1, dtype=float)
    edges = np.r_[distances[0], (distances[:-1] + distances[1:]) / 2, distances[-1]]
    ref, cells, facets = read_reference(args.reference)
    operators = Operators(ref, cells, facets, distances, args.fm_z_mm, edges)
    topology_checked = False
    for case in args.cases:
        started = time.monotonic()
        dest = args.output / f"{case}.npz"
        if dest.exists():
            raise FileExistsError(dest)
        selected = snapshots(args.input_root / case / "results", args.end_s, args.interval_s, args.step_s)
        observations = []
        for index, (step, nominal, actual, file, attrs) in enumerate(selected):
            with h5py.File(file, "r") as h5:
                xyz = h5[attrs["xyz"]]
                if index == 0:
                    full = xyz[:]
                    parent, mode, gap = match_vertices(ref, full, args.parent_vertex, 1e-6)
                    anchors = np.unique(np.linspace(0, len(full) - 1, 128, dtype=int))
                    check = full[anchors]
                    if not topology_checked:
                        verify_fluid_topology(h5, attrs, parent, cells, len(full), args.fluid_tag)
                        topology_checked = True
                else:
                    np.testing.assert_array_equal(xyz[anchors], check)
                displacement = h5[attrs["Displacement"]][:][parent]
                field = {key: h5[attrs[key]][:].ravel()[parent] for key in FIELDS}
            if not all(np.isfinite(array).all() for array in [displacement, *field.values()]):
                raise ValueError(f"Nonfinite displacement or state in {file}")
            operators.update(displacement)
            observations.append(operators.reduce(field, args.c0, args.bmax))
            if index == 0 or (index + 1) % 20 == 0 or index + 1 == len(selected):
                print(f"{case} {index + 1}/{len(selected)} at {nominal:g} s", flush=True)
        metadata = {
            "case": case, "result_directory": str(args.input_root / case / "results"),
            "reference": str(args.reference), "vertex_map": str(args.parent_vertex) if args.parent_vertex else None,
            "match_mode": mode, "maximum_coordinate_gap_mm": gap, "fm_z_mm": args.fm_z_mm,
            "fluid_cells": len(cells), "fluid_vertices": len(ref), "fluid_tag": args.fluid_tag,
            "tagged_facets": {tag: len(triangles) for tag, triangles in facets.items()},
            "reference_surface_area_mm2": {tag: float(weights.sum()) for tag, weights in operators.reference_surface.items()},
            "geometry_operator_builds_so_far": operators.builds,
            "geometry_max_reused_displacement_gap_mm": operators.max_reused_gap,
            "c0_vg_mL": args.c0, "Bmax_vg_m2": args.bmax,
        }
        temp = dest.with_suffix(".npz.partial")
        with temp.open("xb") as stream:
            np.savez_compressed(
                stream, distance_mm=distances, surface_bin_edges_mm=edges,
                step_index=[row[0] for row in selected], time_s=[row[1] for row in selected],
                xdmf_time_s=[row[2] for row in selected], metadata=json.dumps(metadata),
                **{key: np.stack([row[key] for row in observations]) for key in observations[0]},
            )
        os.replace(temp, dest)
        print(f"Saved {dest} in {time.monotonic() - started:.1f} s", flush=True)


if __name__ == "__main__":
    main()
