#!/usr/bin/env python3
"""Is it ready to print? One command, no camera, no printer connection. Plain answer, exit code 0 = nothing found, 1 = look at the list first.
usage: check.py part.stl [--material tpu]        before slicing
       check.py plate.gcode.3mf | plate.gcode    after slicing
       [--bed X Y Z] [--lang tr]"""
import argparse, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify_gcode import read, verify

HOT = {"pla": ((190, 235), (45, 66)), "petg": ((225, 262), (60, 85)), "tpu": ((210, 248), (45, 62))}      # nozzle, bed: outside this, ask why. TPU: our print at 40 lifted, the other half of the case at 55 with corner tabs did not. Silk PLA runs at the hot end of PLA.
FLAT = {"tpu": 60, "petg": 100, "pla": 160}                      # a flat part longer than this (mm) tends to lift at the corners
TR = {"Fits the bed.": "Tablaya sığıyor.", "Does not fit the bed. Split it; do not shrink it, shrinking ruins fits.": "Tablaya sığmıyor. Bölün; küçültmeyin, küçültünce ölçüsü tutmaz.", "Fits only when turned %d degrees.": "Yalnız %d derece çevrilince sığıyor.",
      "The model has holes or broken faces. Repair it before slicing.": "Modelde delik ya da bozuk yüzey var. Dilimlemeden önce onarın.", "Large overhangs (%d mm2). Turn the part or switch supports on.": "Geniş boşta kalan yüzey var (%d mm2). Parçayı çevirin ya da desteği açın.",
      "Very little touches the bed (%d mm2). Add a brim.": "Tablaya çok az yer değiyor (%d mm2). Kenar (brim) ekleyin.", "Tall and thin: it may tip over. Add a brim and print slower.": "Uzun ve ince: devrilebilir. Kenar (brim) ekleyin, yavaş basın.",
      "Long and flat (%d mm) in %s: the corners may lift. Add corner tabs (corner_tabs.py).": "Uzun ve yassı (%d mm), %s: köşeleri kalkabilir. Köşe kulakçığı ekleyin (corner_tabs.py).",
      "Time: %s, filament: %s.": "Süre: %s, filament: %s.", "unknown": "bilinmiyor", "%d h %02d min": "%d sa %02d dk", "Nozzle %d, bed %d degrees for %s.": "Nozul %d, tabla %d derece, malzeme %s.", "Nozzle %d degrees is unusual for %s (usual: %d to %d).": "Nozul %d derece, %s için alışılmadık (olağanı %d-%d).", "Bed %d degrees is unusual for %s (usual: %d to %d).": "Tabla %d derece, %s için alışılmadık (olağanı %d-%d).",
      "The file never heats the nozzle.": "Dosya nozulu hiç ısıtmıyor.", "The file never heats the bed.": "Dosya tablayı hiç ısıtmıyor.", "Problem in the file: %s.": "Dosyada sorun: %s.", "No problem found. Clean the bed and check the loaded filament before you start.": "Sorun bulunmadı. Başlatmadan önce tablayı temizleyin, takılı filamenti kontrol edin.", "Look at these before you print.": "Basmadan önce bunlara bakın.",
      "no toolpath": "takım yolu yok", "toolpath leaves the bed": "takım yolu tablanın dışına çıkıyor", "md5 does not match": "md5 tutmuyor, dosya bozulmuş olabilir"}


def check_model(path, material, bed):
    from measure import measure
    m = measure(path, bed); good, bad = [], []
    if not m["fits_bed"]: bad.append(("Does not fit the bed. Split it; do not shrink it, shrinking ruins fits.",))
    elif m["rotate_deg"]: good.append(("Fits only when turned %d degrees.", m["rotate_deg"]))
    else: good.append(("Fits the bed.",))
    x, y, z = m["size_mm"]
    if not m["watertight"]: bad.append(("The model has holes or broken faces. Repair it before slicing.",))
    if m["overhang_mm2"] > 200: bad.append(("Large overhangs (%d mm2). Turn the part or switch supports on.", m["overhang_mm2"]))
    if m["watertight"] and m["bed_contact_mm2"] < 80: bad.append(("Very little touches the bed (%d mm2). Add a brim.", m["bed_contact_mm2"]))
    if m["tall_and_thin"]: bad.append(("Tall and thin: it may tip over. Add a brim and print slower.",))
    if max(x, y) > FLAT[material] and z < max(x, y) / 5: bad.append(("Long and flat (%d mm) in %s: the corners may lift. Add corner tabs (corner_tabs.py).", max(x, y), material.upper()))
    return good, bad


def while_printing(g):
    """Nozzle and bed temperature during most of the print. The start code purges hotter, so the highest value would mislead."""
    now, seen = [0, 0], {}
    for l in g.splitlines():
        m = re.match(r"M(104|109|140|190)\b[^;]*?S(\d+(?:\.\d+)?)", l)
        if m: now[m[1] in ("140", "190")] = float(m[2])
        elif l.startswith("G1 ") and " E" in l: seen[tuple(now)] = seen.get(tuple(now), 0) + 1
    return max(seen, key=seen.get) if seen else tuple(now)


def check_sliced(path, material, bed):
    r = verify(path, {}, bed[:2]); g = read(path)[0]; s = dict(re.findall(r"^; (\w+) = (.*)$", g, re.M)); good, bad = [], [("Problem in the file: %s.", p) for p in r["problems"]]
    kind = material or next((k for k in ("petg", "tpu", "pla") if k in s.get("filament_type", "").lower()), None)
    nozzle, plate = while_printing(g); t = r["seconds"]; good.append(("Time: %s, filament: %s.", ("%d h %02d min", t // 3600, t % 3600 // 60) if t else "unknown", "%.0f g" % r["grams"] if r["grams"] else "unknown"))
    if not nozzle: bad.append(("The file never heats the nozzle.",))
    if not plate: bad.append(("The file never heats the bed.",))
    if kind and nozzle and plate:
        good.append(("Nozzle %d, bed %d degrees for %s.", nozzle, plate, kind.upper()))
        for v, (a, b), text in ((nozzle, HOT[kind][0], "Nozzle %d degrees is unusual for %s (usual: %d to %d)."), (plate, HOT[kind][1], "Bed %d degrees is unusual for %s (usual: %d to %d).")):
            if not a <= v <= b: bad.append((text, v, kind.upper(), a, b))
    return good, bad


def report(good, bad, lang="en"):
    L = lambda s: TR.get(s, s) if lang == "tr" else s
    say = lambda x: L(x[0]) % tuple(say(v) if isinstance(v, tuple) else L(v) if isinstance(v, str) else v for v in x[1:]) if len(x) > 1 else L(x[0])
    return "\n".join(["OK  " + say(x) for x in good] + ["!!  " + say(x) for x in bad] + ["", L("Look at these before you print." if bad else "No problem found. Clean the bed and check the loaded filament before you start.")])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("file"); p.add_argument("--material", choices=sorted(HOT)); p.add_argument("--bed", nargs=3, type=float, default=(256, 256, 256)); p.add_argument("--lang", choices=("en", "tr"), default="en"); a = p.parse_args()
    sliced = a.file.lower().endswith((".gcode", ".gcode.3mf")); good, bad = check_sliced(a.file, a.material, a.bed) if sliced else check_model(a.file, a.material or "pla", a.bed)
    print(report(good, bad, a.lang)); sys.exit(bool(bad))
