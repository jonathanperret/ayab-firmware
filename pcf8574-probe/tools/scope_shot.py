"""One capture of the supply across U3 (channel 1) triggered from the controller's D12 (channel 2).

usage: scope_shot.py <name> [rise|fall] [volts per division of channel 1] [seconds per division] [centre]
       defaults: fall, 1 V/div, 100 us/div, centre 5 V
       centre: the voltage put at mid-screen on channel 1 (5 for the supply, 0 for a control point on ground)

Sends the complete set-up to the DHO814 every time (the user also adjusts the scope by hand),
reads it back, takes a single capture, and saves
  journal/<name>.png        the scope's screen
  captures/<name>.npz       the samples of both channels (t0, dt, ch1, ch2), a million each
then prints where channel 1 leaves its resting level. Needs numpy; uses dho.py for the scope.

Channel 1: DC, 10x, centred on the given voltage. Channel 2: D12, DC, 10x, 2 V/div. Trigger on channel 2 at
2.5 V, on the edge named: "fall" comes before the switch-off and switch-on of a trial's event,
"rise" before the switch-on from rest. The trigger point is one division from the left.
"""
import sys, os, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dho import Scope

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name = sys.argv[1]
edge = sys.argv[2] if len(sys.argv) > 2 else "fall"
vdiv = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
tdiv = float(sys.argv[4]) if len(sys.argv) > 4 else 100e-6
centre = float(sys.argv[5]) if len(sys.argv) > 5 else 5.0
CH3 = os.environ.get("CH3") == "1"
# CH3SCAL, CH3OFFS: channel 3 volts per division and offset instead of 1 and -2.5
# MDEP: memory depth to use instead of 1M (for example 100k for quicker downloads)   # channel 3 on as well (1 V/div, 10x, 2.5 V at mid-screen), saved as ch3

s = Scope()
SETUP = [":RUN", ":CHAN4:DISP OFF"] + ([":CHAN3:DISP ON", ":CHAN3:COUP DC", ":CHAN3:BWL OFF", ":CHAN3:PROB 10", ":CHAN3:SCAL %s" % os.environ.get("CH3SCAL", "1"), ":CHAN3:OFFS %s" % os.environ.get("CH3OFFS", "-2.5")] if CH3 else [":CHAN3:DISP OFF"]) + [
         ":CHAN1:DISP ON", ":CHAN1:COUP DC", ":CHAN1:BWL OFF", ":CHAN1:PROB 10", ":CHAN1:SCAL %g" % vdiv, ":CHAN1:OFFS %g" % (0.0 - centre),
         ":CHAN2:DISP ON", ":CHAN2:COUP DC", ":CHAN2:BWL OFF", ":CHAN2:PROB 10", ":CHAN2:SCAL 2", ":CHAN2:OFFS 4",
         ":ACQ:TYPE NORM", ":ACQ:MDEP %s" % os.environ.get("MDEP", "1M"), ":TIM:MAIN:SCAL %g" % tdiv, ":TIM:MAIN:OFFS %g" % (4 * tdiv),
         ":TRIG:MODE EDGE", ":TRIG:EDGE:SOUR CHAN2", ":TRIG:EDGE:SLOP %s" % ("NEG" if edge == "fall" else "POS"),
         ":TRIG:SWE NORM", ":TRIG:EDGE:LEV 2.5"]   # the level last: sent earlier it has not always taken
for c in SETUP: s.write(c)
time.sleep(1.5)
back = {q: s.query(q) for q in (":CHAN1:PROB?", ":CHAN1:SCAL?", ":CHAN1:OFFS?", ":CHAN2:SCAL?", ":CHAN2:OFFS?", ":ACQ:MDEP?", ":ACQ:SRAT?",
                                ":TIM:MAIN:SCAL?", ":TIM:MAIN:OFFS?", ":TRIG:EDGE:SOUR?", ":TRIG:EDGE:SLOP?", ":TRIG:EDGE:LEV?", ":TRIG:SWE?")}
if abs(float(back[":CHAN1:OFFS?"]) + centre) > 1e-3 or abs(float(back[":CHAN1:SCAL?"]) - vdiv) > 1e-6:
    raise SystemExit("channel 1 did not take its settings: " + str(back))
print("set-up read back:", "; ".join("%s %s" % (k.strip(":?"), v) for k, v in back.items()))
s.write(":SING")
for i in range(40):
    time.sleep(0.25)
    if s.query(":TRIG:STAT?") == "STOP": break
else:
    raise SystemExit("no trigger within 10 s; is the loop running?")
print("captured at", time.strftime("%H:%M:%S"))
open(os.path.join(HERE, "journal", name + ".png"), "wb").write(s.query_block(":DISP:DATA? PNG"))
t, v1 = s.waveform(1)
_, v2 = s.waveform(2)
v3 = np.array(s.waveform(3)[1]) if CH3 else None
s.write(":RUN"); s.close()
t, v1, v2 = np.array(t), np.array(v1), np.array(v2)
extra = {"ch3": v3.astype(np.float32)} if CH3 else {}
np.savez_compressed(os.path.join(HERE, "captures", name + ".npz"), t0=t[0], dt=t[1] - t[0], ch1=v1.astype(np.float32), ch2=v2.astype(np.float32), **extra)
lim = (centre - 4.369 * vdiv, centre + 4.369 * vdiv)   # where the samples stop at this setting
rest = np.median(v1)
print("channel 1: %d samples %.2f ns apart, %.0f to %.0f us; rest %.3f V; lowest %.3f, highest %.3f (range ends near %.2f and %.2f V)"
      % (len(v1), (t[1] - t[0]) * 1e9, t[0] * 1e6, t[-1] * 1e6, rest, v1.min(), v1.max(), lim[0], lim[1]))
big = np.where(np.abs(v1 - rest) > 0.3 * vdiv)[0]
if len(big):
    groups, a, p = [], big[0], big[0]
    for i in big[1:]:
        if i - p > 3000: groups.append((a, p)); a = i
        p = i
    groups.append((a, p))
    for a, b in groups[:8]:
        seg = v1[a:b + 1]
        print("  beyond 0.3 div of rest from %.3f us for %.0f ns: %.3f to %.3f V" % (t[a] * 1e6, (t[b] - t[a]) * 1e9, seg.min(), seg.max()))
else:
    print("  channel 1 stays within 0.3 div of rest throughout")
e = np.where(np.diff((v2 > 2.5).astype(int)) != 0)[0]
print("D12 edges at us:", [round(t[i] * 1e6, 2) for i in e][:6])
