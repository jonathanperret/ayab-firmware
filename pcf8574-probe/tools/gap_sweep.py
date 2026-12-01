"""Supply swing across U3 against the gap before the switch-on, with the reset count at each gap.

usage: gap_sweep.py <name> <pattern hex> <gap us> [<gap us> ...]

For each gap: restarts the controller (edgetest firmware), sends "t 21 <pattern> 00 10 <gap>
5000 300 30" (mode 10: bit-banged switch-off, wait, bit-banged switch-on, D12 falling at the
switch-on), takes one capture with scope_shot.py while the trials run (channel 1 at 1 V/div
about 5 V), and waits for the firmware's count. Swing = highest minus lowest of channel 1 from
600 to 1000 ns after D12's edge. NOSCOPE=1: reset counts only, no capture. Writes captures/<name>.json; deletes the captures.
"""
import json, os, subprocess, sys, threading, time
import numpy as np, serial

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name, pat, gaps = sys.argv[1], sys.argv[2], [int(g) for g in sys.argv[3:]]
port = sorted(p for p in os.listdir("/dev") if p.startswith("cu.usbserial"))[0]
rows = []
NOSCOPE = os.environ.get("NOSCOPE") == "1"   # reset counts only, no capture (no probes on the board)
for g in gaps:
    p = serial.Serial("/dev/" + port, 115200, timeout=0.5)
    t = time.time()
    while time.time() - t < 4 and not p.readline().startswith(b"READY"): pass
    p.write(("t 21 %s 00 10 %d 5000 300 30\n" % (pat, g)).encode())
    reply = []
    def wait():
        t = time.time()
        while time.time() - t < 40:
            l = p.readline().decode(errors="replace").strip()
            if l.startswith(("OK", "ERR")): reply.append(l); return
    th = threading.Thread(target=wait); th.start()
    time.sleep(0.5)
    cap = "%s-%d" % (name, g)
    if NOSCOPE:
        th.join(); p.close()
        resets = int(reply[0].split()[3]) if reply else None
        rows.append({"gap_us": g, "resets_of_300": resets, "reply": reply[0] if reply else None})
        print("gap %5d us: resets %s/300 (no capture)" % (g, resets), flush=True)
        continue
    subprocess.run([sys.executable, os.path.join(HERE, "tools", "scope_shot.py"), cap, "fall", "1", "2e-7", "5"], check=True, capture_output=True)
    th.join(); p.close()
    z = np.load(os.path.join(HERE, "captures", cap + ".npz")); v = z["ch1"].astype(float)
    tt = float(z["t0"]) + np.arange(len(v)) * float(z["dt"]); w = v[(tt > 0.6e-6) & (tt < 1.0e-6)]
    resets = int(reply[0].split()[3]) if reply else None
    rows.append({"gap_us": g, "resets_of_300": resets, "low": float(w.min()), "high": float(w.max()), "reply": reply[0] if reply else None})
    print("gap %5d us: resets %s/300 | supply %.2f to %.2f V, swing %.2f V" % (g, resets, w.min(), w.max(), w.max() - w.min()), flush=True)
    os.remove(os.path.join(HERE, "captures", cap + ".npz")); os.remove(os.path.join(HERE, "journal", cap + ".png"))
json.dump(rows, open(os.path.join(HERE, "captures", name + ".json"), "w"), indent=1)
# restart once more so that the automatic loop runs again
p = serial.Serial("/dev/" + port, 115200, timeout=0.5); time.sleep(2); p.close()
