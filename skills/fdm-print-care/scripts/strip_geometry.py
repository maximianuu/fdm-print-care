#!/usr/bin/env python3
"""Remove the model geometry from a sliced .gcode.3mf so Bambu Studio opens it as a finished print and keeps its settings. The G-code is not touched.
usage: strip_geometry.py in.gcode.3mf out.gcode.3mf [--printer-id C11]     (C11 = P1P; fills the field only when it is empty)"""
import argparse, os, re, zipfile


def strip(src, dst, printer_id=None):
    if os.path.abspath(src) == os.path.abspath(dst): raise SystemExit("write to a new file")
    z = zipfile.ZipFile(src); v = {n: z.read(n) for n in z.namelist() if not n.startswith(("3D/Objects/", "3D/_rels/")) and n != "Metadata/cut_information.xml"}
    if not any(re.fullmatch(r"Metadata/plate_\d+\.gcode", n) for n in v): raise SystemExit("not sliced: no G-code inside")
    m = re.sub(r"<resources>.*?</resources>", "<resources>\n </resources>", v["3D/3dmodel.model"].decode(), flags=re.S); v["3D/3dmodel.model"] = re.sub(r"<build[^>]*>.*?</build>", "<build/>", m, flags=re.S).encode()
    c = "Metadata/model_settings.config"
    if c in v:
        s = v[c].decode()
        for d in (r"\s*<object id=.*?</object>", r"\s*<model_instance>.*?</model_instance>", r"\s*<assemble>.*?</assemble>"): s = re.sub(d, "", s, flags=re.S)
        v[c] = s.encode()
    i = "Metadata/slice_info.config"
    if printer_id and i in v: v[i] = v[i].replace(b'key="printer_model_id" value=""', b'key="printer_model_id" value="%s"' % printer_id.encode())
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as o:
        for n, d in v.items(): o.writestr(n, d)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("src"); p.add_argument("dst"); p.add_argument("--printer-id"); a = p.parse_args(); strip(a.src, a.dst, a.printer_id); print(a.dst)
