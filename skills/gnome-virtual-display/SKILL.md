---
name: gnome-virtual-display
description: Inspect and fix the virtual monitor that Sunshine streams to Moonlight on GNOME Wayland. Use when a stream shows the wrong screen or resolution, the desktop layout was not restored, or the user wants to install or check it.
---

# gnome-virtual-display

`gnome-virtual-display --help` is the reference.

| Need | Command |
|---|---|
| Is it installed correctly | `gnome-virtual-display doctor --json` |
| Current outputs and layout | `gnome-virtual-display list` |
| Back to the physical monitors | `gnome-virtual-display base` |
| Logs | `journalctl -t gnome-virtual-display` |

`extend`, `only`, `remote`, `off` and `fix-session` change or end the live desktop (`fix-session` restarts GDM and
closes the session): only on the user's request. `install --system` uses sudo: the user runs it.
