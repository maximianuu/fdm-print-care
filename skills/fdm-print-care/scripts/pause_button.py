#!/usr/bin/env python3
"""Find the pause button on Bambu Studio's device page. Finds only, never clicks. Prints {"pause": [x, y]} or {"pause": null}.
The cancel button is right next to it, so both must be recognised: two orange bars with a gap, and a red square to their right.
usage: pause_button.py window.png [--box X0 Y0 X1 Y1]     (box = progress area; default: lower part of the window)"""
import argparse, json
import numpy as np
from PIL import Image


def _box(m):
    y, x = np.nonzero(m); return None if len(x) < 12 else (x.min(), x.max(), y.min(), y.max())


def find_pause(im, box=None, size=35):
    """size: distance between the two buttons in screenshot pixels"""
    a = np.asarray(im.convert("RGB")).astype(int); h, w = a.shape[:2]; x0, y0, x1, y1 = box or (int(.3 * w), int(.88 * h), int(.7 * w), int(.95 * h)); c = a[y0:y1, x0:x1]; r, g, b = c[..., 0], c[..., 1], c[..., 2]
    orange = (r > 200) & (g > 70) & (g < 185) & (b < 110) & (r - g > 60); o, q = _box(orange), _box((r > 160) & (g < 70) & (b < 70))
    if not o or not q: return None
    if max(o[1] - o[0], o[3] - o[2], q[1] - q[0], q[3] - q[2]) > size or min(o[3] - o[2], q[3] - q[2]) < size * .2: return None
    if not size * .5 < q[0] - o[1] < size * 2 or abs((o[2] + o[3]) - (q[2] + q[3])) > size * .5: return None
    col = orange[o[2]:o[3] + 1, o[0]:o[1] + 1].sum(0)
    if len(col) < 6 or col[len(col) // 2] > .4 * col.max(): return None      # no gap in the middle: a resume triangle, not pause
    return [float((o[0] + o[1]) / 2 + x0), float((o[2] + o[3]) / 2 + y0)]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("image"); p.add_argument("--box", nargs=4, type=int); a = p.parse_args(); print(json.dumps({"pause": find_pause(Image.open(a.image), a.box)}))
