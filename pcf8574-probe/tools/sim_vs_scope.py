"""The joined fast simulation (sim_pulse.py) set against what the DHO814 measured on 2026-11-27.

usage: sim_vs_scope.py         (run from the probe folder, after sim_fit.py)
Writes journal/sim-vs-scope.png and prints a table. Leaves the files in sim/ alone: it runs
ngspice in a temporary folder.

Six coils at 40 mA each, driver switching on in 20 ns, the clamp diodes' reverse recovery (the
simulator's transit time TT, the one value nothing fixes) stepped, each case without and with a
100 nF capacitor directly across the expander's supply pins (1 nH and 20 milliohm in series, assumed).
"""
import os, sys, subprocess, tempfile
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_pulse
from sim_fast import LVAL

HERE = sim_pulse.HERE
F = sim_pulse.F
CAP = "LCx vdd cxa 1n\nRCx cxa cxb 20m\nCx cxb vss 100n\n"

# measured, entries 227 to 231
M_REST, M_LO, M_HI = 4.88, 3.47, (6.2, 6.7)
M_CAP = (4.50, 5.27)
M_GND = 1.5
M_FREQ, M_DUR = 40, 150


def run(tt, cap):
    net = sim_pulse.NETLIST.format(n=6, i0=0.040, tt=tt, tsw=20e-9, IS=F["IS"], N=F["N"], RS=F["RS"], RON=F["RON"], V0=F["V0"], **LVAL)
    if cap: net = net.replace("Cchip vdd vss 100p\n", "Cchip vdd vss 100p\n" + CAP)
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "pulse_from_driver.cir"), "w").write(net)
        r = subprocess.run(["ngspice", "-b", "pulse_from_driver.cir"], cwd=d, capture_output=True, text=True)
        out = os.path.join(d, "pulse_from_driver.txt")
        if not os.path.exists(out): raise SystemExit(r.stdout[-2500:] + r.stderr[-1500:])
        a = np.loadtxt(out)
    return {k: a[:, i] for i, k in enumerate(["t", "rail", "gnd", "supply", "high", "low", "isup", "idiode", "out"])}


def ringing(w):
    """Frequency of the supply's ringing (from its zero crossings about 5 V) and how long it stays beyond 0.2 V."""
    t, s = w["t"], w["supply"] - 5
    big = np.where(np.abs(s) > 0.2)[0]
    if len(big) < 2: return None, 0
    seg = slice(big[0], big[-1] + 1)
    cross = np.where(np.diff(np.sign(s[seg])) != 0)[0]
    f = (len(cross) - 1) / 2 / (t[seg][cross[-1]] - t[seg][cross[0]]) * 1e-6 if len(cross) > 2 else None
    return f, (t[big[-1]] - t[big[0]]) * 1e9


if __name__ == "__main__":
    print("measured: supply %.2f V at rest, %.2f to %.1f-%.1f V, about %d MHz for about %d ns; ground up to %.1f V; with 100 nF %.2f to %.2f V"
          % (M_REST, M_LO, M_HI[0], M_HI[1], M_FREQ, M_DUR, M_GND, M_CAP[0], M_CAP[1]))
    print("reverse recovery | supply across expander | ringing | beyond 0.2 V for | expander ground vs controller | supply with 100 nF | ground with 100 nF")
    keep = {}
    for tt in (0, 10e-9, 20e-9, 30e-9, 40e-9, 100e-9):
        w, c = run(max(tt, 1e-12), False), run(max(tt, 1e-12), True)
        keep[tt] = (w, c)
        f, dur = ringing(w)
        print("  %3.0f ns | %.2f .. %.2f V | %s | %3.0f ns | %+.1f / %+.1f V | %.2f .. %.2f V | %+.1f / %+.1f V"
              % (tt * 1e9, w["supply"].min(), w["supply"].max(), "%.0f MHz" % f if f else "none", dur, w["gnd"].max(), w["gnd"].min(),
                 c["supply"].min(), c["supply"].max(), c["gnd"].max(), c["gnd"].min()))
    SEC, GRID, SURF, INK, BLUE, ORANGE, BAND = "#52514e", "#e1e0d9", "#fcfcfb", "#0b0b0b", "#2a78d6", "#eb6834", "#b9b8b0"
    fig, ax = plt.subplots(2, 2, figsize=(13, 8), facecolor=SURF, sharex=True)
    for col, tt in enumerate((0, 30e-9)):
        w, c = keep[tt]
        name = "no reverse recovery" if tt == 0 else "reverse recovery 30 ns"
        a = ax[0][col]
        a.axhspan(M_LO, M_HI[1], color=BAND, alpha=0.35, lw=0, label="range measured without capacitor (%.2f to %.1f V)" % (M_LO, M_HI[1]))
        a.axhspan(M_CAP[0], M_CAP[1], color=BAND, alpha=0.8, lw=0, label="range measured with 100 nF (%.2f to %.2f V)" % M_CAP)
        a.plot(w["t"] * 1e9, w["supply"] - 5 + M_REST, color=BLUE, lw=2, label="simulated, no capacitor")
        a.plot(c["t"] * 1e9, c["supply"] - 5 + M_REST, color=ORANGE, lw=2, label="simulated, 100 nF across the pins")
        a.set_title("The 5 V across the expander, V: " + name, loc="left", color=INK, fontsize=11)
        a = ax[1][col]
        a.axhspan(-M_GND, M_GND, color=BAND, alpha=0.35, lw=0, label="size measured against the I2C connector's ground (up to %.1f V)" % M_GND)
        a.plot(w["t"] * 1e9, w["gnd"], color=BLUE, lw=2, label="simulated, no capacitor")
        a.plot(c["t"] * 1e9, c["gnd"], color=ORANGE, lw=2, label="simulated, 100 nF across the pins")
        a.set_title("The expander's ground against the controller's, V: " + name, loc="left", color=INK, fontsize=11)
        a.set_xlabel("nanoseconds (the driver starts to switch on at 20)", color=SEC)
    for a in ax.flat:
        a.set_facecolor(SURF); a.grid(color=GRID, lw=0.8); a.tick_params(colors=SEC, length=0); [sp.set_visible(False) for sp in a.spines.values()]
        a.legend(fontsize=8.5, frameon=False); a.set_xlim(0, 300)
    fig.suptitle("Simulation of entry 208 (six coils at 40 mA) against the DHO814's readings; simulated supply shifted to the measured 4.88 V at rest", x=0.01, ha="left", color=INK, fontsize=11.5)
    plt.tight_layout(rect=(0, 0, 1, 0.95)); plt.savefig(os.path.join(HERE, "journal", "sim-vs-scope.png"), dpi=95, facecolor=SURF)
