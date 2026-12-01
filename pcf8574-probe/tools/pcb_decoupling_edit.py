"""Draw a suggested layout edit: a 100 nF capacitor at U3 pin 16, on the revision G layout.

usage: pcb_decoupling_edit.py <file.pcb> <out.png>      (the layout from ayab-hardware, branch interface-910-fix)

Tracks coloured by net (5 V red, ground green, others grey), top layer left, bottom layer right.
The suggested additions are drawn in black outline: the capacitor's two pads (0603, as C2), a 5 V
stub to pin 16, a ground stub to the via beside U5 pin 9, and, optional, a via on pin 8's track with a
bottom-layer track to the ground track under U3. Prints the supply loop's length for each case.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pcb_nets import load
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle

lines, pads, vias, netof, _ = load(sys.argv[1]); out = sys.argv[2]
par = {}
def f(a):
    while par.setdefault(a, a) != a: par[a] = par[par[a]]; a = par[a]
    return a
def u(a, b): par[f(a)] = f(b)
def dseg(px, py, x1, y1, x2, y2):
    L2 = (x2 - x1) ** 2 + (y2 - y1) ** 2
    t = 0 if L2 == 0 else max(0, min(1, ((px - x1) * (x2 - x1) + (py - y1) * (y2 - y1)) / L2))
    return math.hypot(px - x1 - t * (x2 - x1), py - y1 - t * (y2 - y1))
def segseg(a, b): return min(dseg(a[0], a[1], *b), dseg(a[2], a[3], *b), dseg(b[0], b[1], *a), dseg(b[2], b[3], *a))
L = [(l, (x1, y1, x2, y2), w) for l, x1, y1, x2, y2, w, _ in lines]
for i, (l, s, w) in enumerate(L):
    for j in range(i):
        if L[j][0] == l and segseg(s, L[j][1]) < (w + L[j][2]) / 2 - 1: u(("L", i), ("L", j))
    for k, p in pads.items():
        if "seg" in p:
            if l == 1 and segseg(s, p["seg"]) < (w + p["th"]) / 2 - 1: u(("L", i), ("P", k))
        elif dseg(p["x"], p["y"], *s) < p["r"] + w / 2 - 1: u(("L", i), ("P", k))
    for vi, (vx, vy, vr, _) in enumerate(vias):
        if dseg(vx, vy, *s) < vr + w / 2 - 1: u(("L", i), ("V", vi))
net = {}
for k in pads:
    if k in netof: net.setdefault(f(("P", k)), set()).add(netof[k])
nn = lambda it: "/".join(sorted(net.get(f(it), set()))) or "?"
COL = {"5V": "#d62728", "GND": "#2ca02c"}
col = lambda n: COL.get(n, "#b5b5b5")

# the suggestion, in mil
CAP = (4445, 760)                     # 0603 centre, horizontal; pads at +-33.5 mil, 39 mil square (as C2)
padL, padR = (CAP[0] - 33.5, CAP[1]), (CAP[0] + 33.5, CAP[1])
ADD_TOP = [((4355, 722), (padL[0] - 6, padL[1] - 12), "5V"),      # pin 16's pad end to the capacitor
           ((padR[0], padR[1] - 18), (4480, 700), "GND")]           # capacitor to the via beside U5 pin 9
NEWVIA = (4005, 440)                                                # on pin 8's existing ground track
ADD_BOT = [((4005, 440), (4250, 685), "GND")]                       # to the existing ground track under U3

# loop lengths (mil): 5 V side + ground side
mm = lambda m: m * 0.0254
pin8_to_V23_now = 136 + 163 + 55 + 71 + 535          # pin 8 -> C6 ground via -> bottom track -> via by U5 pin 9
pin8_to_V23_via = math.hypot(245, 245) + (4475 - 4250) + 30
cases = [("as built: C6, 5 V the long way", 76 / 0.0254, 10 / 0.0254),
         ("bench wire (2026-12-01)", 16 / 0.0254, 10 / 0.0254),
         ("U2 as built", 39 / 0.0254, 8 / 0.0254),
         ("suggested: 100 nF at pin 16", math.hypot(45, 26) + 20, 50 + pin8_to_V23_now),
         ("suggested, with the pin 8 via", math.hypot(45, 26) + 20, 50 + pin8_to_V23_via)]
for n, a, b in cases: print("%-34s 5 V %4.0f mm + ground %4.0f mm = %4.0f mm" % (n, mm(a), mm(b), mm(a + b)))

box = (3600, 4760, 120, 960)
fig, axs = plt.subplots(1, 2, figsize=(16, 6.6), facecolor="white")
for ax, layer in zip(axs, (1, 2)):
    ax.set_aspect("equal"); ax.set_xlim(box[0], box[1]); ax.set_ylim(box[3], box[2]); ax.set_xticks([]); ax.set_yticks([])
    sc = ax.get_window_extent().width / (box[1] - box[0]) * 72 / fig.dpi
    for i, (l, s, w) in enumerate(L):
        if l != layer: ax.plot(s[0::2], s[1::2], color="#efefef", lw=max(w * sc, .5), solid_capstyle="round", zorder=0); continue
        ax.plot(s[0::2], s[1::2], color=col(nn(("L", i))), lw=max(w * sc, .6), solid_capstyle="round", zorder=2)
    for k, p in pads.items():
        if "seg" not in p: continue
        el, pn = k.rsplit("-", 1)
        ax.plot(p["seg"][0::2], p["seg"][1::2], color=col(netof.get(k)), lw=p["th"] * sc, solid_capstyle="butt", zorder=3, alpha=1 if layer == 1 else .3)
        if el in ("U3", "U5") and box[0] < p["seg"][0] < box[1]:
            ax.text((p["seg"][0] + p["seg"][2]) / 2, (p["seg"][1] + p["seg"][3]) / 2, pn, fontsize=6.5, ha="center", va="center", zorder=4)
    for vi, (vx, vy, vr, _) in enumerate(vias):
        ax.add_patch(Circle((vx, vy), vr, fc="white", ec=col(nn(("V", vi))), lw=2, zorder=5))
    for el in ("U3", "U5", "C6", "RN3", "RN4"):
        ps = [p["seg"] for k, p in pads.items() if k.rsplit("-", 1)[0] == el and "seg" in p]
        cx = sum((s[0] + s[2]) / 2 for s in ps) / len(ps); cy = sum((s[1] + s[3]) / 2 for s in ps) / len(ps)
        ax.text(cx + (0 if el != "U5" else -60), cy, el, fontsize=12, fontweight="bold", ha="center", va="center", zorder=6)
    if layer == 1:
        for (a, b, n) in ADD_TOP: ax.plot([a[0], b[0]], [a[1], b[1]], color=col(n), lw=15 * sc, zorder=7, solid_capstyle="round")
        for (a, b, n) in ADD_TOP: ax.plot([a[0], b[0]], [a[1], b[1]], color="k", lw=1, ls="--", zorder=8)
        for c, n in ((padL, "5V"), (padR, "GND")):
            ax.add_patch(Rectangle((c[0] - 20, c[1] - 20), 40, 40, fc=col(n), ec="k", lw=2, zorder=9))
        ax.annotate("new 100 nF 0603\n(same part as C2)", (CAP[0], CAP[1] + 20), (CAP[0] + 40, CAP[1] + 150), fontsize=10, fontweight="bold",
                    ha="center", arrowprops=dict(arrowstyle="-", lw=1.4), bbox=dict(fc="white", ec="k", boxstyle="round,pad=.3"), zorder=10)
        ax.annotate("optional new via\non pin 8's track", NEWVIA, (NEWVIA[0] - 230, NEWVIA[1] + 200), fontsize=9.5, ha="center",
                    arrowprops=dict(arrowstyle="-", lw=1.2), bbox=dict(fc="white", ec="k", boxstyle="round,pad=.3"), zorder=10)
    else:
        for (a, b, n) in ADD_BOT: ax.plot([a[0], b[0]], [a[1], b[1]], color=col(n), lw=25 * sc, zorder=7, solid_capstyle="round", alpha=.8)
        for (a, b, n) in ADD_BOT: ax.plot([a[0], b[0]], [a[1], b[1]], color="k", lw=1, ls="--", zorder=8)
        ax.annotate("optional: pin 8 straight to the\nground track under U3", ((NEWVIA[0] + 4250) / 2, (NEWVIA[1] + 685) / 2), (3830, 860), fontsize=9.5, ha="center",
                    arrowprops=dict(arrowstyle="-", lw=1.2), bbox=dict(fc="white", ec="k", boxstyle="round,pad=.3"), zorder=10)
    ax.add_patch(Circle(NEWVIA, 23, fc="white", ec="k", lw=2, ls="--", zorder=9))
    ax.set_title(("Top" if layer == 1 else "Bottom") + " layer. 5 V red, ground green, others grey; additions outlined in black, dashed", fontsize=10, loc="left")
fig.suptitle("Suggested edit, revision G: a 100 nF capacitor right at U3 pin 16, grounded at the via beside U5 pin 9 (C6 stays)", x=.01, ha="left", fontsize=12)
plt.tight_layout(rect=(0, 0, 1, .95)); plt.savefig(out, dpi=95, facecolor="white"); print("wrote", out)
