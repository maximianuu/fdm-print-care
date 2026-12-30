#!/usr/bin/env python3
"""Watch a running print from camera frames. Asks before anything happens, never cancels.

One look, for agents that do their own scheduling (exit code 0 = nothing seen, 10 = suspicious, 20 = cannot see):
  watch.py --frame-cmd "ffmpeg -y -i http://CAMERA/stream -frames:v 1 {out}" --filament 13,32,128 --once
Keep watching and ask on Telegram:
  TELEGRAM_BOT_TOKEN=... TELEGRAM_CHAT_ID=... watch.py --frame-cmd "..." --filament 13,32,128 --telegram [--pause-cmd "..."]

--frame-cmd  any command that writes one picture to {out}
--judge-cmd  optional: a command that looks at {frame} and prints JSON {"problem": "none|spaghetti|detached|other", "sure": 0-100}. Plug in any AI model here.
--pause-cmd  optional: runs only after the user answers "pause". Without it the user is told to pause at the printer.
Use a Telegram bot of its own: two programs reading one bot steal each other's messages."""
import argparse, json, os, re, shlex, subprocess, sys, tempfile, time, urllib.parse, urllib.request, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
from warp_gap import warp_gap

PAUSE, KEEP = ("pause", "duraklat", "durdur"), ("keep going", "keep", "continue", "devam etsin", "devam", "durdurma")
TEXT = {"corner": "A corner looks lifted ({gap} px gap).", "spaghetti": "This looks like loose filament instead of layers.", "detached": "The part may have come off the bed.", "other": "Something looks wrong."}


def run(cmd, **names):
    """no shell: placeholders cannot inject commands"""
    def fill(a):
        for k, v in names.items(): a = a.replace("{%s}" % k, v)
        return a
    p = subprocess.run([fill(a) for a in shlex.split(cmd)], capture_output=True, text=True, timeout=120)
    if p.returncode: raise RuntimeError((p.stderr or p.stdout or "command failed").strip()[-200:])
    return p.stdout


class Telegram:
    def __init__(s, token, chat): s.url, s.chat, s.last = "https://api.telegram.org/bot%s/" % token, str(chat), 0; s.updates(0)      # skip messages sent before we asked
    def call(s, method, data=None, headers={}, timeout=40):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(s.url + method, data, headers), timeout=timeout))["result"]
        except Exception as e: raise RuntimeError("Telegram: " + type(e).__name__) from None      # the address holds the token, never print it
    def updates(s, wait):
        r = s.call("getUpdates?timeout=%d&offset=%d" % (wait, s.last + 1), timeout=wait + 20)
        if r: s.last = r[-1]["update_id"]
        return [(m.get("text") or "").strip().lower() for u in r if (m := u.get("message") or {}) and str(m.get("chat", {}).get("id")) == s.chat]
    def send(s, text, photo=None):
        if not photo: return s.call("sendMessage", urllib.parse.urlencode({"chat_id": s.chat, "text": text}).encode())
        b = uuid.uuid4().hex; body = "".join('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n' % (b, k, v) for k, v in (("chat_id", s.chat), ("caption", text[:1000])))
        s.call("sendPhoto", (body + '--%s\r\nContent-Disposition: form-data; name="photo"; filename="f.jpg"\r\nContent-Type: image/jpeg\r\n\r\n' % b).encode() + open(photo, "rb").read() + ("\r\n--%s--\r\n" % b).encode(), {"Content-Type": "multipart/form-data; boundary=" + b})


def answer(text):
    t = re.sub(r"[^\w ]", "", text).strip(); return "pause" if t in PAUSE else "keep" if t in KEEP else None


class Watch:
    def __init__(s, a, chat=None, sleep=time.sleep, clock=time.time): s.a, s.chat, s.sleep, s.clock, s.muted, s.blind = a, chat, sleep, clock, set(), 0; s.dir = tempfile.mkdtemp(prefix="print-watch-")
    def frame(s):
        f = os.path.join(s.dir, "frame-%s.jpg" % uuid.uuid4().hex[:8]); run(s.a.frame_cmd, out=f); im = Image.open(f).convert("RGB")
        if s.a.crop: x, y, w, h = s.a.crop; im = im.crop((x, y, x + w, y + h)); im.save(f, quality=90)
        if max(b - a for a, b in im.resize((64, 36)).getextrema()) < 25: raise RuntimeError("the picture is empty")      # camera off, black or plain frame
        return f, im
    def judge(s, f, im):
        gap = warp_gap(im, s.a.filament, s.a.bed_edge)
        if gap: return "corner", gap
        if s.a.judge_cmd:
            j = json.loads(re.search(r"\{.*\}", run(s.a.judge_cmd, frame=f), re.S)[0]); p = j.get("problem", "none")
            if p not in ("none", "", None) and float(j.get("sure", 0)) >= 60: return p if p in TEXT else "other", gap
        return None, gap
    def look(s):
        """one frame; if suspicious, two more. The tool head often hides the part, so two of three must agree."""
        try:
            f, im = s.frame(); seen = [(*s.judge(f, im), f)]
            while seen[0][0] and len(seen) < 3: s.sleep(s.a.recheck); f, im = s.frame(); seen.append((*s.judge(f, im), f))
        except Exception as e: s.blind += 1; return {"state": "cannot_see", "reason": str(e)[:200]}
        s.blind = 0; bad = [x for x in seen if x[0]]
        r = {"state": "ok", "corner_check": "not possible with this filament colour" if seen[0][1] is None else "done", "frame": seen[-1][2]}
        if len(bad) >= 2: p = max({b[0] for b in bad}, key=lambda k: sum(b[0] == k for b in bad)); b = [x for x in bad if x[0] == p][-1]; r.update(state="suspicious", problem=p, gap_px=b[1], votes="%d/%d" % (len(bad), len(seen)), frame=b[2])
        return r
    def ask(s, r):
        s.chat.send(TEXT[r["problem"]].format(gap=r.get("gap_px")) + ' Shall I pause? Answer "pause" or "keep going". No answer means I do nothing.', r["frame"]); end = s.clock() + s.a.answer_time
        while s.clock() < end:
            for t in s.chat.updates(min(25, max(1, int(end - s.clock())))):
                k = answer(t)
                if k == "keep": s.muted.add(r["problem"]); s.chat.send("OK, the print goes on. I will not ask about this again during this print."); return "keep"
                if k == "pause":
                    if not s.a.pause_cmd: s.chat.send("I cannot pause this printer. Please pause it at the printer now."); return "pause_by_user"
                    try: run(s.a.pause_cmd); s.chat.send("The pause command ran. Please check that the printer has stopped. The print is not cancelled."); return "paused"
                    except Exception as e: s.chat.send("Pausing FAILED: %s. Please pause it at the printer now." % str(e)[:200]); return "pause_failed"
                if t: s.chat.send('Please answer "pause" or "keep going".')
        return "no_answer"
    def step(s):
        r = s.look()
        if r["state"] == "cannot_see" and s.blind == 3: s.chat.send("I cannot see the print (%s). Please check it yourself." % r["reason"])
        if r["state"] == "suspicious" and r["problem"] not in s.muted: r["answer"] = s.ask(r)
        for f in os.listdir(s.dir):
            if os.path.join(s.dir, f) != r.get("frame"): os.remove(os.path.join(s.dir, f))
        return r


if __name__ == "__main__":
    nums = lambda f: lambda v: tuple(f(x) for x in v.split(","))
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("--frame-cmd", required=True); p.add_argument("--filament", type=nums(int), required=True, help="R,G,B of the loaded filament")
    p.add_argument("--crop", type=nums(int), help="x,y,w,h of the camera picture, if the command captures a whole window"); p.add_argument("--bed-edge", type=nums(float), default=(0.55, 0.46)); p.add_argument("--judge-cmd"); p.add_argument("--pause-cmd"); p.add_argument("--telegram", action="store_true"); p.add_argument("--once", action="store_true")
    p.add_argument("--interval", type=int, default=180); p.add_argument("--recheck", type=int, default=20); p.add_argument("--answer-time", type=int, default=3600); p.add_argument("--hours", type=float, default=24); a = p.parse_args()
    if a.once: r = Watch(a).look(); print(json.dumps(r)); sys.exit({"ok": 0, "suspicious": 10, "cannot_see": 20}[r["state"]])
    if not a.telegram: p.error("use --once, or --telegram to keep watching")
    if not os.environ.get("TELEGRAM_BOT_TOKEN") or not os.environ.get("TELEGRAM_CHAT_ID"): p.error("set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID")
    w = Watch(a, Telegram(os.environ["TELEGRAM_BOT_TOKEN"], os.environ["TELEGRAM_CHAT_ID"])); end = time.time() + a.hours * 3600; w.chat.send("Watching the print. I will write if something looks wrong.")
    while time.time() < end:
        try: r = w.step(); print(json.dumps({k: v for k, v in r.items() if k != "frame"}), flush=True)
        except RuntimeError as e: r = {}; print(json.dumps({"state": "error", "reason": str(e)}), flush=True)
        if r.get("answer") in ("paused", "pause_by_user"): break
        time.sleep(a.interval)
