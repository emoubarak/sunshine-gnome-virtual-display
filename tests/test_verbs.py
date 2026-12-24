"""The verbs every tool has, in a throwaway HOME with a fake systemctl; sudo and install.sh are never reached."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

COMMAND = str(Path(__file__).resolve().parents[1] / "host/gnome-virtual-display")

with tempfile.TemporaryDirectory() as home:
    for name, body in (("systemctl", "echo inactive"), ("sudo", "echo SUDO >&2; exit 99")):
        fake = Path(home, "bin", name)
        fake.parent.mkdir(exist_ok=True)
        fake.write_text(f"#!/bin/sh\n{body}\n")
        fake.chmod(0o755)

    def run(*args):
        env = {"HOME": home, "PATH": f"{home}/bin{os.pathsep}{os.environ['PATH']}"}
        return subprocess.run([sys.executable, COMMAND, *args], capture_output=True, text=True, env=env)

    assert run("--help").returncode == 0
    assert run("install").returncode == 0
    path = Path(run("config", "--path").stdout.strip())
    assert path == Path(home, ".config/gnome-virtual-display/config.toml")
    path.write_text('connector = "DP-2"\n')
    run("install")
    assert path.read_text() == 'connector = "DP-2"\n'
    rows = json.loads(run("doctor", "--json").stdout)
    assert {"status": "ok", "name": "connector", "detail": "DP-2"} in rows
    assert json.loads(run("status", "--json").stdout)["units"]
    assert run("uninstall").returncode == 0 and path.exists()
    assert run("uninstall", "--purge").returncode == 0 and not path.exists()
print("ok")
