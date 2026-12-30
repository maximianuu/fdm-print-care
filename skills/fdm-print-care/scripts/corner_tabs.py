#!/usr/bin/env python3
"""Add thin discs under the outer corners of a flat part so the corners stay on the bed. Cut them off after printing.
usage: corner_tabs.py in.stl out.stl [--radius 12] [--height 0.2] [--bed 256]     (height = first layer height)"""
import argparse, json, os, sys
import numpy as np, trimesh
from shapely.geometry import Point
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from measure import footprint, load


def add_tabs(m, radius=12.0, height=0.2, bed=256.0):
    k = footprint(m, height / 2)
    if k is None or k.is_empty: raise SystemExit("the part does not touch the bed")
    if not m.is_watertight: raise SystemExit("mesh is not watertight; repair it first")
    radius = min(radius, (bed - 5 - max(m.extents[:2])) / 2)      # tabs must stay on the bed
    if radius < 4: raise SystemExit("no room on the bed for tabs")
    hull = k.convex_hull; q = np.array(hull.exterior.coords)[:-1]; b = hull.bounds; mid = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]); pts = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        p = q[np.argmax((q - mid) @ np.array([sx / max(b[2] - b[0], 1e-6), sy / max(b[3] - b[1], 1e-6)]))]
        if all(np.hypot(*(p - o)) > radius for o in pts): pts.append(p)
    parts = [m]
    for p in pts:
        g = Point(*p).buffer(radius, 24).difference(hull.buffer(-0.15))      # outside the part only, so joints stay clean
        parts += [trimesh.creation.extrude_polygon(x, height) for x in getattr(g, "geoms", [g]) if x.area > 5]
    u = trimesh.boolean.union(parts, engine="manifold")
    if not u.is_watertight: raise SystemExit("could not merge the tabs")
    return u, len(parts) - 1


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("src"); p.add_argument("dst"); p.add_argument("--radius", type=float, default=12); p.add_argument("--height", type=float, default=0.2); p.add_argument("--bed", type=float, default=256)
    a = p.parse_args(); u, n = add_tabs(load(a.src), a.radius, a.height, a.bed); u.export(a.dst); print(json.dumps({"tabs": n, "file": a.dst}))
