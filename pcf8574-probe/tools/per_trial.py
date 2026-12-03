"""Single trials on the edge of resetting: does the supply's peak tell which trials reset?

usage: per_trial.py <name> <pattern hex> <gap us> <captures>

Restarts the controller, starts "t 21 <pattern> 00 10 <gap> 5000 20000 30" (mode 10), then takes
<captures> single captures with scope_shot.py (CH3=1, 100k samples), each triggered on D12
falling. For each: the supply's highest and lowest from 600 to 1000 ns after D12's edge, and
whether pin 12 (channel 3) is high 5 to 20 us after it, i.e. whether that trial reset.
Writes captures/<name>.json; deletes the captures. Stops the trials at the end.
"""
import json, os, subprocess, sys, time
import numpy as np, serial

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name, pat, gap, n = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
port = "/dev/" + sorted(p for p in os.listdir("/dev") if p.startswith("cu.usbserial"))[0]
p = serial.Serial(port, 115200, timeout=0.5)
t = time.time()
while time.time() - t < 4 and not p.readline().startswith(b"READY"): pass
p.write(("t 21 %s 00 10 %d 5000 20000 30\n" % (pat, gap)).encode())
time.sleep(0.5)
rows = []
env = dict(os.environ, CH3="1")   # MDEP=100k gave wrong samples and errors, then a scope crash (2026-11-30)
for k in range(n):
    cap = "%s-%02d" % (name, k)
    subprocess.run([sys.executable, os.path.join(HERE, "tools", "scope_shot.py"), cap, "fall", "1", "2e-7", "5"], check=True, capture_output=True, env=env)
    z = np.load(os.path.join(HERE, "captures", cap + ".npz"))
    v1, v3 = z["ch1"].astype(float), z["ch3"].astype(float); tt = float(z["t0"]) + np.arange(len(v1)) * float(z["dt"])
    w = (tt > 0.6e-6) & (tt < 1.0e-6); after = np.median(v3[(tt > 5e-6) & (tt < 20e-6)])
    rest = np.median(v1[(tt > -3e-6) & (tt < 0)])
    if not 4.5 < rest < 5.2:
        raise SystemExit("channel 1 rests at %.2f V, not at the supply: stopping" % rest)
    rows.append({"high": float(v1[w].max()), "low": float(v1[w].min()), "pin12_after": float(after), "reset": bool(after > 2.0), "time": time.strftime("%H:%M:%S")})
    print("%2d %s  supply %.2f to %.2f V  pin 12 after %.2f V  %s" % (k, rows[-1]["time"], v1[w].min(), v1[w].max(), after, "RESET" if after > 2 else "-"), flush=True)
    os.remove(os.path.join(HERE, "captures", cap + ".npz")); os.remove(os.path.join(HERE, "journal", cap + ".png"))
p.close()
p = serial.Serial(port, 115200, timeout=0.5); time.sleep(2); p.close()   # restart: stops the trials, automatic loop again
json.dump(rows, open(os.path.join(HERE, "captures", name + ".json"), "w"), indent=1)
