"""python tests/test_all.py   Everything here is synthetic; no printer, slicer or network."""
import hashlib, os, sys, tempfile, zipfile
import numpy as np, trimesh
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "fdm-print-care", "scripts"))
from corner_tabs import add_tabs
from measure import load, measure
from pause_button import find_pause
from strip_geometry import strip
from verify_gcode import verify
from warp_gap import warp_gap
import check as chk
T = tempfile.mkdtemp(); p = lambda n: os.path.join(T, n); fails = 0


def check(name, ok):
    global fails; fails += not ok; print("ok  " if ok else "FAIL", name)


def refuses(f):
    try: f()
    except SystemExit: return True
    return False


for n, e in (("plate", (200, 120, 4)), ("long", (300, 20, 5)), ("huge", (400, 400, 5))): trimesh.creation.box(e).export(p(n + ".stl"))
a = measure(p("plate.stl")); check("size, fit, watertight", a["size_mm"] == [200, 120, 4] and a["fits_bed"] and a["watertight"] and a["overhang_mm2"] == 0 and abs(a["bed_contact_mm2"] - 24000) < 5)
check("long part fits diagonally", measure(p("long.stl"))["rotate_deg"] not in (None, 0, 90)); check("huge part does not fit", not measure(p("huge.stl"))["fits_bed"])
u, n = add_tabs(load(p("plate.stl"))); top = u.section(plane_origin=[0, 0, 1], plane_normal=[0, 0, 1]).extents
check("four tabs, first layer only", n == 4 and u.is_watertight and u.extents[0] > 215 and abs(top[0] - 200) < .01); check("no tabs without room", refuses(lambda: add_tabs(load(p("long.stl")))))

G = "; machine: P1P\nM190 S55\nM109 S235\n; FEATURE: Outer wall\nG1 X10 Y10 E.5\nG1 X200 Y90 E1.5\n; nozzle_temperature = 235\n; nozzle_temperature_initial_layer = 235\n; textured_plate_temp_initial_layer = 55\n; wall_loops = 3\n; sparse_infill_density = 25%\n"
W = dict(nozzle_temperature=235, nozzle_temperature_initial_layer=235, textured_plate_temp_initial_layer=55, wall_loops=3, sparse_infill_density="25%")


def pack(g, name="a.gcode.3mf", md5=None):
    with zipfile.ZipFile(p(name), "w") as z:
        z.writestr("Metadata/plate_1.gcode", g); z.writestr("Metadata/plate_1.gcode.md5", md5 or hashlib.md5(g.encode()).hexdigest()); z.writestr("Metadata/slice_info.config", '<x key="prediction" value="3600"/><x key="weight" value="12.5"/><x key="printer_model_id" value=""/>')
        z.writestr("3D/3dmodel.model", "<model><resources><object/></resources><build><item/></build></model>"); z.writestr("3D/Objects/o.model", "x" * 999)
    return p(name)


r = verify(pack(G), W, printer="P1P"); check("good file passes, time and grams read", r["ok"] and r["seconds"] == 3600 and r["grams"] == 12.5)
for name, g in (("nozzle", G.replace("temperature = 235", "temperature = 220")), ("start code", G.replace("M109 S235", "M109 S220")), ("walls", G.replace("loops = 3", "loops = 2")), ("missing key", G.replace("; wall_loops = 3\n", "")), ("off the bed", G.replace("X200", "X260")), ("printer", G.replace("P1P", "A1")), ("no toolpath", G.replace(" E", " F"))):
    check("caught: " + name, not verify(pack(g), W, printer="P1P")["ok"])
check("caught: md5", not verify(pack(G, md5="0" * 32), W)["ok"])
words = lambda f, **k: chk.report(*f(**k)); S_ = lambda g, m="tpu": chk.check_sliced(pack(g), m, (256, 256, 256))
g, b = S_(G); check("check: sliced file is ready", not b and "1 h 00 min" in chk.report(g, b) and "Nozzle 235, bed 55" in chk.report(g, b))
check("check: hot purge is not the print temperature", not S_(G.replace("M109 S235", "M109 S235\nM104 S270\nM104 S235"))[1]); check("check: cold bed for TPU", "Bed 40" in chk.report(*S_(G.replace("M190 S55", "M190 S40")))); check("check: wrong material", len(S_(G, "pla")[1]) == 0 and "Bed 55" in chk.report(*S_(G, "petg")))
check("check: no heating", len(S_(G.replace("M109 S235\n", "").replace("M190 S55\n", ""))[1]) == 2); check("check: off the bed", bool(S_(G.replace("X200", "X260"))[1]))
B = (256, 256, 256); check("check: long flat TPU part", "corner tabs" in chk.report(*chk.check_model(p("plate.stl"), "tpu", B))); check("check: huge part", "Does not fit" in chk.report(*chk.check_model(p("huge.stl"), "pla", B)))
check("check: Turkish", "sığmıyor" in chk.report(*chk.check_model(p("huge.stl"), "pla", B), "tr") and "sa 00 dk" in chk.report(g, b, "tr"))
strip(pack(G), p("b.gcode.3mf"), "C11"); z = zipfile.ZipFile(p("b.gcode.3mf")); check("geometry removed, G-code unchanged", "3D/Objects/o.model" not in z.namelist() and z.read("Metadata/plate_1.gcode").decode() == G and b"C11" in z.read("Metadata/slice_info.config"))


def frame(lift, colour=(30, 70, 190), left=False):
    """bed, part wall and first layer line; the wall is raised toward one corner by `lift` pixels"""
    rnd = np.random.default_rng(1); a = np.clip(rnd.normal(55, 5, (915, 1678, 1)) + rnd.normal(0, 2, (915, 1678, 3)), 0, 255)
    for x in range(400, 1150):
        base = 480 + int(.14 * (x - 400)); t = (1150 - x if left else x - 400) / 750; g = int(max(0, (t - .35) / .65) * lift); a[base - 7:base, x] = colour; a[base - 7 - g:base - 7, x] = 35; a[base - 77 - g:base - 7 - g, x] = colour
    return Image.fromarray(a.astype("uint8"))


for c, name in (((30, 70, 190), "blue"), ((235, 110, 25), "orange"), ((25, 160, 70), "green")):
    check("healthy %s part: 0" % name, warp_gap(frame(0, c), c) == 0)
    for left in (0, 1): check("lifted %s corner (%s)" % (name, "left" if left else "right"), abs(warp_gap(frame(30, c, left), c) - 30) <= 4)
for c, name in (((235, 235, 235), "white"), ((150, 150, 150), "grey")):
    check("healthy %s part: 0" % name, warp_gap(frame(0, c), c) == 0)
    for left in (0, 1): check("lifted %s corner (%s)" % (name, "left" if left else "right"), abs(warp_gap(frame(30, c, left), c) - 30) <= 5)
g = np.asarray(frame(0, (235, 235, 235))).copy(); rnd = np.random.default_rng(3)
for _ in range(400): y, x = rnd.integers(560, 760), rnd.integers(300, 1300); g[y:y + 4, x:x + 7] = 230
check("glints on the bed are not a gap", warp_gap(Image.fromarray(g), (235, 235, 235)) == 0); check("large lift", warp_gap(frame(110), (30, 70, 190)) > 90 and warp_gap(frame(110, (235, 235, 235)), (235, 235, 235)) > 90)
check("white filament, nothing visible: cannot measure", warp_gap(Image.new("RGB", (1678, 915), (55, 53, 48)), (235, 235, 235)) is None)
check("half-size frame", warp_gap(frame(30).resize((839, 457)), (30, 70, 190)) > 15); check("empty bed: 0", warp_gap(Image.new("RGB", (1678, 915), (55, 53, 48)), (30, 70, 190)) == 0); check("black filament: cannot measure", warp_gap(frame(30), (20, 20, 20)) is None)


def ui(kind="pause", red=True):
    i = Image.new("RGB", (2560, 1320), "white"); d = ImageDraw.Draw(i)
    if kind == "pause": d.rectangle((1036, 1196, 1038, 1208), fill=(255, 111, 0)); d.rectangle((1046, 1196, 1048, 1208), fill=(255, 111, 0))
    if kind == "resume": d.polygon([(1036, 1195), (1036, 1209), (1049, 1202)], fill=(255, 111, 0))
    if red: d.rectangle((1070, 1196, 1082, 1208), fill=(208, 27, 27))
    return i


b = find_pause(ui()); check("pause found, not cancel", b is not None and abs(b[0] - 1042) <= 1 and abs(b[1] - 1202) <= 1)
for name, i in (("resume triangle", ui("resume")), ("no cancel button", ui(red=False)), ("only cancel", ui(None)), ("blank", ui(None, False))): check("no result: " + name, find_pause(i) is None)
# ---- watching: a fake camera command, a fake chat, no waiting
import argparse, json, shlex, subprocess
import watch
open(p("cam.py"), "w").write("import sys, shutil, os\nd = sys.argv[1]; q = open(d + '/queue').read().split(); f = q.pop(0) if len(q) > 1 else q[0]; open(d + '/queue', 'w').write(' '.join(q))\nif f == 'fail': sys.exit('camera offline')\nshutil.copy(d + '/' + f + '.jpg', sys.argv[2])\n")
frame(0).save(p("good.jpg")); frame(30).save(p("lift.jpg")); Image.new("RGB", (1678, 915), (20, 20, 20)).save(p("dark.jpg"))
CAM = " ".join(shlex.quote(v) for v in (sys.executable, p("cam.py"), T)) + " {out}"


class Chat:
    def __init__(s, *answers): s.answers, s.sent = list(answers), []
    def send(s, text, photo=None): s.sent.append(("photo: " if photo and os.path.exists(photo) else "") + text)
    def updates(s, wait): now[0] += wait; return s.answers.pop(0) if s.answers else []


now = [0.0]


def watcher(queue, *answers, **k):
    open(p("queue"), "w").write(queue); a = argparse.Namespace(**dict(dict(frame_cmd=CAM, filament=(30, 70, 190), crop=None, bed_edge=(.55, .46), judge_cmd=None, pause_cmd=None, recheck=20, answer_time=100), **k)); return watch.Watch(a, Chat(*answers), sleep=lambda s: None, clock=lambda: now[0])


w = watcher("good"); check("healthy print: silent", w.step()["state"] == "ok" and not w.chat.sent)
w = watcher("good", filament=(20, 20, 20)); w.step(); w.step(); check("black filament: says once that it cannot measure", len(w.chat.sent) == 1 and "cannot measure" in w.chat.sent[0])
w = watcher("lift good good"); check("one bad frame: silent", w.step()["state"] == "ok" and not w.chat.sent)
w = watcher("lift"); r = w.step(); check("lifted corner: asks with a picture, no answer = nothing done", r["answer"] == "no_answer" and len(w.chat.sent) == 1 and w.chat.sent[0].startswith("photo: ") and "Shall I pause?" in w.chat.sent[0])
w = watcher("lift", ["keep going"]); a = w.step()["answer"]; n = len(w.chat.sent); w.step(); check("'keep going' mutes this problem", a == "keep" and len(w.chat.sent) == n)
done = p("paused"); PC = " ".join(shlex.quote(v) for v in (sys.executable, "-c", "open(%r, 'w')" % done))
w = watcher("lift", pause_cmd=PC); w.step(); check("pause command never runs without an answer", not os.path.exists(done))
w = watcher("lift", ["yes"], ["pause"], pause_cmd=PC); a = w.step()["answer"]; check("a bare 'yes' is not enough; 'pause' runs the command", a == "paused" and os.path.exists(done) and any("Please answer" in m for m in w.chat.sent))
w = watcher("lift", ["duraklat"]); check("no pause command: the user is told", w.step()["answer"] == "pause_by_user" and "cannot pause" in w.chat.sent[-1])
w = watcher("lift", ["pause"], pause_cmd=shlex.quote(sys.executable) + " -c 1/0"); check("failed pause is reported", w.step()["answer"] == "pause_failed" and "FAILED" in w.chat.sent[-1])
w = watcher("fail"); [w.step() for _ in range(5)]; check("camera offline: said once, on the third try", len(w.chat.sent) == 1 and "cannot see" in w.chat.sent[0])
w = watcher("dark"); check("plain dark picture is not 'fine'", w.step()["state"] == "cannot_see")
J = " ".join(shlex.quote(v) for v in (sys.executable, "-c", "print('{\"problem\": \"spaghetti\", \"sure\": 90}')", "{frame}"))
w = watcher("good", judge_cmd=J); r = w.step(); check("AI verdict is used", r["problem"] == "spaghetti" and "loose filament" in w.chat.sent[0])
for q, c in (("good", 0), ("lift", 10), ("fail", 20)):
    open(p("queue"), "w").write(q); x = subprocess.run([sys.executable, watch.__file__, "--frame-cmd", CAM, "--filament", "30,70,190", "--recheck", "0", "--once"], capture_output=True, text=True); check("--once %s: exit code %d" % (q, c), x.returncode == c and json.loads(x.stdout)["state"])


class Up(watch.Telegram):
    def __init__(s): s.chat, s.last = "7", 0
    def call(s, m, *a, **k): return [{"update_id": 5, "message": {"chat": {"id": 7}, "text": "Pause"}}, {"update_id": 6, "message": {"chat": {"id": 99}, "text": "pause"}}]


watch.LANG = "tr"; w = watcher("lift", ["devam etsin"]); w.step(); check("Turkish messages", "Duraklatayım mı?" in w.chat.sent[0] and "Tamam, baskı sürüyor" in w.chat.sent[1])
w = watcher("fail"); [w.step() for _ in range(3)]; check("Turkish: cannot see", "göremiyorum" in w.chat.sent[0]); watch.LANG = "en"
check("every message has a translation", all(k in watch.TR for k in watch.TEXT.values()))
old = watch.Telegram.call; watch.Telegram.call = lambda s, m, *a, **k: [{"message": {"chat": {"id": 7, "first_name": "Ada"}}}, {"message": {"chat": {"id": 7, "first_name": "Ada"}}}, {"edited_message": {}}]
check("setup finds the chat id", watch.find_chats("x") == [("7", "Ada")]); watch.Telegram.call = old
u = Up(); check("messages from other chats are ignored", u.updates(0) == ["pause"] and u.last == 6)
print("FAILED:", fails); sys.exit(bool(fails))
