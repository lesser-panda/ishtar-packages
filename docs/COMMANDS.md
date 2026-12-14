# ishtar commands

Every command the ishtar packages add, on top of a normal Fedora. For how they fit together (upgrades, maintenance,
recovery) see [MANUAL.md](MANUAL.md). On the phone both files are in `/usr/share/doc/ishtar-config/`.

Commands marked *root* need `sudo`.

## Everyday

### `ishtar-kernel-test` *root*: try a testing kernel
From `ishtar-config`. See [Kernel updates](MANUAL.md#kernel-updates).

| Command | What it does |
|---|---|
| `sudo ishtar-kernel-test` | Installs the newest kernel from the testing repository next to your kernels, **not** as the default, and arms it for the next boot only. Asks whether to reboot. If that boot fails, the start after it is your normal kernel again. |
| `sudo ishtar-kernel-test keep` | Makes the kernel(s) on trial normal kernels: the newest becomes the default. Only kernels installed from the testing repository; a developer's local test build stays on trial. |
| `sudo ishtar-kernel-test remove` | Uninstalls the kernel(s) on trial (not the one running: reboot into your normal kernel first). |
| `sudo ishtar-kernel-test status` | Running kernel, default kernel, kernels on trial, newest testing kernel, link to the open testing issue. |

Then label the "Testing kernel" issue on GitHub `good` or `bad`.

### `ishtar-misans`: Chinese font (MiSans)
From `ishtar-desktop`. MiSans may not be redistributed, so it is downloaded from Xiaomi on request.

| Command | What it does |
|---|---|
| `sudo ishtar-misans install` | Downloads MiSans from Xiaomi's site and installs it; Chinese text then uses it. |
| `sudo ishtar-misans install MiSans.zip` | Same, from an archive you downloaded yourself. |
| `sudo ishtar-misans remove` | Removes it (Chinese falls back to Noto Sans CJK). |
| `ishtar-misans status` | Whether it is installed. |

## Boot and recovery

These live in `/usr/libexec/ishtar/` (not on `PATH`; type the full path). You rarely need them.

### `ishtar-boot-once` *root*: boot something once
| Command | What it does |
|---|---|
| `sudo /usr/libexec/ishtar/ishtar-boot-once --add "ARG"` | Next boot only: the default kernel with `ARG` added to the kernel command line. |
| `sudo /usr/libexec/ishtar/ishtar-boot-once --remove "ARG"` | Next boot only: without `ARG`. |
| `sudo /usr/libexec/ishtar/ishtar-boot-once --entry ishtar-1` | Next boot only: another entry of the boot menu (`ishtar-0` = first). |
| `sudo /usr/libexec/ishtar/ishtar-boot-once --show` / `--cancel` | Show / cancel what is armed. |

Reboot yourself afterwards. A boot that crashes or resets comes back to the normal kernel; `panic=10` is added.

### `ishtar-bcb` *root*: which system the phone starts
| Command | What it does |
|---|---|
| `sudo /usr/libexec/ishtar/ishtar-bcb clear && sudo systemctl reboot` | Next start goes to Android (while Android is installed). |
| `sudo /usr/libexec/ishtar/ishtar-bcb show` | Show the boot choice. |

### `ishtar-extlinux` *root*: rebuild the boot menu
`sudo /usr/libexec/ishtar/ishtar-extlinux` rewrites `/boot/extlinux/extlinux.conf` and the menu U-Boot shows from the
installed kernels. Runs by itself whenever a kernel is installed or removed; run it by hand only if the menu looks
wrong. `sudo kernel-install add-all` rebuilds every kernel's boot entry (and then the menu).

### `ishtar-cmdline-sync` *root*: apply a changed kernel command line
The command line is `/usr/lib/kernel/cmdline` (from `ishtar-config`) unless `/etc/kernel/cmdline` exists. After
editing `/etc/kernel/cmdline`, run `sudo /usr/libexec/ishtar/ishtar-cmdline-sync` so the installed kernels use it.
Test a change first with `ishtar-boot-once --add`.

## Battery

### `ishtar-battery-auth --check` *root*
`sudo /usr/libexec/ishtar/ishtar-battery-auth --check` verifies the battery with its fuel gauge and prints the
result, changing nothing. (At boot the same check runs and tells the charger firmware the battery is genuine, which
lifts its 2 A limit.)

The charge limit itself is set in **System Settings → Power Management** (Plasma); the phone keeps it across reboots.

## dnf guard (automatic)

`ishtar-config` adds a check to every dnf transaction. It stops, before anything changes, a transaction that would
replace the sensor-enabled `iio-sensor-proxy-ssc` with Fedora's, remove one of the ishtar packages or the last
kernel, or upgrade to a Fedora release the ishtar repository does not serve yet. On purpose:
`sudo ISHTAR_GUARD=off dnf ...`.

## Services (automatic, for reference)

`systemctl status <name>` shows each; none needs anything from you.

| Service | Package | What it does |
|---|---|---|
| `ishtar-adsp` | ishtar-config | Starts the audio/sensor/battery DSP with the firmware already on the phone (read-only). |
| `ishtar-battery-auth` | ishtar-config | Battery check at boot (see above). |
| `ishtar-charge-limit` | ishtar-config | Restores the charge limit at boot, saves it at shutdown. |
| `ishtar-bdaddr` | ishtar-config | Gives Bluetooth this phone's own address. |
| `hexagonrpcd` | ishtar-config / hexagonrpc | Serves the sensor DSP; with `iio-sensor-proxy` gives rotation and light sensors. |
| `ishtar-clock-save.timer` | ishtar-config | Saves the time regularly (the phone's clock forgets it when powered off). |
| `ishtar-swapfile` | ishtar-desktop | 4 GiB swap file on the root file system (behind zram). |
| `ishtar-docker-group.path` | ishtar-desktop | Puts administrators (wheel) into the docker group. |
| `ishtar-osk-rescue` (user: `systemctl --user status ishtar-osk-rescue`; login screen: `systemctl status ishtar-osk-rescue-greeter`) | ishtar-desktop | Restarts the on-screen keyboard when it lost its screen (after unplugging a monitor it otherwise stays far too big; KDE bug 483352), in your session and on the login screen. At most once a minute. |

## Shell defaults (ishtar-desktop)

- zsh with oh-my-zsh, the Starship prompt and Konsole with JetBrains Mono Nerd Font. Your `~/.zshrc` is yours.
- Own prompt: `cp /usr/share/ishtar-desktop/starship.toml ~/.config/starship.toml`, then edit it.
