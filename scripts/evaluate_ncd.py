#!/usr/bin/env python3
"""Usage: python3 evaluate_ncd.py registered_poses.csv kiss.tum
Writes gt.tum and kiss_aligned.tum, prints KITTI-style relative errors."""
import sys
import numpy as np
from scipy.spatial.transform import Rotation as R

def to_T(rows):
    T = np.tile(np.eye(4), (len(rows), 1, 1))
    T[:, :3, :3] = R.from_quat(rows[:, 4:8]).as_matrix()
    T[:, :3, 3] = rows[:, 1:4]
    return T

def save(name, t, T):
    q = R.from_matrix(T[:, :3, :3]).as_quat()
    np.savetxt(name, np.column_stack([t, T[:, :3, 3], q]), fmt="%.9f")

g = np.loadtxt(sys.argv[1], delimiter=",", comments="#")
g = np.column_stack([g[:, 0] + g[:, 1] * 1e-9, g[:, 2:9]])
e = np.loadtxt(sys.argv[2])
g, e = g[np.argsort(g[:, 0])], e[np.argsort(e[:, 0])]

# match each estimate with the nearest ground-truth stamp
i = np.clip(np.searchsorted(g[:, 0], e[:, 0]), 1, len(g) - 1)
i -= (e[:, 0] - g[i - 1, 0]) < (g[i, 0] - e[:, 0])
ok = np.abs(g[i, 0] - e[:, 0]) < 0.05
e, g = e[ok], g[i[ok]]
print(f"matched poses: {len(e)}")
G, E = to_T(g), to_T(e)

# constant rotation between the lidar frame and the ground-truth body frame
def motions(T, k=10):
    rel = np.linalg.inv(T[:-k]) @ T[k:]
    return np.vstack([R.from_matrix(rel[:, :3, :3]).as_rotvec(), rel[:, :3, 3]])

U, _, Vt = np.linalg.svd(motions(G).T @ motions(E))
X = np.eye(4)
X[:3, :3] = U @ np.diag([1, 1, np.linalg.det(U @ Vt)]) @ Vt
E = X @ E @ np.linalg.inv(X)
print("frame rotation (rpy, deg):", R.from_matrix(X[:3, :3]).as_euler("xyz", degrees=True).round(2))
save("gt.tum", g[:, 0], G)
save("kiss_aligned.tum", e[:, 0], E)

dist = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G[:, :3, 3], axis=0), axis=1))]
print(f"path length: {dist[-1]:.1f} m")
t_err, r_err = [], []
for first in range(0, len(G), 10):
    for length in range(100, 900, 100):
        last = np.searchsorted(dist, dist[first] + length)
        if last >= len(G):
            continue
        d_gt = np.linalg.inv(G[first]) @ G[last]
        d_est = np.linalg.inv(E[first]) @ E[last]
        err = np.linalg.inv(d_est) @ d_gt
        t_err.append(np.linalg.norm(err[:3, 3]) / length)
        r_err.append(R.from_matrix(err[:3, :3]).magnitude() / length)
print(f"relative translational error: {100 * np.mean(t_err):.3f} %")
print(f"relative rotational error: {np.degrees(np.mean(r_err)) * 100:.3f} deg/100 m")
