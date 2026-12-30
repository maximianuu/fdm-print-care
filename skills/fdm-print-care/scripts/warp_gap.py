#!/usr/bin/env python3
"""Look for a lifted corner in a print-camera frame. When a corner lifts, the first layer line stays on the bed and a dark wedge opens above it, wider toward the corner.
usage: warp_gap.py frame.jpg --filament R,G,B [--bed-edge 0.55,0.46]
Prints {"gap_px": N}: 0 = none seen (not proof that all is well), null = cannot measure this filament colour. Pixels are for a 1678 px wide frame.
--bed-edge a,b: ignore everything below y = a*height + b*x, where the bright front edge of the bed is. The default suits the P1P camera."""
import argparse, json, warnings
import numpy as np
from PIL import Image, ImageFilter


def _wedge(L):
    """Largest gap in a run that keeps growing; up to two slices may be broken by texture or glare."""
    best = 0
    for i, start in enumerate(L):
        if not 4 <= start <= 20: continue
        j, top, n, miss = i, start, 1, 0
        while j + 1 < len(L) and miss <= 2:
            j += 1
            if max(5, top - 4) <= L[j] <= top + 14: top = max(top, L[j]); n += 1; miss = 0
            else: miss += 1
        if n >= 4 and top - start >= 8: best = max(best, top)
    return best


def _hue(r, g, b):
    return np.arctan2(1.732 * (g - b), 2.0 * r - g - b)


def warp_gap(im, filament, bed_edge=(0.55, 0.46)):
    if max(filament) - min(filament) <= 45: return None          # white, grey, black: looks like the bed or the tool head
    if im.width != 1678: im = im.resize((1678, round(im.height * 1678 / im.width)))
    a = np.asarray(im.convert("RGB").filter(ImageFilter.GaussianBlur(1))).astype(float); hi = a.max(2); chroma = hi - a.min(2)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore"); diff = np.abs(np.angle(np.exp(1j * (_hue(a[..., 0], a[..., 1], a[..., 2]) - _hue(*map(float, filament))))))
    part = (chroma > 45) & (diff < 0.75); solid = part | (hi > 95); h, w = part.shape; top = int(0.33 * h); gaps = []
    for x in range(60, w - 40, 6):
        y = np.nonzero(part[top:min(h - 30, int(bed_edge[0] * h + bed_edge[1] * x)), x])[0]
        if not len(y): gaps.append(-1); continue
        n = b = y[-1]
        while n >= 0 and part[top + n, x]: n -= 1                 # the line on the bed
        if b - n > 22: gaps.append(0); continue                  # thick: the wall reaches the bed
        m = n
        while m >= 0 and not solid[top + m, x]: m -= 1            # the dark gap above it
        gaps.append(n - m if m >= 0 and n - m < 70 else 0)
    L = [int(np.median(v)) if len(v := [q for q in gaps[i:i + 5] if q >= 0]) >= 3 else -1 for i in range(0, len(gaps), 5)]
    return max(_wedge(L), _wedge(L[::-1]))


if __name__ == "__main__":
    nums = lambda f: lambda s: tuple(f(v) for v in s.split(","))
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("frame"); p.add_argument("--filament", type=nums(int), required=True); p.add_argument("--bed-edge", type=nums(float), default=(0.55, 0.46))
    a = p.parse_args(); print(json.dumps({"gap_px": warp_gap(Image.open(a.frame), a.filament, a.bed_edge)}))
