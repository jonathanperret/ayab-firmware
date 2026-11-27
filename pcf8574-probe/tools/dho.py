"""Talk to the Rigol DHO814 over USB. Runs on the Raspberry Pi, where the scope is /dev/usbtmc0.

usage: dho.py q "<query>" ["<query>" ...]   send each query and print its answer
       dho.py w "<command>" [...]           send commands that have no answer
       dho.py png <out.png>                 save a picture of the scope's screen

The Pi's kernel driver (usbtmc) is used directly, by writing to and reading from the device file;
no Python package is needed. A udev rule (/etc/udev/rules.d/60-rigol-usbtmc.rules) lets members
of the plugdev group open it.

Found on 2026-11-27 with firmware 00.01.04: a long answer must be read in pieces of 4096 bytes.
Asking for more in one read returns only the first 24564 bytes and the next read times out.
The driver's "clear" request (ioctl 0x5B02) is not used: after it, queries get no answer until
the scope's USB connection is detached and attached again, which on the Pi can be done with
  echo 1-1 | sudo tee /sys/bus/usb/drivers/usb/unbind; echo 1-1 | sudo tee /sys/bus/usb/drivers/usb/bind
(1-1 is the port the scope was on; see "usb 1-1" in the kernel log).
"""

import os, sys

DEV = "/dev/usbtmc0"
CHUNK = 4096  # bytes asked for per read; see the note above


class Scope:
    def __init__(self, dev=DEV):
        self.dev = dev
        self.fd = os.open(dev, os.O_RDWR)

    def write(self, cmd):
        """Send one command."""
        os.write(self.fd, (cmd + "\n").encode())

    def query(self, cmd):
        """Send a query and return its one-line answer as text."""
        self.write(cmd)
        buf = b""
        while not buf.endswith(b"\n"):
            buf += os.read(self.fd, CHUNK)
        return buf.decode().strip()

    def query_block(self, cmd):
        """Send a query whose answer is a block of bytes and return the bytes.

        The answer starts with "#", one digit n, then n digits giving the number of bytes
        that follow (the usual form for binary data from an instrument).
        """
        self.write(cmd)
        buf = b""
        need = None  # total length of the answer, known once its header is in
        while need is None or len(buf) < need:
            buf += os.read(self.fd, CHUNK)
            if need is None and len(buf) > 11:
                n = int(buf[1:2])
                need = 2 + n + int(buf[2 : 2 + n])
        return buf[2 + n : need]

    def close(self):
        os.close(self.fd)


if __name__ == "__main__":
    what, args = sys.argv[1], sys.argv[2:]
    s = Scope()
    if what == "q":
        for c in args:
            print(c, "->", s.query(c))
    elif what == "w":
        for c in args:
            s.write(c)
        print("errors:", s.query(":SYST:ERR?"))
    elif what == "png":
        data = s.query_block(":DISP:DATA? PNG")
        open(args[0], "wb").write(data)
        print("wrote", args[0], len(data), "bytes")
    s.close()
