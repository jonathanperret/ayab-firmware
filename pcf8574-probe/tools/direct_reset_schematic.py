"""Draw the circuits proposed for provoking the expander's reset directly (journal entries 219-221).

usage: direct_reset_schematic.py [out.png]      (default: journal/direct-reset-circuits.png)

Four panels: the short supply dip (after cutting U3's 5 V feed), the slow supply dip (controller
taken off the board), the injection into a port pin, and the injection into a bus pin.
Component values are the proposals of the journal, not tested ones. Needs matplotlib.
"""

import os, sys
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "journal", "direct-reset-circuits.png")

INK, SEC, SURF, RED, BLUE, FILL = "#0b0b0b", "#52514e", "#fcfcfb", "#d21f3c", "#1f6fd2", "#eeede8"


def wire(ax, *pts, color=INK):
    """A wire through the given (x, y) points."""
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, lw=1.6, solid_capstyle="round", zorder=2)


def dot(ax, x, y):
    """A junction of wires."""
    ax.plot(x, y, "o", ms=5, color=INK, zorder=4)


def label(ax, x, y, s, size=9, color=INK, ha="center", va="center", weight="normal"):
    ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, weight=weight, zorder=6)


def res_h(ax, x1, x2, y, name, value, color=INK):
    """A resistor (box) in a horizontal wire from x1 to x2, named above and valued below."""
    xm = (x1 + x2) / 2
    wire(ax, (x1, y), (xm - 5, y), color=color)
    wire(ax, (xm + 5, y), (x2, y), color=color)
    ax.add_patch(Rectangle((xm - 5, y - 1.8), 10, 3.6, fc=SURF, ec=color, lw=1.6, zorder=3))
    label(ax, xm, y + 3.6, name, color=color)
    label(ax, xm, y - 3.8, value, color=color)


def res_v(ax, x, y1, y2, name, value):
    """A resistor in a vertical wire from y1 to y2, named and valued to its right."""
    ym = (y1 + y2) / 2
    wire(ax, (x, y1), (x, ym - 4))
    wire(ax, (x, ym + 4), (x, y2))
    ax.add_patch(Rectangle((x - 1.5, ym - 4), 3, 8, fc=SURF, ec=INK, lw=1.6, zorder=3))
    label(ax, x + 2.6, ym + 1.4, name, ha="left")
    label(ax, x + 2.6, ym - 1.8, value, ha="left")


def cap_h(ax, x1, x2, y, name, value, color=INK):
    """A capacitor in a horizontal wire from x1 to x2."""
    xm = (x1 + x2) / 2
    wire(ax, (x1, y), (xm - 0.8, y), color=color)
    wire(ax, (xm + 0.8, y), (x2, y), color=color)
    for dx in (-0.8, 0.8):
        ax.plot([xm + dx, xm + dx], [y - 3, y + 3], color=color, lw=2.4, zorder=3)
    label(ax, xm, y + 4.6, name, color=color)
    label(ax, xm, y - 4.8, value, color=color)


def cap_v(ax, x, y1, y2, name, value):
    """A capacitor in a vertical wire from y1 (top) to y2 (bottom)."""
    ym = (y1 + y2) / 2
    wire(ax, (x, y1), (x, ym + 0.8))
    wire(ax, (x, ym - 0.8), (x, y2))
    for dy in (-0.8, 0.8):
        ax.plot([x - 3, x + 3], [ym + dy, ym + dy], color=INK, lw=2.4, zorder=3)
    label(ax, x + 4, ym + 1.4, name, ha="left")
    label(ax, x + 4, ym - 1.8, value, ha="left")


def gnd(ax, x, y):
    """A ground symbol hanging from (x, y)."""
    wire(ax, (x, y), (x, y - 2))
    for k, half in enumerate((3, 2, 1)):
        ax.plot([x - half, x + half], [y - 2 - k * 1.1, y - 2 - k * 1.1], color=INK, lw=1.6, zorder=3)


def rail(ax, x, y, s="5 V"):
    """A supply symbol above (x, y)."""
    wire(ax, (x, y), (x, y + 2))
    ax.plot([x - 3, x + 3], [y + 2, y + 2], color=INK, lw=1.6, zorder=3)
    label(ax, x, y + 4, s)


def box(ax, x, y, w, h, title, sub=""):
    """A chip or a group of parts, with its name inside at the top."""
    ax.add_patch(Rectangle((x, y), w, h, fc=FILL, ec=INK, lw=1.6, zorder=1))
    label(ax, x + w / 2, y + h - 3, title, weight="bold")
    if sub:
        label(ax, x + w / 2, y + h - 6.5, sub, size=8, color=SEC)


def pin(ax, x, y, s, side="left"):
    """The name of a pin, written just inside a box edge at (x, y)."""
    label(ax, x + (1.2 if side == "left" else -1.2), y, s, size=8.5, ha="left" if side == "left" else "right")


def edge(ax, x, y, s):
    """A note about what the controller pin does, in blue."""
    label(ax, x, y, s, size=8.5, color=BLUE, ha="left")


def notes(ax, lines):
    """The explanatory lines under a circuit."""
    for k, s in enumerate(lines):
        label(ax, 1, -3 - 4.2 * k, s, size=9, color=SEC, ha="left")


fig, axes = plt.subplots(2, 2, figsize=(15, 12.5), facecolor=SURF)
for ax in axes.flat:
    ax.set_xlim(0, 100)
    ax.set_ylim(-22, 62)
    ax.set_aspect("equal")
    ax.axis("off")

# ---- A: short dip of the supply pin ----------------------------------------------------------
ax = axes[0][0]
ax.set_title("A. Short dip of U3's supply pin (after the cut of entry 221)", loc="left", fontsize=12, color=INK)
rail(ax, 6, 46, "board 5 V")
wire(ax, (6, 46), (6, 44), (12, 44))
res_h(ax, 12, 32, 44, "R1", "1 kΩ")
ax.plot([8.5, 11.5], [36.5, 33.5], color=RED, lw=2.2)
ax.plot([8.5, 11.5], [33.5, 36.5], color=RED, lw=2.2)
label(ax, 13, 35, "track cut; R1 bridges it", color=RED, ha="left", size=8.5)
wire(ax, (32, 44), (64, 44))
dot(ax, 40, 44)
box(ax, 64, 14, 30, 42, "U3", "expander 0x21")
pin(ax, 64, 44, "16  supply")
dot(ax, 52, 44)
wire(ax, (52, 44), (52, 36), (64, 36))
pin(ax, 64, 36, "1  address A0")
dot(ax, 46, 44)
wire(ax, (46, 44), (46, 52))
label(ax, 46, 54, "RN4: pull-ups of pins 9-12", size=8.5, color=SEC)
pin(ax, 64, 20, "8  ground")
wire(ax, (64, 20), (58, 20))
gnd(ax, 58, 20)
# The controller pin and the two alternative couplings.
box(ax, 0, 6, 14, 22, "controller")
pin(ax, 14, 14, "pin D", side="right")
wire(ax, (14, 14), (20, 14))
dot(ax, 20, 14)
wire(ax, (20, 14), (20, 24))
res_h(ax, 20, 40, 24, "R2", "220 Ω")
wire(ax, (20, 14), (20, 6))
cap_h(ax, 20, 40, 6, "or C", "22 pF to 1 nF")
wire(ax, (40, 6), (40, 44))
dot(ax, 40, 24)
edge(ax, 0, 31, "pin D: idle high,\nlow for the dip")
notes(
    ax,
    [
        "With R2: pin D low pulls the supply pin down for as long as it stays low; width set by the firmware",
        "in steps of 62.5 ns. Depth: 0.9 V while outputs 4-7 hold low, but once they let go, RN3 (on the",
        "board's 5 V, not drawn) feeds the supply pin through those pins: about 2.4 V. Lower R2 for deeper.",
        "With C in place of R2: for dips shorter than 62.5 ns. A falling edge pulls the pin down, it recovers",
        "in about R1 x C. Depth depends on the chip's own capacitance: to be read on the scope.",
        "Write F0 first (pins 9-12 high, 4-7 low); FF read back afterwards means a reset.",
        "Read the real depth on the supply pin with the scope.",
    ],
)

# ---- A': slow dip of the whole rail -----------------------------------------------------------
ax = axes[0][1]
ax.set_title("A'. Slow dip of the whole 5 V rail (controller off the board, no cut)", loc="left", fontsize=12, color=INK)
box(ax, 0, 4, 18, 52, "controller", "on a breadboard")
for y, s in ((44, "5 V"), (31, "pin D"), (20, "SDA"), (14, "SCL"), (8, "GND")):
    pin(ax, 18, y, s, side="right")
res_h(ax, 18, 40, 44, "R1", "see note")
res_h(ax, 18, 40, 31, "R2", "220 Ω")
wire(ax, (40, 31), (40, 44), (70, 44))
dot(ax, 40, 44)
dot(ax, 50, 44)
cap_v(ax, 50, 44, 30, "C1, C2, C5, C6", "1.3 µF in all")
gnd(ax, 50, 30)
box(ax, 70, 4, 30, 52, "interface board", "controller socket empty")
pin(ax, 70, 44, "5 V rail")
label(ax, 71.2, 39, "(U2, U3, all the\npull-ups, LEDs)", size=8, color=SEC, ha="left")
wire(ax, (18, 20), (70, 20))
pin(ax, 70, 20, "SDA")
wire(ax, (18, 14), (70, 14))
pin(ax, 70, 14, "SCL")
wire(ax, (18, 8), (70, 8))
pin(ax, 70, 8, "GND")
edge(ax, 0, 59, "pin D: idle high, low for the dip")
notes(
    ax,
    [
        "Pin D low pulls the whole rail down; the 1.3 µF makes it slow (0.1 ms or more), so this cannot",
        "make the short dips of A. It gives the depth at which each expander resets, 0x20 and 0x21 side by side.",
        "R1 has to be chosen once the rail's current is measured (LEDs are on it): small enough to hold",
        "about 5 V at rest, large enough for pin D (20 mA) to pull the rail down through R2.",
    ],
)

# ---- B: injection into a port pin ------------------------------------------------------------
ax = axes[1][0]
ax.set_title("B. Push a port pin beyond the supply (board as built)", loc="left", fontsize=12, color=INK)
box(ax, 0, 22, 14, 22, "controller")
pin(ax, 14, 30, "pin D", side="right")
res_h(ax, 14, 32, 30, "R", "270 Ω", color=BLUE)
cap_h(ax, 32, 46, 30, "C", "1 to 100 nF", color=BLUE)
wire(ax, (46, 30), (64, 30))
dot(ax, 52, 30)
res_v(ax, 52, 30, 50, "RN4", "1 kΩ")
rail(ax, 52, 50)
box(ax, 64, 20, 30, 36, "U3", "expander 0x21")
pin(ax, 64, 30, "12  port P7")
dot(ax, 58, 30)
wire(ax, (58, 30), (58, 10), (64, 10))
box(ax, 64, 0, 30, 16, "U5 driver")
pin(ax, 64, 10, "8  input")
label(ax, 79, 4, "(its output has no coil)", size=8, color=SEC)
label(ax, 38, 21, "added parts in blue, on the\nwire soldered to pin 12", size=8.5, color=BLUE)
edge(ax, 1, 18, "one edge per trial")
notes(
    ax,
    [
        "P7 written low, falling edge on pin D: the pin is pulled below ground.",
        "P7 written high, rising edge on pin D: the pin is pushed above 5 V.",
        "R keeps the current to about 15 mA; C sets how long it lasts (about R x C: 0.3 to 30 µs).",
        "My estimate, not measured: with P7 low the output transistor is on and holds the pin to about",
        "half a volt below ground, so the push above 5 V is the stronger of the two.",
    ],
)

# ---- C: injection into a bus pin -------------------------------------------------------------
ax = axes[1][1]
ax.set_title("C. The same on a bus pin (board as built)", loc="left", fontsize=12, color=INK)
box(ax, 0, 14, 14, 36, "controller")
pin(ax, 14, 40, "SDA", side="right")
pin(ax, 14, 22, "pin D", side="right")
wire(ax, (14, 40), (64, 40))
dot(ax, 50, 40)
res_v(ax, 50, 40, 54, "R7", "5 kΩ")
rail(ax, 50, 54)
res_h(ax, 14, 28, 22, "R", "270 Ω", color=BLUE)
cap_h(ax, 28, 40, 22, "C", "1 to 100 nF", color=BLUE)
wire(ax, (40, 22), (40, 40), color=BLUE)
dot(ax, 40, 40)
box(ax, 64, 20, 30, 36, "U3", "expander 0x21")
pin(ax, 64, 40, "15  SDA")
label(ax, 79, 26, "(U2's SDA is on\nthe same line)", size=8, color=SEC)
edge(ax, 1, 10, "one edge per trial")
notes(
    ax,
    [
        "Line idle high, rising edge on pin D: SDA is pushed above 5 V.",
        "Line held low by the controller during a transfer, falling edge: SDA is pulled below ground.",
        "Same circuit for SCL (U3 pin 14, pull-up R8).",
        "The least clean of the three: the controller's own pin and U2 sit on the same line and take part",
        "of the current.",
    ],
)

fig.suptitle("Provoking the expander's reset directly: proposed circuits (9 V off, no coils needed)", x=0.01, ha="left", fontsize=14, color=INK)
plt.tight_layout(rect=(0, 0, 1, 0.96))
plt.savefig(OUT, dpi=110, facecolor=SURF)
print("wrote", OUT)
