"""Size of the switch-on burst against the coils' supply voltage.

usage: sweep_9v.py <name> <volts> [<volts> ...]     (0 means the supply's output off)

For each voltage: sets the bench supply through the Pi (tools/psu), waits 2 s, then takes one
capture on each edge of D12 with scope_shot.py (channel 1 at 2 V/div about 0 V, 200 ns/div).
The burst's size is the spread (highest minus lowest) of channel 1 from 600 to 1000 ns after
D12's edge, and its peak the largest departure from the median of the 2 us before D12's edge,
which removes any slow drift such as 50 Hz hum. Prints a table and writes it to
captures/<name>.json; the supply is set back to 9 V, output on, at the end.
"""
import json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(HERE, "tools")
name, volts = sys.argv[1], [float(v) for v in sys.argv[2:]]

def psu(*a):
    return subprocess.run([os.path.join(T, "psu")] + list(a), capture_output=True, text=True).stdout.strip().splitlines()[-1]

rows = []
try:
    for v in volts:
        st = psu("off") if v == 0 else (psu("set", "%g" % v, "1.2"), psu("on"))[-1]
        subprocess.run(["sleep", "2"])
        st = psu("status")
        row = {"set": v, "supply": st}
        for edge in ("fall", "rise"):
            cap = "%s-%g-%s" % (name, v, edge)
            subprocess.run([sys.executable, os.path.join(T, "scope_shot.py"), cap, edge, "2", "2e-7", "0"], check=True, capture_output=True)
            z = np.load(os.path.join(HERE, "captures", cap + ".npz"))
            x = z["ch1"].astype(float); t = float(z["t0"]) + np.arange(len(x)) * float(z["dt"])
            base = np.median(x[(t > -2e-6) & (t < 0)])
            w = x[(t > 0.6e-6) & (t < 1.0e-6)]
            row[edge] = {"spread": float(w.max() - w.min()), "peak": float(np.max(np.abs(w - base)))}
            os.remove(os.path.join(HERE, "journal", cap + ".png"))
        rows.append(row)
        print("%5.1f V | with coil current: spread %.2f V, peak %.2f V | from rest: spread %.2f V, peak %.2f V | %s"
              % (v, row["fall"]["spread"], row["fall"]["peak"], row["rise"]["spread"], row["rise"]["peak"], st), flush=True)
finally:
    print("supply back:", psu("set", "9", "1.2"), "/", psu("on"))
    json.dump(rows, open(os.path.join(HERE, "captures", name + ".json"), "w"), indent=1)
