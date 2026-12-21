# Owner's manual: Fedora on the Xiaomi 13 Ultra

How to keep the phone updated and healthy without help. It is a normal Fedora system with a few additions; everything
here is either standard Fedora or one of the commands in [COMMANDS.md](COMMANDS.md). On the phone this file is
`/usr/share/doc/ishtar-config/MANUAL.md`.

## Contents
1. [Routine updates](#routine-updates)
2. [Kernel updates](#kernel-updates)
3. [Fedora release upgrades](#fedora-release-upgrades)
4. [Using a monitor](#using-a-monitor)
5. [When something goes wrong](#when-something-goes-wrong)
6. [Things not to do](#things-not-to-do)
7. [Known issues](#known-issues)
8. [Reporting a problem](#reporting-a-problem)

## Routine updates

Like any Fedora machine:

```sh
sudo dnf upgrade --refresh
```

or Discover's update page. Reboot when the kernel or a core library was updated. Weekly is a good rhythm.

- Kernels in the normal repository have been tried on the phone (see below). dnf keeps the last three; each new
  one becomes the default.
- The ishtar packages (`ishtar-config`, `ishtar-desktop`, `kernel-ishtar`, `iio-sensor-proxy-ssc`, ...) come from the
  ishtar repository and update together with Fedora's.
- If dnf stops with **"ishtar-upgrade-guard stopped this transaction"**, read the reason: the transaction would have
  broken something phone-specific (see [COMMANDS.md, dnf guard](COMMANDS.md#dnf-guard-automatic)). Usually waiting a
  day for the ishtar repository is the answer.

## Kernel updates

New kernels (new Linux versions and our own fixes) first land in a **testing** repository that normal updates never
see. You decide when to try one and whether it goes to everyone.

1. **A new kernel is waiting** when there is an open
   [Testing kernel issue](https://github.com/lesser-panda/ishtar-packages/issues?q=is%3Aissue+is%3Aopen+label%3Akernel-testing)
   on GitHub (watch the repository to get notified). It lists what is new. `sudo ishtar-kernel-test status` shows it
   too.
2. **Try it:** `sudo ishtar-kernel-test`, then reboot. It boots the new kernel **once**:
   - it comes up: use the phone as usual, as long as you like;
   - it does not come up (black screen, reboot loop): long-press Power if it is stuck. The next start is your
     normal kernel automatically.
3. **Decide:**
   - Fine: `sudo ishtar-kernel-test keep` (it becomes your default), then label the issue **`good`**. That exact
     build moves to the normal repository; the issue closes itself.
   - Not fine: label the issue **`bad`** and comment what broke (what you did, what happened). Then reboot (your
     normal kernel starts) and `sudo ishtar-kernel-test remove`. The issue stays open until it is fixed.
4. Nothing to merge or build. A newer candidate replaces an older one waiting for a verdict (it contains its changes).

If you never try a candidate, nothing happens: your phone stays on the kernels from the normal repository.

## Fedora release upgrades

Fedora releases twice a year (Fedora N+1 about every April and October); each release is supported for about 13
months, so you can wait a few weeks after a release.

> Not yet done on this phone: the first release upgrade (45 → 46) is still to be tried. Have the phone charged and
> a laptop at hand the first time.

1. **Check the ishtar repository serves the new release** (here 46):
   `curl -sfI https://lesser-panda.github.io/ishtar-packages/fedora/46/aarch64/repodata/repomd.xml && echo ready`.
   No "ready": wait. (The dnf guard would stop the upgrade anyway.)
2. **Update the current release first and reboot:** `sudo dnf upgrade --refresh`, then reboot.
3. **Download the upgrade:** `sudo dnf system-upgrade download --releasever=46`.
4. **Install it:** `sudo dnf offline reboot`. The phone reboots into a text screen that installs the packages
   (several minutes; leave it plugged in), then reboots into Fedora 46.
5. **Check:** Wi-Fi, Bluetooth, sound, screen rotation, charging; `systemctl --failed` should list nothing.

If the new release misbehaves: older kernels are still in the boot menu, but the rest of the system is already
upgraded (there is no automatic rollback of a release upgrade yet). Report it (below).

## Using a monitor

KDE remembers a display layout for each combination of connected screens. With the monitor attached, switch the
phone screen off once in System Settings → Display Configuration: it then stays off whenever that monitor is
connected, and comes back by itself when the monitor is unplugged.

The login screen has its own layout. To give it yours (for example, login on the monitor only): System Settings →
Login Screen → the button that applies your Plasma settings to the login screen (asks for your password). It copies
the display layout together with fonts, theme and input settings; do it again after changing the layout. If the
login screen ever appears where you cannot see it, unplug the monitor and it shows on the phone; the same page can
reset the login screen to its defaults.

USB drives (directly, or through the monitor's or a dock's USB ports) appear in Dolphin under Devices; click one to
mount it, and use the eject button next to it before unplugging. NTFS, exFAT and FAT drives work; this needs the
udisks2 package, which ishtar-desktop 1.7 and later pulls in (before that, a drive showed in Info Center only:
`sudo dnf install udisks2`).

## When something goes wrong

**The phone hangs (frozen screen, no reaction).** Hold Power 10–15 s until it restarts. The kernel restarts by itself
after a lockup within about 15 s in most cases.

**A kernel does not boot or misbehaves.** At every start the boot menu shows for 3 seconds: **Volume Up/Down** to
move, **Power** to select. Pick an older kernel. Once in Fedora, remove the bad one:
`sudo dnf remove kernel-ishtar-<version>` (the version from `rpm -q kernel-ishtar`). If it came from testing,
label its issue `bad`.

**No Linux kernel boots at all.** U-Boot shows a fallback menu: *Reboot (Android)*, *Retry Linux*, *Fastboot (USB)*
and *Power off*. Fastboot lets a laptop repair the phone (see "Reporting a problem").

**An update broke something (not the kernel).** `dnf history list` shows recent transactions;
`sudo dnf history undo <id>` reverts one. Then report it.

**Sensors, sound or battery stopped working.** `systemctl --failed` and
`systemctl status ishtar-adsp hexagonrpcd iio-sensor-proxy` show which part failed. A reboot usually helps; if not,
report it.

**The on-screen keyboard is far too big** (a few giant keys). It lost its screen, usually when a monitor was
unplugged; `ishtar-osk-rescue` normally fixes that by itself within seconds. If not: log out and in again, or reboot.

**Logs of the previous (failed) boot:** `journalctl -b -1`; of the current one: `journalctl -b`.

## Things not to do

- Do not remove ishtar packages (`ishtar-config`, `kernel-ishtar`, `hexagonrpc`, `libssc`, `iio-sensor-proxy-ssc`),
  and do not let Fedora's `iio-sensor-proxy` replace `iio-sensor-proxy-ssc`. The dnf guard stops both; do not
  override it (`ISHTAR_GUARD=off`) unless you know why.
- Do not write to the phone's other partitions (`dd` to `/dev/sd*` other than your own files, Android partitions,
  `misc`) and do not relock the bootloader: the phone would not start Linux, or not start at all.
- Do not delete `/var/lib/ishtar` or `/var/lib/ishtar-sensors`: they hold this phone's Bluetooth address, charge
  limit and sensor calibration, taken from Android at install time.

## Known issues

Being worked on; each has a workaround.

- **Switching off restarts the phone** when Bluetooth is off. Kernels up to 7.4.0-1.20261221160845 reset the Wi-Fi/
  Bluetooth chip at shutdown, which hangs the power-off. Fixed in the kernel now in testing (`sudo ishtar-kernel-test`).
  Until you have it: switch Bluetooth on before "Shut Down", or use "Power off" in the U-Boot menu.
  To get into the phone's fastboot (for a laptop), do not use U-Boot's "Fastboot" entry (that is U-Boot's own, with a
  blank screen): boot Android from the U-Boot menu, then `adb reboot bootloader` from the laptop.
- **Everything becomes very slow** (each frame stalls), after a boot or right after a display setting changed (for
  example "Prefer accuracy" in Display Configuration). The phone screen's controller got stuck when it was switched
  on; turning the screen off and on does not help, a reboot does. Leave the phone screen on "Prefer efficiency".
- **The on-screen keyboard's Chinese (Pinyin) is weak** and sometimes enters a suggestion by itself. It improves with
  Plasma 6.9 (expected in Fedora around Feb-Mar 2027). For Chinese with a hardware keyboard use fcitx5 (System
  Settings > Keyboard > Virtual Keyboard).

## Reporting a problem

Open an issue on [ishtar-packages](https://github.com/lesser-panda/ishtar-packages/issues) with:

- what you did and what happened;
- `rpm -q kernel-ishtar ishtar-config ishtar-desktop` and `uname -r`;
- the log of the failing boot: `journalctl -b -1 > boot.log` (or `-b` for the current one), attached.

Review a log before attaching it: it can contain network names and device addresses.
