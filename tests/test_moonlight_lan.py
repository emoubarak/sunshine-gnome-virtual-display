#!/usr/bin/env python3
"""moonlight-lan: away profile (AWAY_BITRATE, AWAY_FPS) and its undo at home.

Runs the real script with fake `flatpak`, `curl` and `pgrep` in PATH, in a temporary HOME.
python3 tests/test_moonlight_lan.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAILS = 0


def check(name, got, want):
    global FAILS
    ok = got == want
    FAILS += not ok
    print(f"{'ok ' if ok else 'FAIL'} {name}" + ("" if ok else f": got {got!r}, want {want!r}"))


tmp = tempfile.mkdtemp()
home = os.path.join(tmp, "home")
fake = os.path.join(tmp, "bin")
client = os.path.join(tmp, "client")
os.makedirs(fake)
shutil.copytree(os.path.join(ROOT, "client"), client)
# no GNOME extension here: the screen matching stays out of the way
with open(os.path.join(client, "moonlight-screen"), "w") as f:
    f.write("pass\n")
ML_DIR = os.path.join(home, ".var/app/com.moonlight_stream.Moonlight/config/Moonlight Game Streaming Project")
ML_CONF = os.path.join(ML_DIR, "Moonlight.conf")
SAVED = os.path.join(home, ".local/state/gnome-virtual-display/moonlight-home.conf")
CALL = os.path.join(tmp, "call")

scripts = {
    "flatpak": f'#!/bin/bash\nshift 2\nprintf "%s\\n" "$@" > "{CALL}"\n',
    # the host answers on the LAN when $LAN_UP is set
    "curl": '#!/bin/bash\n[ -n "${LAN_UP:-}" ] && echo "<uniqueid>AAAA-1</uniqueid>"\nexit 0\n',
    "pgrep": '#!/bin/bash\n[ -n "${ML_RUNNING:-}" ]\n',
}
for name, body in scripts.items():
    path = os.path.join(fake, name)
    with open(path, "w") as f:
        f.write(body)
    os.chmod(path, 0o755)

os.makedirs(os.path.join(home, ".config/gnome-virtual-display"))
with open(os.path.join(home, ".config/gnome-virtual-display/moonlight-lan.conf"), "w") as f:
    f.write('HOST=myhost\nLAN_ADDRESS="192.0.2.20"\nAWAY_BITRATE=20000\nAWAY_FPS=60\n')

HOME_CONF = ("[General]\nautoadjustbitrate=false\nbitrate=150000\nfps=120\nwidth=2400\nheight=1600\n"
             "[hosts]\n1\\hostname=myhost\n1\\uuid=AAAA-1\n1\\localaddress=100.64.0.1\n")


def run(*args, lan=False, running=False):
    env = dict(os.environ, HOME=home, PATH=f"{fake}:{os.environ['PATH']}",
               XDG_RUNTIME_DIR=tmp, XDG_STATE_HOME=os.path.join(home, ".local/state"))
    env.pop("LAN_UP", None)
    env.pop("ML_RUNNING", None)
    if lan:
        env["LAN_UP"] = "1"
    if running:
        env["ML_RUNNING"] = "1"
    if os.path.exists(CALL):
        os.remove(CALL)
    subprocess.run([os.path.join(client, "moonlight-lan"), *args], env=env, check=True)
    with open(CALL) as f:
        return f.read().split()


def conf():
    with open(ML_CONF) as f:
        return {l.split("=", 1)[0]: l.split("=", 1)[1].strip() for l in f if "=" in l}


os.makedirs(ML_DIR)
with open(ML_CONF, "w") as f:
    f.write(HOME_CONF)

# at home: nothing changes
run(lan=True)
check("home: bitrate kept", conf()["bitrate"], "150000")
check("home: LAN address set", conf()["1\\localaddress"], "192.0.2.20")
check("home: nothing saved", os.path.exists(SAVED), False)

# away, plain start: lighter settings, Moonlight's own saved
run()
c = conf()
check("away: bitrate", c["bitrate"], "20000")
check("away: fps capped", c["fps"], "60")
check("away: home settings saved", os.path.exists(SAVED), True)
run()
with open(SAVED) as f:
    check("away twice: first save kept", "bitrate=150000" in f.read(), True)

# back home: Moonlight's settings put back
run(lan=True)
c = conf()
check("back home: bitrate restored", c["bitrate"], "150000")
check("back home: autoadjust restored", c["autoadjustbitrate"], "false")
check("back home: save removed", os.path.exists(SAVED), False)

# away, Moonlight running: its file is left alone
run(running=True)
check("away, Moonlight running: file untouched", conf()["bitrate"], "150000")

# stream away: bitrate and fps on the command line, given values win
args = run("stream", "myhost", "Extend")
check("stream away: bitrate added", args[args.index("--bitrate") + 1], "20000")
check("stream away: fps added", args[args.index("--fps") + 1], "60")
args = run("stream", "myhost", "Extend", "--bitrate", "30000", "--fps", "120")
check("stream away: given bitrate kept", args[args.index("--bitrate") + 1], "30000")
check("stream away: given fps kept", args[args.index("--fps") + 1], "120")
check("stream away: one --bitrate", args.count("--bitrate"), 1)

# stream at home, even with Moonlight running: no away profile
args = run("stream", "myhost", "Extend", lan=True, running=True)
check("stream home: no bitrate added", "--bitrate" in args, False)

shutil.rmtree(tmp)
print(f"{FAILS} failure(s)")
sys.exit(1 if FAILS else 0)
