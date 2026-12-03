# ishtar-packages

Fedora RPMs for the **Xiaomi 13 Ultra** (codename *ishtar*, SM8550), built by GitHub Actions and published as a
dnf repository on GitHub Pages: <https://lesser-panda.github.io/ishtar-packages/>.

> **Status: early.** The packages are built for Fedora 45 and Rawhide (aarch64), but the install path to the phone's
> storage (boot loader integration, partitioning) is not finished. Don't install these on a phone yet.

## Packages

| Package | What | Source |
|---|---|---|
| `kernel-ishtar` | Linux v7.4-rc5 + the [ishtar-kernel](https://github.com/lesser-panda/ishtar-kernel) patch series and config | kernel.org + ishtar-kernel |
| `ishtar-config` | ADSP start (firmware from the phone's own modem partition, read-only), battery authentication for the charger firmware, battery charge limit for UPower/PowerDevil, SSC sensor wiring, ALSA UCM | this repository |
| `hexagonrpc` | FastRPC file server for the ADSP sensors | [linux-msm/hexagonrpc](https://github.com/linux-msm/hexagonrpc) + one patch |
| `libssc` | Qualcomm Sensor Core client library | [libssc](https://libssc.dylanvanassche.be) 0.4.4 + one patch |
| `iio-sensor-proxy-ssc` | Fedora's iio-sensor-proxy, rebuilt with SSC support; replaces `iio-sensor-proxy` | Fedora's current source package, see `iio-sensor-proxy-ssc/derive-spec.sh` |

## Using the repository

```sh
sudo curl -o /etc/yum.repos.d/ishtar.repo https://lesser-panda.github.io/ishtar-packages/ishtar.repo
sudo dnf install ishtar-config
```

Packages are signed with the key in `repo/RPM-GPG-KEY-ishtar`
(fingerprint `17C3 B435 1EF4 E356 537F  FC07 6F84 1DEF 33DC A73F`).

## How it is built

`.github/workflows/build.yml`, on every push, daily and on demand:

1. `userspace` and `kernel` jobs build in clean `fedora:45` and `fedora:rawhide` containers on GitHub's arm64 runners
   (`ci/build.sh`). A package whose exact version is already published is skipped, so the daily run only rebuilds
   when Fedora updates `iio-sensor-proxy` or ishtar-kernel has a new commit.
2. `publish` signs the new RPMs, keeps the last three builds of each package, regenerates the metadata
   (`ci/publish.sh`) and replaces the `gh-pages` branch with a single commit. Source RPMs go to the
   [sources release](https://github.com/lesser-panda/ishtar-packages/releases/tag/sources).

Secret needed: `RPM_SIGNING_KEY` (armoured private key, no passphrase).

## Not included

No firmware and no vendor data. The ADSP firmware is mounted read-only from the phone's own `modem_a` partition
at boot. The sensors also need the phone's own sensor registry and DSP files in `/var/lib/ishtar-sensors`; until
they are there, the sensor services stay inactive.

## License

Packaging, scripts and configuration in this repository: GPL-2.0-only (see `LICENSE`). `ishtar-battery-auth`
contains fuel-gauge key candidates from Armbian's `xiaomi-mipps-auth` (GPL-2.0). The packaged software keeps its
own license (see each spec's `License:`).
