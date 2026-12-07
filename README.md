# ishtar-packages

Fedora RPMs for the **Xiaomi 13 Ultra** (codename *ishtar*, SM8550), built by GitHub Actions and published as a
dnf repository on GitHub Pages: <https://lesser-panda.github.io/ishtar-packages/>.

> **Status: early.** The packages are built for every supported Fedora release from 45 on, plus Rawhide (aarch64), but the install path to the phone's
> storage (boot loader integration, partitioning) is not finished. Don't install these on a phone yet.

Using the phone: the [owner's manual](docs/MANUAL.md) (updates, kernel testing, release upgrades, recovery) and the
[command reference](docs/COMMANDS.md).

## Packages

| Package | What | Source |
|---|---|---|
| `kernel-ishtar` | Linux v7.4-rc5 + the [ishtar-kernel](https://github.com/lesser-panda/ishtar-kernel) patch series and config | kernel.org + ishtar-kernel |
| `ishtar-config` | ADSP start (firmware from the phone's own modem partition, read-only), battery authentication for the charger firmware, battery charge limit for UPower/PowerDevil, SSC sensor wiring, ALSA UCM, U-Boot boot menu kept in step with the installed kernels (kernel-install plugin) | this repository |
| `ishtar-audio-topology` | the ADSP audio topology for the speakers and microphones: linux-firmware's SM8550 QRD topology (Linaro, BSD-3-Clause) with the speaker path moved to secondary MI2S, generated at build time | linux-firmware + `ishtar-audio-topology/ishtar-tplg-edit.py` |
| `hexagonrpc` | FastRPC file server for the ADSP sensors | [linux-msm/hexagonrpc](https://github.com/linux-msm/hexagonrpc) + one patch |
| `libssc` | Qualcomm Sensor Core client library | [libssc](https://libssc.dylanvanassche.be) 0.4.4 + one patch |
| `iio-sensor-proxy-ssc` | Fedora's iio-sensor-proxy, rebuilt with SSC support; replaces `iio-sensor-proxy` | Fedora's current source package, see `iio-sensor-proxy-ssc/derive-spec.sh` |
| `ishtar-desktop` | image defaults that are choices, not hardware support: oh-my-zsh system-wide (pinned commit, no self-update), the Starship prompt (powerline bands), a Konsole profile with JetBrains Mono Nerd Font, the same prompt for bash (root); Chinese input defaults (touch keyboard Pinyin, fcitx5) and `ishtar-misans`; the first-boot wizard laid out for a phone; a 4 GiB swap file; the docker group for administrators | [oh-my-zsh](https://github.com/ohmyzsh/ohmyzsh) + this repository |
| `starship` | the Starship prompt (not in Fedora): upstream's aarch64 release binary, pinned by version and sha256 | [starship](https://github.com/starship/starship) releases |
| `jetbrains-mono-nerd-fonts` | JetBrains Mono Nerd Font Mono, the terminal font for the prompt's glyphs (OFL), pinned by version and sha256 | [nerd-fonts](https://github.com/ryanoasis/nerd-fonts) releases |

## Using the repository

```sh
sudo curl -o /etc/yum.repos.d/ishtar.repo https://lesser-panda.github.io/ishtar-packages/ishtar.repo
sudo dnf install ishtar-config
```

Packages are signed with the key in `repo/RPM-GPG-KEY-ishtar`
(fingerprint `17C3 B435 1EF4 E356 537F  FC07 6F84 1DEF 33DC A73F`).

## How it is built

`.github/workflows/build.yml`, on every push, daily and on demand:

1. `releases` asks Bodhi which Fedora releases are active (`ci/releases.py`: supported, branched and Rawhide, from
   45 on; Fedora 44's iio-sensor-proxy has no SSC support). A new release gets packages the day Fedora branches it,
   end-of-life releases stop being built and their packages stay published, frozen.
2. `userspace` and `kernel` jobs build in clean Fedora containers of those releases on GitHub's arm64 runners
   (`ci/build.sh`). A package whose exact version is already published is skipped, so the daily run only rebuilds
   when Fedora updates `iio-sensor-proxy` or there is a new kernel candidate. Kernels go to the testing repository
   (see [Kernel updates](#kernel-updates)).
3. `publish` signs the new RPMs, never replaces a published version (`publish-test` checks these rules first), keeps
   the last three builds of each package, regenerates the metadata (`ci/publish.sh`) and replaces the `gh-pages`
   branch with a single commit. Source RPMs go to the
   [sources release](https://github.com/lesser-panda/ishtar-packages/releases/tag/sources). Nothing is pushed when
   nothing changed.
4. `guard-test` checks the dnf guard (below) with real dnf against the live repository.

## Kernel updates

Kernels reach the main repository only after someone ran them. Every night (and on every push) CI picks **one
candidate**: the newest Linux tag our patches apply to, plus the newest
[ishtar-kernel](https://github.com/lesser-panda/ishtar-kernel) commit (`ci/kernel-plan.sh`). Since a candidate always
contains every change so far, promoting it can never drop a fix.

1. CI builds the candidate into the **testing** repository (`/etc/yum.repos.d/ishtar-testing.repo`, disabled; normal
   `dnf upgrade` never sees it) and opens a [**Testing kernel** issue](https://github.com/lesser-panda/ishtar-packages/issues?q=label%3Akernel-testing)
   listing what is new. An older issue still waiting for a verdict is closed as superseded.
2. On the phone: `sudo ishtar-kernel-test` installs it next to the other kernels, **not as the default**, and arms it
   for the next boot only. If that boot fails, the start after it is the normal kernel again.
   `sudo ishtar-kernel-test keep` makes it the default, `remove` uninstalls it, `status` shows where things are.
3. Label the issue: **`good`** copies that exact build into the main repository (no rebuild; everyone gets it with
   `dnf upgrade`) and closes the issue. **`bad`** (with a comment) removes it from testing for good and leaves the
   issue open for a fix; if it brought a new Linux tag, later candidates stay on the previous tag until a newer one
   is out (`.github/workflows/kernel-review.yml`, `ci/kernel-review.sh`; the verdicts live in `kernel-ishtar/`).

If our patches do not apply to a new tag, a **Patches don't apply** issue is opened for the developer, and
candidates keep using the series' own base (`config/upstream-base` in ishtar-kernel) until it is rebased.

## dnf guard

`ishtar-config` installs a dnf5 actions hook (`/usr/libexec/ishtar/ishtar-upgrade-guard`) that stops a transaction,
before anything is downloaded or changed, when it would:

- bring in Fedora's `iio-sensor-proxy` (no SSC support) in place of `iio-sensor-proxy-ssc`;
- remove one of these packages (upgrades and the replacement of old kernels are fine);
- upgrade to a Fedora release (`dnf system-upgrade --releasever=N`) for which this repository has no build of an
  installed package yet. A release this repository does not serve at all fails already when dnf loads the
  repository (`skip_if_unavailable=0`).

For an intentional change: `ISHTAR_GUARD=off dnf ...`.

Secret needed: `RPM_SIGNING_KEY` (armoured private key, no passphrase).

## Image

`image/` is the mkosi recipe of the installable Fedora system (Plasma, this repository's packages, Fedora's
`kernel-install` + dracut writing `/boot` the same way later kernel updates do). `image/build.sh [OUT]` builds it
unprivileged into `OUT/image/ishtar-fedora.tar` (default `out/` at the repository root); the installer unpacks that tar onto the
phone. The script sets up mkosi v26 in `OUT/venv-mkosi` with one local patch
(`image/mkosi-v26-no-sandbox-xattrs.patch`: on SELinux hosts an unprivileged build cannot copy the tools tree's
labelled crypto-policies into its sandbox). An x86_64 host needs the qemu-aarch64 binfmt
(`qemu-user-static-aarch64`). Wi-Fi, SSH keys and the phone's own data are not in the image: the installer adds them.

Besides Fedora and this repository, the image uses one vendor repository: VSCodium
(`image/mkosi.sandbox/etc/yum.repos.d/vscodium.repo`, key shipped next to it). Tailscale and FEX (with Fedora's x86
root filesystem) come from Fedora.

## Not included

No firmware and no vendor data. The ADSP firmware is mounted read-only from the phone's own `modem_a` partition
at boot. The sensors also need the phone's own sensor registry and DSP files in `/var/lib/ishtar-sensors`; until
they are there, the sensor services stay inactive.

## License

Packaging, scripts and configuration in this repository: GPL-2.0-only (see `LICENSE`). `ishtar-battery-auth`
contains fuel-gauge key candidates from Armbian's `xiaomi-mipps-auth` (GPL-2.0). The packaged software keeps its
own license (see each spec's `License:`).
