"""Many consecutive trials in one go, with the DHO814's waveform recording.

usage: rec_trials.py <name> <pattern hex> <gap us> <frames>

Restarts the controller and starts "t 21 <pattern> 00 10 <gap> 5000 20000 30" (mode 10). Sets
the scope as scope_shot.py does (channel 1 supply about 5 V at 1 V/div, channel 2 D12, channel 3
pin 12), 200 ns/div with the trigger one division from the left (the screen covers -0.2 to
+1.8 us), trigger on D12 falling; switches waveform recording on for <frames> frames, starts
it and waits for it to finish. Then for each frame: makes it the current frame and reads
channels 1 and 3 as the screen shows them (:WAV:MODE NORM). The supply's highest and lowest
from 0.6 to 1.0 us, and pin 12 from 1.2 to 1.8 us (above 2 V: that trial reset). Stops at the
first error the scope reports. Writes captures/<name>.json; restarts the controller at the end.
"""
import json, os, struct, sys, time
import numpy as np, serial

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dho import Scope

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name, pat, gap, n = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
port = "/dev/" + sorted(p for p in os.listdir("/dev") if p.startswith("cu.usbserial"))[0]

def check(s, what):
    e = s.query(":SYST:ERR?")
    if not e.startswith("0,"):
        raise SystemExit("scope error after %s: %s" % (what, e))

def screen(s, ch):
    s.write(":WAV:SOUR CHAN%d" % ch); s.write(":WAV:MODE NORM"); s.write(":WAV:FORM WORD")
    raw = s.query_block(":WAV:DATA?")
    pre = s.query(":WAV:PRE?").split(",")
    check(s, "reading channel %d" % ch)
    x = np.array(struct.unpack("<%dH" % (len(raw) // 2), raw), float)
    xinc, xorg, yinc, yorg, yref = float(pre[4]), float(pre[5]), float(pre[7]), float(pre[8]), float(pre[9])
    return xorg + np.arange(len(x)) * xinc, (x - yorg - yref) * yinc

p = serial.Serial(port, 115200, timeout=0.5)
t = time.time()
while time.time() - t < 4 and not p.readline().startswith(b"READY"): pass
p.write(("t 21 %s 00 10 %d 5000 20000 30\n" % (pat, gap)).encode())
s = Scope()
try:
    for c in [":RECord:WRECord:ENABle OFF", ":RUN", ":CHAN4:DISP OFF",
              ":CHAN3:DISP ON", ":CHAN3:COUP DC", ":CHAN3:BWL OFF", ":CHAN3:PROB 10", ":CHAN3:SCAL 1", ":CHAN3:OFFS -2.5",
              ":CHAN1:DISP ON", ":CHAN1:COUP DC", ":CHAN1:BWL OFF", ":CHAN1:PROB 10", ":CHAN1:SCAL 1", ":CHAN1:OFFS -5",
              ":CHAN2:DISP ON", ":CHAN2:COUP DC", ":CHAN2:BWL OFF", ":CHAN2:PROB 10", ":CHAN2:SCAL 2", ":CHAN2:OFFS 4",
              ":ACQ:TYPE NORM", ":TIM:MAIN:SCAL 2e-7", ":TIM:MAIN:OFFS 8e-7",
              ":TRIG:MODE EDGE", ":TRIG:EDGE:SOUR CHAN2", ":TRIG:EDGE:SLOP NEG", ":TRIG:SWE NORM", ":TRIG:EDGE:LEV 2.5"]:
        s.write(c)
    time.sleep(1.5); check(s, "set-up")
    print("set-up:", s.query(":ACQ:MDEP?"), s.query(":ACQ:SRAT?"), s.query(":TRIG:EDGE:LEV?"), flush=True)
    s.write(":RECord:WRECord:ENABle ON"); time.sleep(1); check(s, "recording on")
    print("max frames:", s.query(":RECord:WRECord:FMAX?"), flush=True)
    s.write(":RECord:WRECord:FRAMes %d" % n); s.write(":RECord:WRECord:PROMpt OFF"); check(s, "frames")
    s.write(":RECord:WRECord:OPERate RUN"); t0 = time.time()
    while time.time() - t0 < 60:
        time.sleep(0.5)
        if s.query(":RECord:WRECord:OPERate?") == "STOP": break
    print("recorded in %.1f s:" % (time.time() - t0), s.query(":RECord:WREPlay:FMAX?"), "frames", flush=True)
    check(s, "recording")
    rows = []
    for k in range(1, n + 1):
        s.write(":RECord:WREPlay:FCURrent %d" % k)
        stamp = s.query(":RECord:WREPlay:FCURrent:TIME?")
        t1, v1 = screen(s, 1)
        t3, v3 = screen(s, 3)
        w = (t1 > 0.6e-6) & (t1 < 1.0e-6); after = float(np.median(v3[(t3 > 1.2e-6) & (t3 < 1.8e-6)]))
        rest = float(np.median(v1[t1 < 0]))
        row = {"frame": k, "stamp": stamp, "points": len(v1), "rest": rest, "high": float(v1[w].max()), "low": float(v1[w].min()), "pin12": after, "reset": after > 2.0}
        rows.append(row)
        print("frame %2d %s  %d pts  rest %.2f  supply %.2f to %.2f V  pin 12 %.2f V  %s" % (k, stamp, len(v1), rest, row["low"], row["high"], after, "RESET" if row["reset"] else "-"), flush=True)
    json.dump(rows, open(os.path.join(HERE, "captures", name + ".json"), "w"), indent=1)
finally:
    try:
        s.write(":RECord:WRECord:ENABle OFF"); s.write(":RUN"); s.close()
    except Exception:
        pass
    p.close(); p = serial.Serial(port, 115200, timeout=0.5); time.sleep(2); p.close()
