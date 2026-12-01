"""Before and after pictures of a layout change, from gEDA pcb's own PNG export (true track widths).

usage: pcb_png_compare.py <dir> <before> <after> <out.png>

<dir> holds <name>_top.png and <name>_bottom.png for each name, exported by pcb 4.2.2 in the
ayab-geda Docker image at 1000 dpi (one pixel per mil) from copies of the board file with the other
copper layer's tracks removed (pcb 4.2.2's PNG export has no layer selection). Draws the area around
U3, bottom copper faded blue under top copper orange, pads and pins grey, with the change marked.
"""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

d, before, after, outf = sys.argv[1:5]
BOX = (3600, 4800, 0, 960)            # x0, x1, y0, y1 in mil
SURF, INK, SEC = "#fcfcfb", "#0b0b0b", "#52514e"
TOPC, BOTC, PADC, NEW, OLD = (0.92, 0.60, 0.42), (0.62, 0.75, 0.91), (0.55, 0.55, 0.52), "#c0392b", "#7a3fb0"

def layer(name, which):
    im = np.asarray(Image.open("%s/%s_%s.png" % (d, name, which)).convert("RGB")).astype(int)
    im = im[BOX[2]:BOX[3], BOX[0]:BOX[1]]
    ink = (im.sum(axis=2) < 740)                       # anything not white
    # pcb draws top copper dark red, bottom copper blue; pads and pins come out in a third colour
    red = (im[..., 0] > im[..., 2] + 40)
    blue = (im[..., 2] > im[..., 0] + 40)
    return ink, red, blue

def composite(name):
    tink, tred, _ = layer(name, "top")
    bink, _, bblue = layer(name, "bottom")
    img = np.ones(tink.shape + (3,)) * np.array([252, 252, 251]) / 255
    img[bblue] = BOTC
    img[tred] = TOPC
    pads = tink & ~tred & bink & ~bblue                # in both exports and neither copper colour: pads, pins, vias
    img[pads] = PADC
    return img

fig, axes = plt.subplots(1, 2, figsize=(16, 7.4), facecolor=SURF)
for ax, name, title in ((axes[0], before, "Today (revision G)"), (axes[1], after, "Proposed: C6 moved to U3 pin 16")):
    ax.imshow(composite(name), extent=(BOX[0], BOX[1], BOX[3], BOX[2]), interpolation="nearest")
    ax.set_xticks([]); ax.set_yticks([]); [sp.set_color("#e1e0d9") for sp in ax.spines.values()]
    ax.set_title(title, loc="left", color=INK, fontsize=12)
    for t, (x, y) in (("U3", (4180, 510)), ("U5", (4740, 500))): ax.text(x, y, t, fontsize=13, fontweight="bold", color=INK, ha="center", va="center")
    ax.text(4005, 260, "8", fontsize=9, color=INK, ha="center"); ax.text(4355, 790, "16", fontsize=9, color=INK, ha="center")
a = axes[0]
a.annotate("C6", (3825, 475), (3700, 600), fontsize=11, color=OLD, fontweight="bold", ha="center", arrowprops=dict(arrowstyle="-", color=OLD))
a.annotate("5 V reaches pin 16 the long way:\nup to the bus, right past U5,\nback down to pin 1, then pin 16", (4420, 470), (4250, 880), fontsize=9.5, color=OLD, ha="center",
           arrowprops=dict(arrowstyle="-", color=OLD), bbox=dict(fc=SURF, ec=OLD, lw=1, boxstyle="round,pad=0.3"))
b = axes[1]
b.annotate("C6 (moved), 5 V pad left", (4460, 800), (4620, 905), fontsize=10, color=NEW, fontweight="bold", ha="center",
           arrowprops=dict(arrowstyle="-", color=NEW), bbox=dict(fc=SURF, ec=NEW, lw=1, boxstyle="round,pad=0.3"))
b.annotate("pin 16: straight south, then 45° into C6", (4365, 760), (4130, 890), fontsize=10, color=NEW, ha="center",
           arrowprops=dict(arrowstyle="-", color=NEW), bbox=dict(fc=SURF, ec=NEW, lw=1, boxstyle="round,pad=0.3"))
b.annotate("C6 ground to the via at U5 pin 9:\nup, then 45°", (4515, 760), (4650, 600), fontsize=10, color=NEW, ha="center",
           arrowprops=dict(arrowstyle="-", color=NEW), bbox=dict(fc=SURF, ec=NEW, lw=1, boxstyle="round,pad=0.3"))
b.annotate("removed: C6's old pads and stubs", (3825, 500), (3720, 800), fontsize=10, color=NEW, ha="center",
           arrowprops=dict(arrowstyle="-", color=NEW), bbox=dict(fc=SURF, ec=NEW, lw=1, boxstyle="round,pad=0.3"))
b.annotate("removed: the 15 mil track from this\nvia down to RN4 (RN4 now fed\nthrough C6's 5 V pad)", (4420, 640), (4120, 600), fontsize=9.5, color=NEW, ha="center",
           arrowprops=dict(arrowstyle="-", color=NEW), bbox=dict(fc=SURF, ec=NEW, lw=1, boxstyle="round,pad=0.3"))
fig.text(0.01, 0.015, "Copper as exported by gEDA pcb 4.2.2 (ayab-geda Docker image), true widths; top copper orange, bottom blue, pads/pins/vias grey; component side. "
         "DRC clean before and after; all 72 nets unchanged.", color=SEC, fontsize=9.5)
plt.tight_layout(rect=(0, 0.03, 1, 1)); plt.savefig(outf, dpi=100, facecolor=SURF)
print("wrote", outf)
