#!/usr/bin/env python3
"""Measure models before slicing: size, watertight, fits the bed, overhang, bed contact. Prints JSON.
usage: measure.py part.stl [more.stl] [--bed X Y Z] [--margin MM]"""
import argparse, json, math, os
import trimesh
import shapely.affinity as A
from shapely.geometry import MultiPoint


def load(path):
    m = trimesh.load(path, force="mesh")
    if not len(m.faces): raise SystemExit("no mesh in " + path)
    m.merge_vertices(); m.apply_translation([0, 0, -m.bounds[0][2]]); return m


def footprint(m, z=0.1):
    """2D outline of the first layer, in model coordinates."""
    from shapely.ops import unary_union
    s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if s is None: return None
    p, T = s.to_2D(); return unary_union([A.affine_transform(g, [T[0, 0], T[0, 1], T[1, 0], T[1, 1], T[0, 3], T[1, 3]]) for g in p.polygons_full])


def fit_angle(hull, w, d):
    """Rotation in degrees at which the outline fits the bed, or None."""
    for a in [0, 90] + list(range(3, 180, 3)):
        b = A.rotate(hull, a, origin=(0, 0)).bounds
        if b[2] - b[0] <= w and b[3] - b[1] <= d: return a


def measure(path, bed=(256, 256, 256), margin=4):
    m = load(path); e = m.extents; n, c, area = m.face_normals, m.triangles_center, m.area_faces; k = footprint(m)
    a = fit_angle(MultiPoint(m.vertices[:, :2]).convex_hull, bed[0] - 2 * margin, bed[1] - 2 * margin) if e[2] <= bed[2] else None
    return {"file": os.path.basename(path), "size_mm": [round(float(v), 1) for v in e], "volume_cm3": round(abs(float(m.volume)) / 1000, 1), "watertight": bool(m.is_watertight), "fits_bed": a is not None, "rotate_deg": a,
            "bed_contact_mm2": round(k.area) if k is not None else 0, "overhang_mm2": round(float(area[(n[:, 2] < -math.cos(math.radians(60))) & (c[:, 2] > 0.3)].sum())), "tall_and_thin": bool(e[2] > 60 and e[2] > 4 * min(e[:2]))}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("files", nargs="+"); p.add_argument("--bed", nargs=3, type=float, default=(256, 256, 256)); p.add_argument("--margin", type=float, default=4)
    a = p.parse_args(); print(json.dumps([measure(f, a.bed, a.margin) for f in a.files], indent=1))
