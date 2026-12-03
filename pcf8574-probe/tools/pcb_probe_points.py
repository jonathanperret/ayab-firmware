"""Draw where to put the scope probes, on the copper of the interface board's layout.

usage: pcb_probe_points.py <file.pcb> <out.png>      (run from the probe folder)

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
PANELS = [
    ("Channel 1 across the expander U3; for capture E, a probe across C6", (3550, 5250, -80, 1050), ["U3", "U5", "C6", "RN4"],
     [("U3-16", CH1, "channel 1 tip:\nU3 pin 16 (5 V)", (60, 260)),
      ("U3-8", GNDC, "channel 1 ground spring:\nU3 pin 8 (ground)", (160, -330)),
      (C6_5V, CH3, "capture E, tip:\nC6's 5 V pad", (-10, -330)),
      (C6_GND, GNDC, "capture E, ground spring:\nC6's ground pad\n(never on the 5 V pad)", (-70, 330))]),
    ("Channel 2: the trigger from the controller (Metro Mini, U1)", (250, 2250, 200, 1750), ["U1"],
     [("U1-27", CH2, "channel 2 tip:\nD12 (trigger output)", (380, 0)),
      ("U1-5", GNDC, "channel 2 ground:\nGND", (-380, 0))]),
]
fig, axes = plt.subplots(1, 2, figsize=(14, 7.6), facecolor=SURF)
for ax, (title, box, elems, marks) in zip(axes, PANELS):
    ax.set_facecolor(SURF); ax.set_aspect("equal"); ax.set_xlim(box[0], box[1]); ax.set_ylim(box[3], box[2])
    ax.set_xticks([]); ax.set_yticks([]); [sp.set_color("#e1e0d9") for sp in ax.spines.values()]
    scale = ax.get_window_extent().width / (box[1] - box[0]) * 72 / fig.dpi   # points per mil
    for l, x1, y1, x2, y2, w in sorted(lines, key=lambda q: -q[0]):
        ax.plot([x1, x2], [y1, y2], color=TOP if l == 1 else BOT, lw=max(w * scale, 0.6), solid_capstyle="round", zorder=1 if l == 2 else 2)
    for key, p in pads.items():
        el, n = key.rsplit("-", 1)
        if el not in elems: continue
        if "seg" in p:
            ax.plot(p["seg"][0::2], p["seg"][1::2], color=PAD, lw=p["th"] * scale, solid_capstyle="butt", zorder=3)
        else:
            ax.add_patch(Circle((p["x"], p["y"]), p["r"], color=PAD, zorder=3))
        lab = names[key] if el == "U1" else n
        if el in ("U3", "U5", "U1"):
            ax.text(p["x"], p["y"], lab, ha="center", va="center", fontsize=6.5 if el == "U1" else 7, color="white", zorder=4, fontweight="bold")
    for el in elems:
        ps = [p for k, p in pads.items() if k.rsplit("-", 1)[0] == el]
        cx, cy = sum(p["x"] for p in ps) / len(ps), sum(p["y"] for p in ps) / len(ps)
        ax.text(cx, cy, el, ha="center", va="center", fontsize=12, color=INK, zorder=4, fontweight="bold")
    for key, col, txt, (dx, dy) in marks:
        p = pads[key]
        ax.add_patch(Circle((p["x"], p["y"]), 40 if key.startswith("C6") else 48, fill=False, ec=col, lw=3.5, zorder=6))
        ax.annotate(txt, (p["x"], p["y"]), (p["x"] + dx, p["y"] + dy), fontsize=10.5, color=col, fontweight="bold", zorder=7, ha="center", va="center",
                    arrowprops=dict(arrowstyle="-", color=col, lw=1.8, shrinkB=11), bbox=dict(fc=SURF, ec=col, lw=1.2, boxstyle="round,pad=0.3"))
    ax.set_title(title, loc="left", color=INK, fontsize=11.5)
fig.suptitle("Probe points for the next captures, on the layout seen from the component side (top tracks orange, bottom tracks blue)", x=0.01, ha="left", color=INK, fontsize=11.5)
fig.text(0.01, 0.015, "U1 is drawn as the layout file has it; the Metro Mini's own pin labels are the ones to go by.", color=SEC, fontsize=9.5)
plt.tight_layout(rect=(0, 0.03, 1, 0.95)); plt.savefig(outf, dpi=100, facecolor=SURF)
print("wrote", outf)
