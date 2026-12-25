# sunshine-gnome-virtual-display

![Moonlight opens Extend on a laptop: a virtual monitor at the laptop's 2400x1600 @ 120 Hz appears to the right of the host's monitor and takes the top bar, a window is dragged onto it and shows on the laptop, and Quit puts the desk back](docs/images/extend.gif)

[![tests](https://github.com/emoubarak/sunshine-gnome-virtual-display/actions/workflows/tests.yml/badge.svg)](https://github.com/emoubarak/sunshine-gnome-virtual-display/actions/workflows/tests.yml)

**Turn a laptop, tablet or TV into an extra screen of your GNOME Wayland PC, at its own resolution, with no dummy plug.**

- A **virtual monitor** for Sunshine and Moonlight that takes each client's resolution and refresh rate.
- Extend next to your monitors, or use it as the only screen; your layout comes back when the stream ends.
- One installer writes the sudo rules, services, Sunshine settings and three Moonlight entries.

## Install

```bash
git clone https://github.com/emoubarak/sunshine-gnome-virtual-display.git
cd sunshine-gnome-virtual-display
./install.sh                 # add --stream-qos if the host streams over Wi-Fi
```

Then pair Moonlight with the host and open **Extend**. `gnome-virtual-display list` shows the outputs
and the current layout. To update: `git pull` (the commands are linked from the clone and the
Moonlight entries follow by themselves; run `./install.sh` again when the root helper or the units
changed).

What the installer changes:

- a root helper in `/usr/local/sbin`, its EDID and settings in `/etc/gnome-virtual-display`, and
  sudo rules in `/etc/sudoers.d/gnome-virtual-display` (the helper on that one connector, and
  `systemctl restart gdm.service` for the Xwayland freeze recovery, which ends the session;
  `--no-gdm-restart` leaves that rule out);
- user services, plus a system unit that unplugs the virtual monitor before the login screen;
- `capture` and `output_name` in `sunshine.conf` and three entries in `apps.json`, after a backup in
  `~/.local/state/gnome-virtual-display/backup/` (`--no-sunshine-config` to skip);
- Sunshine started at boot (user lingering on, Sunshine wanted by `default.target`), so the login
  screen can be streamed after a reboot, and a small service that restarts it when that start has no
  capture (`--no-boot-start` to skip both).

Useful options: `--connector DP-3` to pick the output yourself, `--edid panel.bin` to inject the
EDID of your client's panel (the virtual monitor starts with it; other clients still get their own
resolution unless you set `match_client = false`), `--uninstall`. Full list: `./install.sh --help`.

### Choosing a connector

The installer takes the first free DisplayPort of the GPU that drives your desktop (NVIDIA cards are
skipped), then HDMI if no DisplayPort is free. On Intel (i915) it takes HDMI first: a DisplayPort
with nothing plugged in has no link rate there and only offers 640x480. Any connector with nothing plugged in works, except
ports that only exist when a dock or a USB-C device is attached. Use the kernel's name (`DP-2`,
`HDMI-A-1`); GNOME calls the latter `HDMI-1`, the tool translates. To list them:
`for c in /sys/class/drm/card*-*; do echo "$(basename $c) $(cat $c/status)"; done`.

### Requirements

- GNOME on Wayland (tested with GNOME 50).
- **Secure Boot on or off.** Off, the EDID is injected through debugfs. On (kernel lockdown), debugfs
  is closed and the tool goes through the `drm.edid_firmware` parameter, sysfs and a udev rule
  instead; the chosen port then stays forced off between streams on amdgpu, so a monitor plugged into
  it is ignored until a reboot (see [how it works](docs/how-it-works.md#with-secure-boot-kernel-lockdown)).
- An **AMD or Intel GPU** with one free DisplayPort or HDMI output (nothing plugged in it; on Intel,
  an HDMI one). The EDID
  is injected through the kernel's DRM layer, which the NVIDIA proprietary driver bypasses. A
  machine with an NVIDIA card next to an AMD or Intel one works: the virtual monitor goes on the
  AMD/Intel side.
- [Sunshine](https://github.com/LizardByte/Sunshine) installed as a user service, with KMS capture
  allowed (`cap_sys_admin`, done by the Sunshine packages).
- Python 3.11+ with PyGObject, `sudo`, debugfs mounted at `/sys/kernel/debug` when Secure Boot is off (default on Fedora,
  Ubuntu, Arch).
- For the optional shaping: `tc` with the `sch_cake` and `ifb` modules (stock kernels have them).
- Optional: `eu-stack` (elfutils), used to recognise an Xwayland freeze (see
  [how it works](docs/how-it-works.md#xwayland-freeze)).

## Features

- **One installer.** `./install.sh` finds a free output on your GPU, writes the sudo rules, the
  services and the Sunshine settings, and adds three entries to Moonlight.
- **The client's resolution, every time.** Before each stream the virtual monitor takes the
  resolution and refresh rate the Moonlight client asked for (2400x1600 at 120 Hz on a laptop,
  2532x1170 on a phone, 3840x2160 at 60 Hz on a TV).
- **Extend with any number of monitors.** The virtual monitor is placed to the right of your
  rightmost monitor, vertically centred, so the pointer crosses on the whole edge. Your monitors
  keep their position, rotation, scale and primary role; every layout is fitted to Mutter's rules
  (no overlap, no gap, origin at 0,0) before it is applied.
- **Restores the layout.** When the stream ends (even when the client vanishes), the virtual
  monitor is switched off and your monitors get back the layout they had before the stream,
  primary monitor included. Outside streams you change your monitors in GNOME Settings as usual.
- **Works around GNOME behaviour**: login screen on the right monitor, Mutter's 20 s "keep changes?"
  revert, Xwayland freezes, Sunshine staying stuck on an app. See [how it works](docs/how-it-works.md).
- **Wi-Fi hosts.** Optional download shaping during streams and a Moonlight launcher that keeps
  the LAN path instead of a VPN. Measured with downloads running: 42 ms of network latency through the VPN, 5 to 9 ms
  with both. See [network](docs/network.md).

## Moonlight entries

![The three entries: Extend adds the virtual monitor to the right of your monitors, Virtual only and Remote keep it alone with your monitors off, Remote at 60 Hz](docs/images/modes.svg)

| Entry | What you get |
|---|---|
| **Extend** | your monitors + the virtual one on the right; the virtual one is primary (top bar, dock) |
| **Virtual only** | the virtual monitor alone, your physical monitors off; the host desktop is exactly the client's screen |
| **Remote** | the virtual monitor alone at 60 Hz, for streams over the internet (lower the bitrate and frame rate in the client) |

**Extend** is only listed when a physical monitor is plugged into the host: without one there is
nothing to extend. It comes back by itself when a monitor is plugged in (Sunshine is restarted
between streams to load the change).

Each connection takes the resolution and refresh rate of the client that opens it, also right
after a dropped stream: a client that comes back from another screen (a laptop moved from its
monitor to its own panel) gets its new resolution, on the layout kept for the reconnection.

## Client settings (Moonlight)

- **Mouse**: in Extend, the pointer must be able to leave the streamed screen. Turn off Moonlight's
  "Optimize mouse for remote desktop instead of games" option (the `mouseacceleration` key in
  `Moonlight.conf`, which really selects absolute mouse mode).
- **Same pointer speed as the client** (Linux client, Flatpak):
  `flatpak override --user --env=SDL_MOUSE_RELATIVE_SYSTEM_SCALE=1 com.moonlight_stream.Moonlight`.
  The host turns its own mouse acceleration off during the stream (`flat_mouse_during_stream`).
- **Client used as a plain second screen**: set `extend_primary = "physical"` in the config, the host's own
  monitor then keeps the top bar and new windows during Extend.
- **Quit the app when leaving** ("Quit app on host PC after ending stream" / `--quit-after`): the host goes back
  to its normal layout right away instead of after the grace period.
- **Any Moonlight client works** (Linux, macOS, Windows, Android, iOS): only the host needs this repo.
  Tested on macOS with an old Intel Mac: macOS 12 needs Moonlight 6.1.0 (6.2 requires macOS 13), and
  Intel GPUs before Skylake only decode H.264 in hardware (`--video-codec H.264`). The `client/` tools
  are for Linux clients.
- On a Linux client that also reaches the host through a VPN, start Moonlight with
  [`client/moonlight-lan`](client/moonlight-lan) (see [network](docs/network.md)).
- **Client with several screens** (GNOME client): Moonlight keeps one resolution for every stream
  and shows it on the screen its window is on, so a 2400x1600 setting streamed on a 1920x1080
  monitor gets black bars on the sides. Start Moonlight with `client/moonlight-lan` and add the
  GNOME Shell extension next to it: each stream then takes the resolution and refresh rate of the
  screen Moonlight opens on, and moving the Moonlight window to another screen before a stream
  reopens Moonlight there, with that screen's mode (never during a stream, and only for a Moonlight
  started by `moonlight-lan`). Unplugging the screen Moonlight is on reopens it on a remaining one;
  plugging or unplugging another screen leaves it alone. Desktop entries that start a stream directly
  (`moonlight-lan stream HOST APP`) get `--resolution` and `--fps` too, unless they give them.
  `MATCH_SCREEN=0` in `~/.config/gnome-virtual-display/moonlight-lan.conf` turns it off; without
  the extension Moonlight keeps its own settings.

  ![A client with a 1920x1080 monitor and a 2400x1600 panel: Moonlight alone streams 2400x1600 on the monitor with black bars; with moonlight-lan the stream fills the monitor at 1920x1080 @ 60 Hz, and moving Moonlight to the panel reopens it there at 2400x1600 @ 120 Hz](docs/images/client-screens.gif)

  ```bash
  ln -s "$PWD/client/moonlight-lan" ~/.local/bin/moonlight-lan
  ln -s "$PWD/client/moonlight-screen@sunshine-gnome-virtual-display" ~/.local/share/gnome-shell/extensions/
  # GNOME loads a new extension at login: log out and back in, then
  gnome-extensions enable moonlight-screen@sunshine-gnome-virtual-display
  ```

## Configuration

`~/.config/gnome-virtual-display/config.toml`, written by the installer. The keys and their defaults
are documented in [config.example.toml](config.example.toml). The most useful ones:

| Key | Default | Meaning |
|---|---|---|
| `connector` | detected | output used for the virtual monitor |
| `match_client` | `true` | follow each client's resolution; `false` keeps one fixed EDID |
| `fallback_scale` | `1.25` | scale of the virtual monitor until you choose one |
| `grace` | `90` | seconds a dropped stream keeps the virtual layout for a quick reconnection |
| `manage_sunshine_apps` | `true` | keep our Moonlight entries current (format after an update, Extend only with a monitor); `false` leaves `apps.json` alone |

Your physical monitors: change them in GNOME Settings. Outside streams the tool learns what you set
(position, scale, rotation, primary, monitors switched off) and gives it back after each stream. The
virtual monitor's scale is set with a command, used from the next stream (Mutter only accepts scales
that divide the resolution, the command lists them when it refuses one):

```bash
gnome-virtual-display scale 1.25            # virtual monitor
gnome-virtual-display scale 1.0 DP-1        # a physical monitor (same as GNOME Settings)
gnome-virtual-display rotate left DP-1
```

## Use

`gnome-virtual-display list | extend | only | remote | base | scale N [OUTPUT] | rotate R [OUTPUT] |
off | fix-session | sync-apps`. The Sunshine entries use `prep MODE`, `wait MODE`, `hold` and
`undo`; the user service runs `boot` and `watch`, and Sunshine `reapply` when it starts. Logs: `journalctl -t gnome-virtual-display` and `journalctl -t stream-qos`.

| Command | What it does |
|---|---|
| `install` | writes the config file if absent, nothing else |
| `install --system [options]` | runs `install.sh`: root helper, sudo rules, udev, units, Sunshine entries |
| `uninstall --system [--purge]` | undoes it; `--purge` also deletes the config file |
| `doctor [--json]`, `status [--json]`, `config [--path]` | read-only checks, units, settings |

The environment variables `GVD_CONFIG` or `GNOME_VIRTUAL_DISPLAY_CONFIG` name the config file, and
`GNOME_VIRTUAL_DISPLAY_HOME` its folder (set them for the units too; `install.sh` writes the default folder).

## Uninstall

`./install.sh --uninstall` removes the services, the root helper, the sudo rules and the links, our
Moonlight entries and `output_name` from Sunshine's config, and turns off the boot start if the
installer turned it on. Your config, the remembered layout and the EDID are kept, and Sunshine's
files are backed up first in `~/.local/state/gnome-virtual-display/backup/`.

## Tested on

Fedora 44, kernel 7.3, GNOME 50 (Mutter 50), Sunshine 2026.914, AMD Radeon 780M with one physical
monitor plus the virtual one, Moonlight 6.2 on a Linux laptop: Extend, Virtual only, Remote, and
client matching from 2400x1600 at 120 Hz to 1920x1080 at 60 Hz and back, a dropped stream then a
reconnection at another resolution, a clean quit, and the grace period running out.
Also run on an Intel HD Graphics 630 laptop (i915, Kaby Lake,
GTX 1060 next to it): the virtual monitor on a free HDMI port at 2400x1600 and 60 Hz, Extend next to
the laptop panel. Reports from other GPUs, distributions and setups are
welcome.

## Scope

- Owns: the virtual monitor, its mode and placement during a stream, and restoring your layout afterwards.
- Does not: stream (Sunshine does), display the stream (Moonlight does), or support NVIDIA outputs.
- Needs Sunshine on the host.

## Works with

- Works with `eu-stack` to identify an Xwayland freeze. Without it, the freeze is only reported as probable.
- Works with the optional download shaping (`--stream-qos`) and the client GNOME extension. Without them, streaming works as usual.

## Data sources

- No external data: Mutter over D-Bus, the kernel's DRM files, Sunshine's local configuration, and the client launcher's requests to your own host.

## Tests

```bash
python3 tests/test_layout.py        # layout rules, never a mirror, restore
python3 tests/test_session.py       # stream lifecycle, apps.json, connector detection
python3 tests/test_make_edid.py     # EDID generation
python3 tests/test_moonlight_lan.py # client launcher
python3 tests/test_verbs.py         # install, doctor, config, status in a throwaway HOME
```

These run without a display, GPU or Sunshine, and GitHub Actions runs them on every push. Two more checks need a GNOME
installation and are run by hand: `tests/check_with_headless_mutter.py` (layout fitting against a headless Mutter with
three virtual monitors, command in its header) and `tests/check_moonlight_screen.sh` (`moonlight-lan` and its
extension against a headless GNOME Shell 50 with two screens). Layouts with several physical monitors have not been
tried on hardware.

## Design choices

- Layout changes go through Mutter's `ApplyMonitorsConfig` with the temporary method: the persistent one opens a
  confirmation prompt that reverts after 20 s, and nobody is there to answer it during a stream.
- Passwordless `sudo` covers the EDID helper on one connector, plus restarting GDM (freeze recovery, optional) and
  `stream-qos` (optional).
- The virtual monitor is switched off at rest but stays plugged: unplugging and replugging under a running gnome-shell
  has crashed it.
- Details in [how it works](docs/how-it-works.md).

## Limits

- EDID 1.4 detailed timings stop at a 655.35 MHz pixel clock and 4095 pixels per side: a 3840x2160
  client gets at most 74 Hz, a 2560x1440 client 159 Hz; above that the tool keeps the
  client's resolution at 60 Hz.
- On an HDMI output the EDID declares an HDMI monitor with the HDMI vendor block (otherwise
  drivers cap the port at single-link DVI speed, 165 MHz). The GPU still applies its own HDMI
  limit: 300 MHz on Intel Kaby Lake, so 2400x1600 tops out at 60 Hz there. A mode the output
  drops is remembered (`~/.local/state/gnome-virtual-display/dropped-modes`) and the next streams
  go straight to 60 Hz.
- HDR is not handled: layouts are applied without a color mode, so an HDR monitor falls back to SDR
  while the tool changes the layout.
- `~/.config/monitors.xml` is rewritten for your current set of monitors (configurations of other
  sets, such as a docked laptop, are kept).

## License

MIT
