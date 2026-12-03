"""Log the edgetest automatic loop's reset counts for a while.

usage: auto_log.py <minutes> [out.txt]

Opens the controller's serial port (which restarts it, so the automatic loop starts afresh:
mode 9, seven coils, about 26 trials a second) and writes each "AUTO resets R of 100" line
with the time, to the screen and to out.txt if given. Sends nothing, so the loop keeps going.
At the end prints the totals and the coils' supply reading through tools/psu.
"""
import os, subprocess, sys, time
import serial

minutes = float(sys.argv[1])
out = open(sys.argv[2], "a") if len(sys.argv) > 2 else None
port = sorted(p for p in os.listdir("/dev") if p.startswith("cu.usbserial"))[0]
p = serial.Serial("/dev/" + port, 115200, timeout=1)
end, batches, resets = time.time() + 60 * minutes, 0, 0
def say(s):
    print(s, flush=True)
    if out: out.write(s + "\n"); out.flush()
while time.time() < end:
    l = p.readline().decode(errors="replace").strip()
    if not l: continue
    say(time.strftime("%H:%M:%S ") + l)
    if l.startswith("AUTO resets"):
        batches += 1; resets += int(l.split()[2])
psu = subprocess.run([os.path.join(os.path.dirname(os.path.abspath(__file__)), "psu"), "status"], capture_output=True, text=True).stdout.strip().splitlines()
say("TOTAL %d resets in %d batches of 100 (%s)" % (resets, batches, psu[-1] if psu else "supply not read"))
