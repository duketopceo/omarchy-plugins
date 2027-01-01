# Resource & Fan

A native Omarchy bar widget that turns your top bar into a compact laptop resource monitor: RAM, CPU load, CPU/GPU/NVMe thermals, fan RPM, and top processes, plus manual and automatic fan-curve control.

## Install

```bash
omarchy plugin add https://github.com/duketopceo/omarchy-fan
omarchy plugin enable lukedaduke.fan
```

## Features

- Real-time RAM and CPU load
- GPU section: utilization % where the driver exposes it (NVIDIA, AMD `gpu_busy_percent`, DRM fdinfo when the kernel supports it), plus package/heatpipe power and a live list of GPU client processes on Apple Silicon
- CPU, GPU, and NVMe temperatures via `hwmon`
- Laptop fan RPM readout
- Top memory/CPU processes with `j`/`k` selection and kill support
- Fan modes: auto, low, medium, high, plus a user-editable custom curve
- `omarchy-fan-daemon` runs the auto/custom curves and drives fan hwmon (`fan*_target` on Apple Silicon `macsmc_hwmon`, `pwm*` on `dell_smm`)
- On Apple Silicon the temperature label identifies the hottest SMC sensor. Memory pressure shows the recent memory-stall percentage as a ten-second decaying average; unavailable readings show `--`.

## Fan helper setup

Fan control is applied by the **`omarchy-fan-helper`** package, a root
service that runs `/usr/lib/omarchy-fan/omarchy-fan-daemon` (packaged from
`bin/omarchy-fan-daemon`). The plugin never installs, starts, or elevates
anything: it reads the helper's status from `/run/omarchy-fan/status.json`
and, when the helper is missing or older than the version the panel expects,
shows "install/update the omarchy-fan-helper package". Until then the panel
is telemetry-only.

Build and install the package from the umbrella repository
([`duketopceo/omarchy-plugins`](https://github.com/duketopceo/omarchy-plugins)):

```bash
cd packaging/omarchy-fan-helper && yay -Bi .
sudo systemctl enable --now omarchy-fan-daemon.service
```

### Aurora 7.3 on M1 Max MacBookPro18,2

The package includes an opt-in device-tree overlay for board `t6001-j316c`.
To enable manual fan control on that board, add `lukedaduke-fan-control` as
its own line in `/etc/omarchy-mac-boot/dtb-overlays.opt-in`, run
`sudo update-m1n1`, and reboot. The helper reports read-only when the kernel
or firmware refuses fan control. Verify that both fans respond after reboot.
Other boards are unaffected by this overlay. If a kernel changes either fan
node path, Omarchy may leave the board device tree unmodified, including other
overlays. Check boot diagnostics and update this overlay before upgrading.

Installing the package replaces a hand-installed
`/etc/systemd/system/omarchy-fan-daemon.service` that ran the daemon from a
user-owned plugin folder, and starts the packaged unit in its place.

How it behaves:

- The helper polls `$XDG_RUNTIME_DIR/omarchy-fan/current_fan_mode` (written by
  `bin/omarchy-fan-set`) every 2 s and applies the auto curve, a fixed
  preset, or the custom curve. It only reads from the user runtime directory.
  Auto ramps gradually, reaches full speed at 88°C, and does not guarantee a
  specific temperature under sustained load. At 90°C or if all temperature
  readings are lost, the helper requests maximum speed immediately. On modern
  macsmc kernels it also requires a readable chip sensor, and keeps the
  override active until temperatures recover to 85°C.
- Fixed presets (low/med/high) need a live shell: the panel writes
  `$XDG_RUNTIME_DIR/omarchy-fan/heartbeat` every 30 s (no process spawn), and a
  preset older than 120 s without a heartbeat falls back to the auto curve.
  Screen lock does not stop the heartbeat.
- Whenever the helper stops, crashes, or is removed, the fans go back to
  firmware control (`macsmc_hwmon` `fan_control=N`, `dell_smm`
  `pwmN_enable=2`).
- Control is offered only when the fan targets are actually writable; otherwise
  the badge shows `READ` and the mode buttons are hidden.
- Non-zero speed writes are read back. A rejected write returns the fans to
  firmware; so does a wrong read-back, except during the full-speed override,
  which keeps control, reports the failure and retries every tick.
- The package stops the helper before sleep, hands the fans back to firmware,
  and restarts it after resume if it was running. If the hand-back fails,
  `sleep.target` is blocked and the machine does not suspend. If a sleep fails
  for any other reason after the helper stopped, it is started again.
- A hand-back is read back only where `macsmc_hwmon` has `fan_control`, and on
  Dell switches that can be read. On Aurora kernels without the parameter,
  success only means the kernel accepted the zero writes.
- The helper never writes the ACPI platform profile; power-profiles-daemon
  owns power profiles.

To remove fan control, remove the `omarchy-fan-helper` package (it stops the
service and hands the fans back). Removing the plugin does not delete user fan
history or unrelated system services.

## Data and privacy

The plugin reads local hardware telemetry and writes only the local fan-mode
request/curve state. It sends no telemetry, account data, or credentials to a
network service. The plugin requests no authorization; fan writes happen in the packaged helper.

### GPU telemetry on Apple Silicon (Asahi)

The Asahi `apple-agx`/`asahi` DRM driver exposes no `gpu_busy_percent`,
devfreq device, or GPU hwmon sensor, and current kernels do not emit
`drm-*` fdinfo counters — so a true GPU busy% is not available
unprivileged today. The panel therefore shows what does exist:

- **Package power** — the `macsmc_hwmon` "Heatpipe Power" rail, a
  SoC-wide proxy (not GPU-isolated).
- **GPU clients** — processes holding `/dev/dri/*` handles, i.e. what's
  actually on the GPU right now.
- **Temperature** — the shared die temp (unified SoC; CPU temp doubles
  as GPU temp).

If a future kernel wires up asahi fdinfo, `gpu_load` starts reporting
automatically — the probe is already in place.

## Usage

- **Left click** the bar text — open the panel
- **Right click** the bar text — cycle fan mode
- **Middle click** — open `btop`
- **j / k** — move process list
- **x** — kill selected process
- **Esc** — close panel

The custom curve is editable from the panel when the helper is installed.

## Process list configuration

`~/.config/omarchy/resources.json` tunes the process list (all keys
optional):

```json
{
  "names": {"qemu-system-aar": "Windows 11 VM"},
  "rules": [
    {"match": {"exe": "ollama"}, "name": "Ollama Backend"},
    {"match": {"comm": "my-daemon", "arg": "--serve"}, "name": "My Daemon"}
  ],
  "min_mem_mb": 15,
  "top": 20,
  "find_max": 24
}
```

- `names` — `comm → label` overrides, applied to built-in names (kept for
  backward compatibility).
- `rules` — first-match-wins list evaluated before built-in naming.
  `match` takes one or more of `comm` (exact), `exe` (substring of the exe
  path), `arg` (substring of the cmdline); all present keys must hold.
  Malformed entries are skipped with a warning, never fatal.
- `min_mem_mb`, `top`, `find_max` — list sizing as before.
- `temp_warn_c`, `temp_critical_c` — warning and red thresholds, defaulting to 65°C and 85°C. Set both to integers in ascending order between 0 and 115; invalid values use the defaults. These are display thresholds, not hardware limits.
- `bar_metric` — choose `memory_temp` (default), `memory`, `cpu`, or `temperature` for the bar.

Built-in naming already disambiguates the common look-alikes: Ollama's
spawned `llama-server` shows as "Ollama Backend", while `llama.cpp` builds
under a `llama.cpp` path show as `llama.cpp {model} (:port)` derived from
their own `-m`/`--port` flags.

## Requirements

- `python3` (all helpers are Python; the panel execs `/usr/bin/python3`)
- A Linux laptop with `hwmon` thermal/fan sensors
- For fan control: `macsmc_hwmon` (Apple Silicon) or `dell_smm` fan
  targets plus the `omarchy-fan-helper` package (see above)
- Optional: `btop` + `omarchy-launch-or-focus-tui` for the middle-click
  launcher

## License

MIT
