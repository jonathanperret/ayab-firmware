"""Type text into whatever field has the focus on the DHO814's screen, from this computer.

usage: scope_type.py [address]         (default address 192.168.0.139:55555)

The scope's Android system has no on-screen keyboard, so a password cannot be typed on its
touch screen. This asks for the text here without showing it, and sends it to the scope as
key presses through adb ("input text"). Tap the field on the scope first so that it has the
focus. The text is not printed, not stored, and not put on a command line of this computer.
Needs adb (Android SDK platform-tools) and the scope reachable on the network.
"""
import getpass, os, shlex, subprocess, sys

ADB = os.path.expanduser("~/Library/Android/sdk/platform-tools/adb")
addr = sys.argv[1] if len(sys.argv) > 1 else "192.168.0.139:55555"

text = getpass.getpass("Text to type on the scope (not shown): ")
if not text:
    sys.exit("nothing typed")
# "input text" takes %s for a space; the rest is quoted for the scope's own shell.
arg = shlex.quote(text.replace(" ", "%s"))
subprocess.run([ADB, "connect", addr], capture_output=True)
r = subprocess.run([ADB, "-s", addr, "shell", "input text " + arg], capture_output=True, text=True)
print("sent %d characters" % len(text) if r.returncode == 0 else "failed: " + r.stderr.strip())
