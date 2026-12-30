#!/usr/bin/env python3
"""Read a sliced file back and compare it with what was asked for. Exit code 1 on any mismatch.
usage: verify_gcode.py plate.gcode.3mf|plate.gcode --expect '{"nozzle_temperature": 235, "wall_loops": 3}' [--bed 256 256] [--printer P1P]
Keys are the slicer's own names from the settings block at the end of Bambu / Orca / Prusa style G-code ("; key = value")."""
import argparse, hashlib, json, re, sys, zipfile


def read(path):
    if not path.lower().endswith(".3mf"): return open(path, encoding="utf-8", errors="replace").read(), "", []
    z = zipfile.ZipFile(path); names = sorted(n for n in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", n)); bad = []
    if not names: raise SystemExit("not sliced: no G-code inside")
    raw = z.read(names[0])
    if len(names) > 1: bad.append("parts are spread over %d plates" % len(names))
    if names[0] + ".md5" in z.namelist() and hashlib.md5(raw).hexdigest().upper() != z.read(names[0] + ".md5").decode().strip().upper(): bad.append("md5 does not match")
    return raw.decode("utf-8", "replace"), z.read("Metadata/slice_info.config").decode() if "Metadata/slice_info.config" in z.namelist() else "", bad


def verify(path, expect, bed=(256, 256), printer=None):
    g, info, bad = read(path); s = dict(re.findall(r"^; (\w+) = (.*)$", g, re.M))
    for k, want in expect.items():
        got = (s.get(k) or "").split(",")[0].strip().rstrip("%"); w = str(int(want) if isinstance(want, bool) else want).rstrip("%")
        try: ok = abs(float(got) - float(w)) < 0.011
        except ValueError: ok = got.lower() == w.lower()
        if not ok: bad.append("%s: asked %s, file has %s" % (k, want, got or "nothing"))
    for k, code in (("nozzle_temperature_initial_layer", "M109"), ("textured_plate_temp_initial_layer", "M190")):      # the header may be right while the start code is not
        if k in expect and str(int(expect[k])) not in re.findall(r"^%s S(\d+)" % code, g, re.M): bad.append("start code never waits for %s %s" % (k, expect[k]))
    if printer and "machine: " + printer not in g and printer not in (s.get("printer_model") or ""): bad.append("start code is not for " + printer)
    kind, xs, ys = "", [], []
    for l in g.splitlines():
        if l.startswith("; FEATURE:"): kind = l[10:].strip()
        elif l.startswith("G1 ") and kind != "Custom" and re.search(r" E\d*\.?\d+", l):
            x, y = re.search(r" X(-?[\d.]+)", l), re.search(r" Y(-?[\d.]+)", l); x and xs.append(float(x[1])); y and ys.append(float(y[1]))
    if not xs or not ys: bad.append("no toolpath")
    elif min(xs) < 0 or min(ys) < 0 or max(xs) > bed[0] or max(ys) > bed[1]: bad.append("toolpath leaves the bed")
    v = lambda k: (re.search(r'key="%s" value="([^"]+)"' % k, info) or [None, None])[1]
    return {"ok": not bad, "problems": bad, "seconds": int(v("prediction")) if v("prediction") else None, "grams": float(v("weight")) if v("weight") else None}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("file"); p.add_argument("--expect", type=json.loads, required=True); p.add_argument("--bed", nargs=2, type=float, default=(256, 256)); p.add_argument("--printer")
    a = p.parse_args(); r = verify(a.file, a.expect, a.bed, a.printer); print(json.dumps(r, indent=1)); sys.exit(not r["ok"])
