"""Sparse P1 integration on axial fluid planes and tagged surface slabs."""

import numpy as np
from scipy.sparse import csr_matrix


def sparse_rows(rows, point_count):
    offsets = np.r_[0, np.cumsum([len(nodes) for nodes, _ in rows])]
    nodes = np.concatenate([nodes for nodes, _ in rows])
    weights = np.concatenate([weights for _, weights in rows])
    return csr_matrix((weights, nodes, offsets), shape=(len(rows), point_count))


def compress_row(connectivity, local_weights, point_count):
    weights = np.bincount(connectivity.ravel(), local_weights.ravel(), minlength=point_count)
    nodes = np.flatnonzero(weights)
    return nodes, weights[nodes]


def plane_operator(points, tetrahedra, planes):
    """Integrate a nodal linear field over each plane normal to z."""
    vertex_z = points[tetrahedra, 2]
    lower, upper = vertex_z.min(axis=1), vertex_z.max(axis=1)
    rows = []
    for plane in planes:
        active = (lower <= plane) & (upper > plane)
        cells = tetrahedra[active]
        xyz = points[cells]
        z = xyz[:, :, 2]
        masks = (z <= plane) @ (1 << np.arange(4))
        weights = np.zeros(cells.shape, dtype=float)
        for mask in range(1, 15):
            group = np.flatnonzero(masks == mask)
            if not group.size:
                continue
            low = [j for j in range(4) if mask & (1 << j)]
            high = [j for j in range(4) if not mask & (1 << j)]
            edges = [(i, j) for i in low for j in high]
            if len(edges) == 4:
                edges[2], edges[3] = edges[3], edges[2]
            left, right = np.array(edges).T
            u = (plane - z[group][:, left]) / (z[group][:, right] - z[group][:, left])
            a, b = xyz[group][:, left, :2], xyz[group][:, right, :2]
            xy = a + u[..., None] * (b - a)
            for triangle in ((0, 1, 2), (0, 2, 3))[:len(edges) - 2]:
                x, y = xy[:, triangle[1]] - xy[:, 0], xy[:, triangle[2]] - xy[:, 0]
                area_over_3 = np.abs(x[:, 0] * y[:, 1] - x[:, 1] * y[:, 0]) / 6
                for j in triangle:
                    weights[group, left[j]] += area_over_3 * (1 - u[:, j])
                    weights[group, right[j]] += area_over_3 * u[:, j]
        rows.append(compress_row(cells, weights, len(points)))
    return sparse_rows(rows, len(points))


def triangle_areas(xyz):
    return np.linalg.norm(np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0]), axis=1) / 2


def triangle_below(distance, plane):
    """Fractions of full triangle area times each P1 basis integral below plane."""
    low, mid, high = distance.T
    weights = np.zeros(distance.shape, dtype=float)
    weights[high <= plane] = 1 / 3
    first = (low < plane) & (plane < mid)
    u = (plane - low[first]) / (mid[first] - low[first])
    v = (plane - low[first]) / (high[first] - low[first])
    weights[first] = (u * v / 3)[:, None] * np.column_stack((3 - u - v, u, v))
    second = (low < plane) & (mid <= plane) & (plane < high)
    u = (high[second] - plane) / (high[second] - low[second])
    v = (high[second] - plane) / (high[second] - mid[second])
    weights[second] = 1 / 3 - (u * v / 3)[:, None] * np.column_stack((u, v, 3 - u - v))
    return weights


def surface_operator(points, triangles, fm_z, edges):
    """Integrate a nodal linear field on the tagged surface inside each slab."""
    distances = fm_z - points[triangles, 2]
    order = np.argsort(distances, axis=1)
    distances = np.take_along_axis(distances, order, axis=1)
    triangles = np.take_along_axis(triangles, order, axis=1)
    area = triangle_areas(points[triangles])
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        active = (distances[:, 0] <= hi) & (distances[:, -1] > lo)
        z = distances[active]
        fractions = triangle_below(z, hi) - triangle_below(z, lo)
        rows.append(compress_row(triangles[active], area[active, None] * fractions, len(points)))
    total = np.bincount(triangles.ravel(), np.repeat(area / 3, 3), minlength=len(points))
    return sparse_rows(rows, len(points)), total


def volume_weights(points, tetrahedra):
    """Whole-fluid P1 weights in mm³."""
    weights = np.zeros(len(points))
    for start in range(0, len(tetrahedra), 200_000):
        cells = tetrahedra[start:start + 200_000]
        a, b, c, d = np.moveaxis(points[cells], 1, 0)
        volume = np.abs(np.einsum("ij,ij->i", b - a, np.cross(c - a, d - a))) / 6
        weights += np.bincount(cells.ravel(), np.repeat(volume / 4, 4), minlength=len(points))
    return weights
