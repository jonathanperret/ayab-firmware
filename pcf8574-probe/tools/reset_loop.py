"""Make the expander at 0x21 reset over and over, for watching with a scope.

usage: reset_loop.py <port> [minutes] [PP]
  port     serial port of the controller (115200 baud)
  minutes  how long to keep going (default 10)
  PP       pattern in hex (default 7E, six coils)

Firmware needed on the board: edgetest (../edgetest/src/main.cpp).

Each trial: pattern on for 5 ms, then one two-byte write [00][PP] (mode 1: off and back on
about 90 us later), read-back, 30 ms rest with everything off. About 25 trials per second.
Prints the firmware's READY line, then one line per batch of 100 trials with the time and
the firmware's count of resets, then the final read-back.
"""

import sys, serial, time

port = sys.argv[1]
minutes = float(sys.argv[2]) if len(sys.argv) > 2 else 10
pattern = sys.argv[3] if len(sys.argv) > 3 else "7E"

# Opening the port resets the controller; wait for its READY line.
p = serial.Serial(port, 115200, timeout=0.3)
t0 = time.time()
while time.time() - t0 < 5:
    line = p.readline().decode(errors="replace").strip()
    if line.startswith("READY"):
        print(line, time.strftime("%H:%M:%S"), flush=True)
        break


def cmd(c, wait=15):
    """Send one command and return the firmware's reply line (starting with OK or ERR)."""
    p.write((c + "\n").encode())
    t = time.time()
    while time.time() - t < wait:
        line = p.readline().decode(errors="replace").strip()
        if line.startswith("OK") or line.startswith("ERR"):
            return line
    return "no reply"


end = time.time() + minutes * 60
while time.time() < end:
    # address 21, pattern, off byte 00, mode 1, gap 0, on for 5000 us, 100 trials, 30 ms rest
    print(time.strftime("%H:%M:%S"), cmd("t 21 %s 00 1 0 5000 100 30" % pattern), flush=True)
print(cmd("z"), cmd("r"), time.strftime("%H:%M:%S"), flush=True)
