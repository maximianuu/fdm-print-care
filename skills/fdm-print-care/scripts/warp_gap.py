#!/usr/bin/env python3
"""Look for a lifted corner in a print-camera frame. When a corner lifts, the first layer line stays on the bed and a dark wedge opens above it, wider toward the corner.
usage: warp_gap.py frame.jpg --filament R,G,B [--bed-edge 0.55,0.46]
Prints {"gap_px": N}: 0 = none seen (not proof that all is well), null = cannot measure (black or dark filament, or too little light). Pixels are for a 1678 px wide frame.
--bed-edge a,b: ignore everything below y = a*height + b*x, where the bright front edge of the bed is. The default suits the P1P camera."""
import argparse, json, warnings
import numpy as np
from PIL import Image, ImageFilter


BIG = 160                                                     # largest believable gap (px)
WALL, STRAIGHT, RUN = 14, 0.7, 14                              # white and grey: least wall above the gap (px), share of columns on one straight line, least sideways run (px)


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


def _long_runs(part):
    """keep only sideways runs of RUN px or more: glints and noise are short, a printed line is long"""
    h, w = part.shape; z = np.zeros((h, 1), int); s = np.hstack([z, np.cumsum(part, 1)]); full = (s[:, RUN:] - s[:, :-RUN]) == RUN; c = np.hstack([z, np.cumsum(full, 1)]); x = np.arange(w)
    return c[:, np.minimum(x, w - RUN) + 1] - c[:, np.maximum(x - RUN + 1, 0)] > 0


def _bright_part(a, edge):
    """White or grey filament has no hue to follow, so follow brightness: the part is clearly brighter than the bed in front of it."""
    lum = np.asarray(Image.fromarray(a.mean(2).clip(0, 255).astype("uint8")).filter(ImageFilter.BoxBlur(2))).astype(float); h, w = lum.shape
    bed = []                                                      # the bed's own brightness, column by column: just above its front edge
    for x in range(w): e = min(h - 30, int(edge[0] * h + edge[1] * x)); bed.append(np.median(lum[max(0, e - 90):max(1, e - 15), x]))
    bed = np.asarray(Image.fromarray(np.array(bed, np.float32)[None]).resize((w // 40, 1), Image.BOX).resize((w, 1), Image.BILINEAR))[0]
    part = lum > np.maximum(bed + 28, bed * 1.45)
    if part.any(): part &= lum > bed + 0.3 * (np.percentile(lum[part], 75) - bed)          # not the part's own reflection on the bed
    return _long_runs(part)


def warp_gap(im, filament, bed_edge=(0.55, 0.46)):
    neutral = max(filament) - min(filament) <= 45
    if neutral and max(filament) < 100: return None              # black, dark grey: a shadow on it cannot be told from the part
    if im.width != 1678: im = im.resize((1678, round(im.height * 1678 / im.width)))
    a = np.asarray(im.convert("RGB").filter(ImageFilter.GaussianBlur(1))).astype(float); hi = a.max(2); chroma = hi - a.min(2)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore"); diff = np.abs(np.angle(np.exp(1j * (_hue(a[..., 0], a[..., 1], a[..., 2]) - _hue(*map(float, filament))))))
    part = _bright_part(a, bed_edge) if neutral else _long_runs((chroma > 45) & (diff < 0.75)); solid = part | (hi > 95); h, w = part.shape; top = int(0.33 * h); gaps, line = [], []
    for x in range(60, w - 40, 6):
        y = np.nonzero(part[top:min(h - 30, int(bed_edge[0] * h + bed_edge[1] * x)), x])[0]; line.append(y[-1] if len(y) else np.nan)
        if not len(y): gaps.append(-1); continue
        n = b = y[-1]
        while n >= 0 and solid[top + n, x]: n -= 1                 # the line on the bed
        if b - n > 22: gaps.append(0); continue                  # thick: the wall reaches the bed
        m = n
        while m >= 0 and not solid[top + m, x]: m -= 1            # the dark gap above it
        k = m
        while neutral and k >= 0 and solid[top + k, x]: k -= 1     # the wall above the gap
        gaps.append(n - m if m >= 0 and n - m < BIG and (not neutral or m - k >= WALL) else 0)
    if neutral and np.mean(~np.isnan(line)) < 0.25: return None    # hardly anything stands out from the bed: too dark, or too close in colour
    if neutral:                                                   # glints on the bed are bright too, but only a printed line is straight and unbroken
        for i in range(len(gaps)):
            q = np.array(line[max(0, i - 4):i + 5]); z = np.arange(len(q)); ok = ~np.isnan(q)
            if gaps[i] <= 0: continue
            u, v = z[ok], q[ok]; m = np.median([(v[b] - v[a]) / (u[b] - u[a]) for a in range(len(u)) for b in range(a + 1, len(u))]) if len(u) > 1 else 0      # robust line: a glint may spoil a few columns
            if len(u) < 7 or np.mean(np.abs(v - m * u - np.median(v - m * u)) < 4) < STRAIGHT: gaps[i] = -1
    L = [int(np.median(v)) if len(v := [q for q in gaps[i:i + 5] if q >= 0]) >= 3 else -1 for i in range(0, len(gaps), 5)]
    return max(_wedge(L), _wedge(L[::-1]))


if __name__ == "__main__":
    nums = lambda f: lambda s: tuple(f(v) for v in s.split(","))
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("frame"); p.add_argument("--filament", type=nums(int), required=True); p.add_argument("--bed-edge", type=nums(float), default=(0.55, 0.46))
    a = p.parse_args(); print(json.dumps({"gap_px": warp_gap(Image.open(a.frame), a.filament, a.bed_edge)}))
