"""Draw the direct wire from C6's 5 V pad to U3 pin 16 on the interface board's layout, with the 5 V track it bypasses.

usage: pcb_direct_wire.py <file.pcb> <out.png>      (run from the probe folder)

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

# the track from C6's 5 V pad to U3 pin 16: track segments joined end to end (either layer; vias sit on shared ends)
import math
def near(a, b, tol=6): return abs(a[0] - b[0]) < tol and abs(a[1] - b[1]) < tol
def on_pad(pt, key):
    p = pads[key]
    if "seg" in p:
        x1, y1, x2, y2 = p["seg"]; L = math.hypot(x2 - x1, y2 - y1) or 1
        u = max(0, min(1, ((pt[0] - x1) * (x2 - x1) + (pt[1] - y1) * (y2 - y1)) / L ** 2))
        return math.hypot(pt[0] - x1 - u * (x2 - x1), pt[1] - y1 - u * (y2 - y1)) < p["th"] / 2 + 5
    return math.hypot(pt[0] - p["x"], pt[1] - p["y"]) < p["r"] + 5
segs = [((x1, y1), (x2, y2), l) for l, x1, y1, x2, y2, w in lines]
# shortest path by length from C6's 5 V pad to U3-16 over the segment graph
import heapq
start = [i for i, (a, b, l) in enumerate(segs) if on_pad(a, C6_5V) or on_pad(b, C6_5V)]
goal = set(i for i, (a, b, l) in enumerate(segs) if on_pad(a, "U3-16") or on_pad(b, "U3-16"))
length = lambda s: math.hypot(s[1][0] - s[0][0], s[1][1] - s[0][1])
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
path = []
while end is not None: path.append(end); end = prev.get(end)
print("5 V track C6 -> U3-16: %d segments, %.0f mm" % (len(path), sum(length(segs[i]) for i in path) * 0.0254))
a, b = pads[C6_5V], pads["U3-16"]
print("straight line C6 5 V pad -> U3-16: %.0f mm" % (math.hypot(a["x"] - b["x"], a["y"] - b["y"]) * 0.0254))
xs = [segs[i][k][0] for i in path for k in (0, 1)] + [a["x"], b["x"]]; ys = [segs[i][k][1] for i in path for k in (0, 1)] + [a["y"], b["y"]]
box = (min(xs) - 250, max(xs) + 250, min(ys) - 250, max(ys) + 250)
WIRE, ROUTE = "#c0392b", "#7a3fb0"
fig, ax = plt.subplots(figsize=(12, 12 * (box[3] - box[2]) / (box[1] - box[0]) + 0.8), facecolor=SURF)
ax.set_facecolor(SURF); ax.set_aspect("equal"); ax.set_xlim(box[0], box[1]); ax.set_ylim(box[3], box[2])
ax.set_xticks([]); ax.set_yticks([]); [sp.set_color("#e1e0d9") for sp in ax.spines.values()]
scale = ax.get_window_extent().width / (box[1] - box[0]) * 72 / fig.dpi
for l, x1, y1, x2, y2, w in sorted(lines, key=lambda q: -q[0]):
    ax.plot([x1, x2], [y1, y2], color=TOP if l == 1 else BOT, lw=max(w * scale, 0.6), solid_capstyle="round", zorder=1 if l == 2 else 2)
for i in path:
    (x1, y1), (x2, y2), l = segs[i]
    ax.plot([x1, x2], [y1, y2], color=ROUTE, lw=4, alpha=0.55, solid_capstyle="round", zorder=4)
elems = ["U2", "U3", "U4", "U5", "C6", "C5", "RN4"]
for key, p in pads.items():
    el, n = key.rsplit("-", 1)
    if el not in elems: continue
    if "seg" in p: ax.plot(p["seg"][0::2], p["seg"][1::2], color=PAD, lw=p["th"] * scale, solid_capstyle="butt", zorder=3)
    else: ax.add_patch(Circle((p["x"], p["y"]), p["r"], color=PAD, zorder=3))
    if el in ("U2", "U3", "U4", "U5"): ax.text(p["x"], p["y"], n, ha="center", va="center", fontsize=6.5, color="white", zorder=5, fontweight="bold")
for el in elems:
    ps = [p for k, p in pads.items() if k.rsplit("-", 1)[0] == el]
    if not ps: continue
    cx, cy = sum(p["x"] for p in ps) / len(ps), sum(p["y"] for p in ps) / len(ps)
    if box[0] < cx < box[1] and box[2] < cy < box[3]:
        ax.text(cx, cy, el, ha="center", va="center", fontsize=12, color=INK, zorder=5, fontweight="bold")
ax.plot([a["x"], b["x"]], [a["y"], b["y"]], color=WIRE, lw=4, zorder=8, solid_capstyle="round")
for key, txt, (dx, dy) in [(C6_5V, "C6's 5 V pad", (-120, -150)), ("U3-16", "U3 pin 16 (5 V)", (330, 170)), ("U3-8", "U3 pin 8 (ground):\nleave as is", (-200, -170))]:
    p = pads[key]; col = GNDC if key == "U3-8" else WIRE
    ax.add_patch(Circle((p["x"], p["y"]), 40, fill=False, ec=col, lw=3, zorder=9))
    ax.annotate(txt, (p["x"], p["y"]), (p["x"] + dx, p["y"] + dy), fontsize=11, color=col, fontweight="bold", zorder=10, ha="center", va="center",
                arrowprops=dict(arrowstyle="-", color=col, lw=1.6, shrinkB=10), bbox=dict(fc=SURF, ec=col, lw=1.2, boxstyle="round,pad=0.3"))
mx, my = (a["x"] + b["x"]) / 2, (a["y"] + b["y"]) / 2
ax.annotate("the direct wire, about %.0f mm" % (math.hypot(a["x"] - b["x"], a["y"] - b["y"]) * 0.0254), (mx, my), (mx - 150, my + 200), fontsize=11, color=WIRE, fontweight="bold",
            ha="center", zorder=10, arrowprops=dict(arrowstyle="-", color=WIRE, lw=1.4), bbox=dict(fc=SURF, ec=WIRE, lw=1.2, boxstyle="round,pad=0.3"))
ax.set_title("Direct wire from C6's 5 V pad to U3 pin 16 (red); the 5 V track it bypasses, %.0f mm, highlighted in purple and left in place"
             % (sum(length(segs[i]) for i in path) * 0.0254), loc="left", color=INK, fontsize=11)
fig.text(0.01, 0.01, "Revision G layout (interface-910-fix), seen from the component side; top tracks orange, bottom tracks blue.", color=SEC, fontsize=9.5)
plt.savefig(outf, dpi=100, facecolor=SURF)
print("wrote", outf)
