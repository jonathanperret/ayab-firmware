"""Draw a proposed layout change: C6 moved from beside U3 pin 8 to just below U3 pin 16, with two short links,
and the supply loop it makes (pin 16 -> C6 -> ground via -> pin 8) against today's.

usage: pcb_c6_move.py <file.pcb> <out.png>      (run from the probe folder)

Two panels: the expander U3 with its supply pin 16 and ground pin 8, and the controller (Metro
Mini, U1) with the trigger pin D12 and a ground pin. Seen from the component side, as the
layout file has it. Top-layer tracks in orange, bottom-layer tracks in blue.
Pad and pin positions are read from the file; what is marked is set in PANELS below.
"""
import sys, re
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle

fn, outf = sys.argv[1], sys.argv[2]


def num(s):
    s = s.strip()
    return float(s[:-3]) if s.endswith("mil") else float(s[:-2]) / 0.0254 if s.endswith("mm") else float(s) / 100.0


lines, pads, names, layer, elem = [], {}, {}, None, None
for raw in open(fn):
    t = raw.strip()
    m = re.match(r'Layer\((\d+) "', t)
    if m: layer, elem = int(m.group(1)), None; continue
    m = re.match(r"Element\[(.*)\]", t)
    if m:
        f = re.findall(r'"[^"]*"|\S+', m.group(1))
        elem, layer = dict(name=f[2].strip('"'), x=num(f[4]), y=num(f[5])), None
        continue
    if elem is not None:
        m = re.match(r"Pad\[(.*)\]", t)
        if m:
            f = re.findall(r'"[^"]*"|\S+', m.group(1))
            x1, y1, x2, y2, th = [num(v) for v in f[:5]]
            key = "%s-%s" % (elem["name"], f[8].strip('"'))
            pads[key] = dict(seg=(elem["x"] + x1, elem["y"] + y1, elem["x"] + x2, elem["y"] + y2), th=th,
                             x=elem["x"] + (x1 + x2) / 2, y=elem["y"] + (y1 + y2) / 2)
            names[key] = f[7].strip('"')
            continue
        m = re.match(r"Pin\[(.*)\]", t)
        if m:
            f = re.findall(r'"[^"]*"|\S+', m.group(1))
            key = "%s-%s" % (elem["name"], f[7].strip('"'))
            pads[key] = dict(x=elem["x"] + num(f[0]), y=elem["y"] + num(f[1]), r=num(f[2]) / 2)
            names[key] = f[6].strip('"')
            continue
    if layer in (1, 2):
        m = re.match(r"Line\[(.*)\]", t)
        if m:
            f = m.group(1).split()
            lines.append((layer, num(f[0]), num(f[1]), num(f[2]), num(f[3]), num(f[4])))

SURF, INK, SEC, TOP, BOT, PAD = "#fcfcfb", "#0b0b0b", "#52514e", "#eb9a6a", "#9dbfe8", "#8a8a84"
CH1, CH2, GNDC = "#c9a400", "#1c5cab", "#2b2d33"
CH3 = "#b0307a"
# C6's two pads: the one on the 5 V bus is the one further from U3 (entry 194); told apart by position
C6_5V, C6_GND = sorted(["C6-1", "C6-2"], key=lambda k: pads[k]["x"])
print("C6: 5 V pad", C6_5V, pads[C6_5V]["x"], pads[C6_5V]["y"], "; ground pad", C6_GND, pads[C6_GND]["x"], pads[C6_GND]["y"])
# name, box (xmin, xmax, ymin, ymax in mil), elements whose pads are drawn and numbered,
# marks: (pad, colour, text, text offset in mil)


import math, heapq
def near(a, b, tol=6): return abs(a[0] - b[0]) < tol and abs(a[1] - b[1]) < tol
def on_pt(pt, q, r): return math.hypot(pt[0] - q[0], pt[1] - q[1]) < r
def on_pad(pt, key):
    p = pads[key]
    if "seg" in p:
        x1, y1, x2, y2 = p["seg"]; L = math.hypot(x2 - x1, y2 - y1) or 1
        u = max(0, min(1, ((pt[0] - x1) * (x2 - x1) + (pt[1] - y1) * (y2 - y1)) / L ** 2))
        return math.hypot(pt[0] - x1 - u * (x2 - x1), pt[1] - y1 - u * (y2 - y1)) < p["th"] / 2 + 5
    return math.hypot(pt[0] - p["x"], pt[1] - p["y"]) < p["r"] + 5
segs = [((x1, y1), (x2, y2), l) for l, x1, y1, x2, y2, w in lines]
length = lambda s: math.hypot(s[1][0] - s[0][0], s[1][1] - s[0][1])
def path(startf, goalf):
    start = [i for i, s in enumerate(segs) if startf(s)]; goal = set(i for i, s in enumerate(segs) if goalf(s))
    dist, prev, q = {}, {}, []
    for i in start: dist[i] = length(segs[i]); heapq.heappush(q, (dist[i], i))
    end = None
    while q:
        d, i = heapq.heappop(q)
        if d > dist.get(i, 1e18): continue
        if i in goal: end = i; break
        for j, s in enumerate(segs):
            if j != i and any(near(e, f) for e in segs[i][:2] for f in s[:2]):
                nd = d + length(s)
                if nd < dist.get(j, 1e18): dist[j] = nd; prev[j] = i; heapq.heappush(q, (nd, j))
    out = []
    while end is not None: out.append(end); end = prev.get(end)
    return out
mm = lambda ids: sum(length(segs[i]) for i in ids) * 0.0254
GVIA = (4480, 690)                 # the through via joining U3's ground to U5 pin 9 and the ground bus
NEW_C6 = (4460, 770)               # centre; same orientation as now, so C6-2 (5 V) on the left
p5, pg = (NEW_C6[0] - 55, NEW_C6[1]), (NEW_C6[0] + 55, NEW_C6[1])
LINK5 = ((4355, 722), p5)          # from the end of pin 16's pad
LINKG = (pg, GVIA)
gnd_path = path(lambda s: on_pad(s[0], "U3-8") or on_pad(s[1], "U3-8"), lambda s: on_pt(s[0], GVIA, 30) or on_pt(s[1], GVIA, 30))
old5 = path(lambda s: on_pad(s[0], C6_5V) or on_pad(s[1], C6_5V), lambda s: on_pad(s[0], "U3-16") or on_pad(s[1], "U3-16"))
oldg = path(lambda s: on_pad(s[0], "U3-8") or on_pad(s[1], "U3-8"), lambda s: on_pad(s[0], C6_GND) or on_pad(s[1], C6_GND))
dl = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1]) * 0.0254
new5_mm = dl(*LINK5); newg_mm = dl(*LINKG) + mm(gnd_path)
old5_mm = mm(old5); oldg_mm = mm(oldg) if oldg else dl(pads["U3-8"].values().__iter__().__next__() if False else (pads["U3-8"]["x"], pads["U3-8"]["y"]), (pads[C6_GND]["x"], pads[C6_GND]["y"]))
print("today: 5 V side %.0f mm, ground side %.0f mm" % (old5_mm, oldg_mm))
print("moved: 5 V side %.1f mm, ground side %.1f mm (link %.1f + pin 8 to the via %.1f)" % (new5_mm, newg_mm, dl(*LINKG), mm(gnd_path)))
box = (3600, 4800, 0, 960)
NEW, LOOP, OLD = "#c0392b", "#7a3fb0", "#9a9a94"
fig, ax = plt.subplots(figsize=(13, 10.4), facecolor=SURF)
ax.set_facecolor(SURF); ax.set_aspect("equal"); ax.set_xlim(box[0], box[1]); ax.set_ylim(box[3], box[2])
ax.set_xticks([]); ax.set_yticks([]); [sp.set_color("#e1e0d9") for sp in ax.spines.values()]
scale = ax.get_window_extent().width / (box[1] - box[0]) * 72 / fig.dpi
for l, x1, y1, x2, y2, w in sorted(lines, key=lambda q: -q[0]):
    ax.plot([x1, x2], [y1, y2], color=TOP if l == 1 else BOT, lw=max(w * scale, 0.6), solid_capstyle="round", zorder=1 if l == 2 else 2)
for i in gnd_path:
    (x1, y1), (x2, y2), l = segs[i]
    ax.plot([x1, x2], [y1, y2], color=LOOP, lw=5, alpha=0.5, solid_capstyle="round", zorder=4)
for key, p in pads.items():
    el, n = key.rsplit("-", 1)
    if el not in ("U3", "U5", "RN3", "RN4", "C6"): continue
    col = OLD if el == "C6" else PAD
    if "seg" in p: ax.plot(p["seg"][0::2], p["seg"][1::2], color=col, lw=p["th"] * scale, solid_capstyle="butt", zorder=3, alpha=0.5 if el == "C6" else 1)
    else: ax.add_patch(Circle((p["x"], p["y"]), p["r"], color=col, zorder=3))
    if el in ("U3", "U5"): ax.text(p["x"], p["y"], n, ha="center", va="center", fontsize=7, color="white", zorder=5, fontweight="bold")
for el, (cx, cy) in (("U3", (4180, 510)), ("U5", (4830, 490))): ax.text(cx, cy, el, ha="center", va="center", fontsize=13, color=INK, fontweight="bold", zorder=5)
c6x = (pads["C6-1"]["x"] + pads["C6-2"]["x"]) / 2
ax.plot([c6x - 90, c6x + 90], [475 - 60, 475 + 60], color=NEW, lw=2, zorder=6); ax.plot([c6x - 90, c6x + 90], [475 + 60, 475 - 60], color=NEW, lw=2, zorder=6)
ax.annotate("C6 today: remove, with its two stubs\n(5 V below RN3's branch, ground to the via)", (c6x, 475), (c6x - 20, 860), fontsize=10, color=NEW, ha="center", zorder=9,
            arrowprops=dict(arrowstyle="-", color=NEW, lw=1.2), bbox=dict(fc=SURF, ec=NEW, lw=1, boxstyle="round,pad=0.3"))
from matplotlib.patches import Rectangle
for (px, py) in (p5, pg): ax.add_patch(Rectangle((px - 35.5, py - 31.5), 71, 63, color=NEW, zorder=7))
ax.add_patch(Rectangle((NEW_C6[0] - 90, NEW_C6[1] - 40), 180, 80, fill=False, ec=NEW, lw=1, ls="--", zorder=7))
for (a, b) in (LINK5, LINKG): ax.plot([a[0], b[0]], [a[1], b[1]], color=NEW, lw=20 * scale, solid_capstyle="round", zorder=7)
ax.annotate("C6 moved here (1206, same part, same orientation):\n5 V pad on pin 16's track, %.1f mm link from pin 16;\nground pad %.1f mm from the via to U5 pin 9" % (new5_mm, dl(*LINKG)),
            NEW_C6, (NEW_C6[0] + 30, 905), fontsize=10, color=NEW, ha="center", zorder=9,
            arrowprops=dict(arrowstyle="-", color=NEW, lw=1.2), bbox=dict(fc=SURF, ec=NEW, lw=1, boxstyle="round,pad=0.3"))
ax.annotate("pin 8's existing ground path to that via, %.0f mm" % mm(gnd_path), (4200, 688), (4150, 590), fontsize=10, color=LOOP, ha="center", zorder=9,
            arrowprops=dict(arrowstyle="-", color=LOOP, lw=1.2), bbox=dict(fc=SURF, ec=LOOP, lw=1, boxstyle="round,pad=0.3"))
ax.set_title("Proposed: C6 moved to U3 pin 16. Supply loop today %.0f mm 5 V + %.0f mm ground; moved %.0f mm + %.0f mm (the bench wire: 16 + 10)"
             % (old5_mm, oldg_mm, new5_mm, newg_mm), loc="left", color=INK, fontsize=10.5)
fig.text(0.01, 0.01, "Revision G layout (interface-910-fix), component side; top tracks orange, bottom blue. Checked in a copy of the board file: gEDA pcb 4.2.2 DRC clean (as the board is today); nets unchanged.", color=SEC, fontsize=9)
plt.savefig(outf, dpi=100, facecolor=SURF)
print("wrote", outf)
