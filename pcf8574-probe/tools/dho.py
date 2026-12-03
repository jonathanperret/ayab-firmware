"""Talk to the Rigol DHO814, over the network or over USB.

usage: dho.py [@where] q "<query>" ["<query>" ...]   send each query and print its answer
       dho.py [@where] w "<command>" [...]           send commands that have no answer
       dho.py [@where] png <out.png>                 save a picture of the scope's screen
       dho.py [@where] wav <out.csv> [channel ...]   save the samples of the stopped capture as volts
                                                     (channels 1 to 4; default: every channel displayed)

where: a network address, optionally with a port ("@192.168.0.159", "@192.168.0.159:5555"), or a
device file ("@/dev/usbtmc0"). Without it, the environment variable DHO is used, and failing
that the network address in DEFAULT below.

Over the network (since 2026-11-30, the scope being on Wi-Fi through a USB dongle): a plain
connection to port 5555, commands and answers as lines of text. Runs on any computer.

Over USB: only on the Raspberry Pi, where the scope is /dev/usbtmc0.

The Pi's kernel driver (usbtmc) is used directly, by writing to and reading from the device file;
no Python package is needed. A udev rule (/etc/udev/rules.d/60-rigol-usbtmc.rules) lets members
of the plugdev group open it.

Found on 2026-11-27 with firmware 00.01.04: a long answer must be read in pieces of 4096 bytes.
Asking for more in one read returns only the first 24564 bytes and the next read times out.
The driver's "clear" request (ioctl 0x5B02) is not used: after it, queries get no answer until
the scope's USB connection is detached and attached again, which on the Pi can be done with
  echo 1-1 | sudo tee /sys/bus/usb/drivers/usb/unbind; echo 1-1 | sudo tee /sys/bus/usb/drivers/usb/bind
(1-1 is the port the scope was on; see "usb 1-1" in the kernel log).

The sample download ("wav") follows section 3.28 of the scope's programming guide
(datasheets/rigol-dho800-900-programming-guide.pdf). Two things the guide does not say:
  - the two bytes of each sample arrive low byte first, as an unsigned number. First tried on
    2026-11-30 over the network, on a flat trace near 0 V with 10000 samples in memory: the
    volts came out at the trace's level and their lowest and highest agree with the scope's
    own measurements to 0.2 mV, which the other byte order could not give. Checked the same
    day on a 0 to 5 V square wave from the controller (journal, 2026-11-30): levels, mean and
    timing agree with the scope's screen and with the controller's own supply reading;
  - how many samples one request may ask for (asked for in batches of BATCH): 100000 samples
    read in two requests of 50000 in one second over Wi-Fi. Deeper memories not tried.
"wav" prints the scope's own lowest, highest and mean readings next to its own for comparison;
some of them come back as 9.9E+37, the scope's way of saying "no reading" (which ones varies).
"""

import os, socket, struct, sys

DEFAULT = "192.168.0.159"  # the scope's address on Wi-Fi, given by the router on 2026-11-30; may change
PORT = 5555  # the scope's port for commands over the network
CHUNK = 4096  # bytes asked for per read; see the note above
BATCH = 50000  # samples asked for per request when downloading a capture


class Scope:
    def __init__(self, where=None):
        """where: a device file ("/dev/usbtmc0") or a network address ("host" or "host:port")."""
        where = where or os.environ.get("DHO") or DEFAULT
        self.where = where
        if where.startswith("/"):
            self.fd, self.sock = os.open(where, os.O_RDWR), None
        else:
            host, _, port = where.partition(":")
            self.sock = socket.create_connection((host, int(port or PORT)), timeout=20)
            self.fd = None

    def write(self, cmd):
        """Send one command."""
        if self.sock:
            self.sock.sendall((cmd + "\n").encode())
        else:
            os.write(self.fd, (cmd + "\n").encode())

    def _read(self):
        """Read the next piece of the scope's answer (at most CHUNK bytes)."""
        if self.sock:
            piece = self.sock.recv(CHUNK)
            if not piece:
                raise RuntimeError("the scope closed the connection")
            return piece
        return os.read(self.fd, CHUNK)

    def query(self, cmd):
        """Send a query and return its one-line answer as text."""
        self.write(cmd)
        buf = b""
        while not buf.endswith(b"\n"):
            buf += self._read()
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
            buf += self._read()
            if need is None and len(buf) > 11:
                n = int(buf[1:2])
                need = 2 + n + int(buf[2 : 2 + n])
        if len(buf) == need:
            # The newline that ends the answer has not come yet; take it now so that it
            # does not turn up in front of the next answer.
            buf += self._read()
        return buf[2 + n : need]

    def waveform(self, channel):
        """Return (times in seconds, volts) for every sample of one channel of the stopped capture.

        Programming guide, section 3.28: samples are read from the scope's memory ("RAW"), two
        bytes each ("WORD"), a range of sample numbers at a time, counted from 1.
        volts = (sample - yorigin - yreference) * yincrement.
        """
        self.write(":WAV:SOUR CHAN%d" % channel)
        self.write(":WAV:MODE RAW")
        self.write(":WAV:FORM WORD")
        depth = int(float(self.query(":ACQ:MDEP?")))  # samples held for each channel
        raw = b""
        for first in range(1, depth + 1, BATCH):
            last = min(first + BATCH - 1, depth)
            self.write(":WAV:STAR %d" % first)
            self.write(":WAV:STOP %d" % last)
            part = self.query_block(":WAV:DATA?")
            if len(part) != 2 * (last - first + 1):
                raise RuntimeError(
                    "channel %d, samples %d to %d: %d bytes received, %d expected"
                    % (channel, first, last, len(part), 2 * (last - first + 1))
                )
            raw += part
        # format, type, points, count, xincrement, xorigin, xreference, yincrement, yorigin, yreference
        err = self.query(":SYST:ERR?")
        if not err.startswith("0,"):
            raise RuntimeError("channel %d: the scope reported an error while sending its samples: %s" % (channel, err))
        pre = self.query(":WAV:PRE?").split(",")
        xinc, xorg = float(pre[4]), float(pre[5])
        yinc, yorg, yref = float(pre[7]), float(pre[8]), float(pre[9])
        samples = struct.unpack("<%dH" % depth, raw)  # low byte first, unsigned: assumed
        times = [xorg + i * xinc for i in range(depth)]
        volts = [(v - yorg - yref) * yinc for v in samples]
        return times, volts

    def save_waveforms(self, path, channels=None):
        """Write the stopped capture to a CSV file: one row per sample, time then one column per channel.

        Lines starting with # at the top record what the scope said about the capture.
        Prints each channel's lowest, highest and mean value, to compare with the scope's own.
        """
        state = self.query(":TRIG:STAT?")
        if state != "STOP":
            raise RuntimeError("the scope must be stopped to read its memory; its state is " + state)
        if not channels:
            channels = [n for n in (1, 2, 3, 4) if self.query(":CHAN%d:DISP?" % n) in ("1", "ON")]
        columns = []
        notes = ["# " + self.query("*IDN?"), "# sample rate " + self.query(":ACQ:SRAT?") + " Sa/s"]
        for n in channels:
            times, volts = self.waveform(n)
            columns.append(volts)
            notes.append(
                "# channel %d: scale %s V/div, offset %s V, probe %s"
                % (n, self.query(":CHAN%d:SCAL?" % n), self.query(":CHAN%d:OFFS?" % n), self.query(":CHAN%d:PROB?" % n))
            )
            print(
                "channel %d: %d samples, min %.4f V, max %.4f V, mean %.4f V; the scope says min %s, max %s, mean %s"
                % (n, len(volts), min(volts), max(volts), sum(volts) / len(volts),
                   self.query(":MEAS:ITEM? VMIN,CHAN%d" % n), self.query(":MEAS:ITEM? VMAX,CHAN%d" % n),
                   self.query(":MEAS:ITEM? VAVG,CHAN%d" % n))
            )
        with open(path, "w") as f:
            f.write("\n".join(notes) + "\n")
            f.write("t_s," + ",".join("ch%d_V" % n for n in channels) + "\n")
            for i, t in enumerate(times):
                f.write("%.9e,%s\n" % (t, ",".join("%.5f" % c[i] for c in columns)))
        print("wrote", path, len(times), "samples of channels", channels)

    def close(self):
        if self.sock:
            self.sock.close()
        else:
            os.close(self.fd)


if __name__ == "__main__":
    argv = sys.argv[1:]
    where = argv.pop(0)[1:] if argv and argv[0].startswith("@") else None
    what, args = argv[0], argv[1:]
    s = Scope(where)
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
    elif what == "wav":
        s.save_waveforms(args[0], [int(c) for c in args[1:]])
        print("errors:", s.query(":SYST:ERR?"))
    s.close()
