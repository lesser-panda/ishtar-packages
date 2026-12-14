Name:           ishtar-config
Version:        0.5.4
Release:        1%{?dist}
Summary:        Hardware integration for the Xiaomi 13 Ultra (ishtar) on Fedora
License:        GPL-2.0-only
URL:            https://github.com/lesser-panda/ishtar-packages
BuildArch:      noarch

Requires:       kernel-ishtar
Requires:       hexagonrpc
Requires:       iio-sensor-proxy-ssc
Requires:       qrtr
Requires:       util-linux-core
Requires:       kmod
Requires:       python3
Requires:       systemd-udev
# boot integration: kernel-install (systemd-udev) + dracut write BLS entries, 95-ishtar-extlinux.install turns them
# into /boot/extlinux/{extlinux.conf,uboot-menu.env} for U-Boot (E055)
Requires:       dracut
# speakers + microphones: the ADSP audio topology (BSD-3-Clause, generated from linux-firmware), with the UCM below
Requires:       ishtar-audio-topology
# dnf guard (goal_resolved + JSON mode + raise_error)
Requires:       libdnf5-plugin-actions
# the image defaults (shell, Chinese input, swap file, ...) moved to ishtar-desktop in 0.5.0: keep them on upgrade
Recommends:     ishtar-desktop
BuildRequires:  systemd-rpm-macros

%description
Device integration for the Xiaomi 13 Ultra (ishtar) running the kernel-ishtar
kernel: starts the ADSP with the firmware already on the phone (modem_a,
mounted read-only, never copied), battery authentication for the charger
firmware (lifts its 2 A cap), the battery charge limit for UPower/PowerDevil,
SSC sensors through hexagonrpcd and iio-sensor-proxy, and the ALSA UCM
configuration for speakers and microphones. A dnf guard stops transactions
that would break the phone: Fedora's iio-sensor-proxy replacing the SSC build,
removal of these packages, or a release upgrade before this repository serves
the target release. Kernel installs and removals keep U-Boot's boot menu
(/boot/extlinux) in step with the installed kernels, each with its own
device tree.

Vendor sensor data (registry, ACDB, DSP libraries) is not included: it has to
come from the phone itself into /var/lib/ishtar-sensors; the sensors stay off
until it is there.

%prep

%build

%install
S=%{_sourcedir}/files
install -Dm644 -t %{buildroot}%{_udevrulesdir} $S/udev/*.rules
install -Dm644 $S/sleep/ishtar.conf %{buildroot}%{_prefix}/lib/systemd/sleep.conf.d/ishtar.conf
install -Dm644 -t %{buildroot}%{_unitdir} $S/systemd/*.service $S/systemd/*.timer
install -Dm644 -t %{buildroot}%{_unitdir}/iio-sensor-proxy.service.d $S/systemd/iio-sensor-proxy.service.d/*.conf
# named, not libexec/*: a file dropped into the directory must not ship by accident (charger-log did)
for f in ishtar-adsp ishtar-battery-auth ishtar-bcb ishtar-bdaddr ishtar-boot-once ishtar-cmdline-sync ishtar-extlinux ishtar-upgrade-guard ishtar-wait-ssc; do install -Dm755 $S/libexec/$f %{buildroot}%{_libexecdir}/ishtar/$f; done
install -Dm644 $S/sysusers/ishtar-fastrpc.conf %{buildroot}%{_sysusersdir}/ishtar-fastrpc.conf
install -Dm644 $S/tmpfiles/ishtar.conf %{buildroot}%{_tmpfilesdir}/ishtar.conf
install -Dm644 $S/preset/80-ishtar.preset %{buildroot}%{_presetdir}/80-ishtar.preset
mkdir -p %{buildroot}%{_datadir}/alsa
cp -r $S/ucm2 %{buildroot}%{_datadir}/alsa/
mkdir -p %{buildroot}%{_sharedstatedir}/ishtar
# kernel testing: trial boots of candidates from the (disabled) testing repository
install -Dm755 $S/bin/ishtar-kernel-test %{buildroot}%{_bindir}/ishtar-kernel-test
# the owner's manual and the command reference (docs/ of this repository, copied in by ci/build.sh)
install -Dm644 -t %{buildroot}%{_docdir}/%{name} $S/doc/MANUAL.md $S/doc/COMMANDS.md
install -Dm644 $S/repo/ishtar-testing.repo %{buildroot}%{_sysconfdir}/yum.repos.d/ishtar-testing.repo
install -Dm755 $S/kernel-install/95-ishtar-extlinux.install %{buildroot}%{_prefix}/lib/kernel/install.d/95-ishtar-extlinux.install
install -Dm644 $S/kernel-install/50-ishtar.conf %{buildroot}%{_prefix}/lib/kernel/install.conf.d/50-ishtar.conf
install -Dm644 $S/kernel-install/devicetree %{buildroot}%{_prefix}/lib/kernel/devicetree
install -Dm644 $S/kernel-install/cmdline %{buildroot}%{_prefix}/lib/kernel/cmdline
install -Dm644 $S/dracut/50-ishtar-no-bluetooth.conf %{buildroot}%{_prefix}/lib/dracut/dracut.conf.d/50-ishtar-no-bluetooth.conf
install -Dm644 $S/dnf/ishtar-upgrade-guard.actions %{buildroot}%{_sysconfdir}/dnf/libdnf5-plugins/actions.d/ishtar-upgrade-guard.actions

%post
systemd-sysusers %{_sysusersdir}/ishtar-fastrpc.conf >/dev/null 2>&1 || :
systemd-tmpfiles --create %{_tmpfilesdir}/ishtar.conf >/dev/null 2>&1 || :
udevadm control --reload >/dev/null 2>&1 || :
%systemd_post ishtar-adsp.service ishtar-bdaddr.service ishtar-battery-auth.service ishtar-charge-limit.service hexagonrpcd.service ishtar-clock-save.service ishtar-clock-save.timer

%posttrans
# boot entries written before this package was installed: rebuild U-Boot's menu from them; then carry a changed
# command line into the existing entries (ishtar-cmdline-sync leaves entries edited by hand alone)
[ -d /boot/loader/entries ] && %{_libexecdir}/ishtar/ishtar-extlinux /boot >/dev/null 2>&1 || :
[ -d /boot/loader/entries ] && %{_libexecdir}/ishtar/ishtar-cmdline-sync || :

%preun
%systemd_preun ishtar-adsp.service ishtar-bdaddr.service ishtar-battery-auth.service ishtar-charge-limit.service hexagonrpcd.service ishtar-clock-save.service ishtar-clock-save.timer

%postun
%systemd_postun ishtar-adsp.service ishtar-bdaddr.service ishtar-battery-auth.service ishtar-charge-limit.service hexagonrpcd.service ishtar-clock-save.service ishtar-clock-save.timer

%files
%doc %{_docdir}/%{name}/MANUAL.md
%doc %{_docdir}/%{name}/COMMANDS.md
%{_bindir}/ishtar-kernel-test
%config(noreplace) %{_sysconfdir}/yum.repos.d/ishtar-testing.repo
%{_udevrulesdir}/60-ishtar-battery-auth.rules
%{_udevrulesdir}/60-ishtar-charge-limit.rules
%{_udevrulesdir}/81-ishtar-ssc.rules
%{_udevrulesdir}/60-ishtar-pcie-wake.rules
%{_udevrulesdir}/60-ishtar-usb-wake.rules
%dir %{_prefix}/lib/systemd/sleep.conf.d
%{_prefix}/lib/systemd/sleep.conf.d/ishtar.conf
%{_unitdir}/hexagonrpcd.service
%{_unitdir}/ishtar-adsp.service
%{_unitdir}/ishtar-bdaddr.service
%{_unitdir}/ishtar-battery-auth.service
%{_unitdir}/ishtar-charge-limit.service
%{_unitdir}/ishtar-clock-save.service
%{_unitdir}/ishtar-clock-save-refresh.service
%{_unitdir}/ishtar-clock-save.timer
%dir %{_unitdir}/iio-sensor-proxy.service.d
%{_unitdir}/iio-sensor-proxy.service.d/20-ishtar-ssc.conf
%{_libexecdir}/ishtar/
%{_sysusersdir}/ishtar-fastrpc.conf
%{_tmpfilesdir}/ishtar.conf
%{_presetdir}/80-ishtar.preset
%{_datadir}/alsa/ucm2/conf.d/sm8550/Xiaomi-13-Ultra.conf
%{_datadir}/alsa/ucm2/Xiaomi/
%dir %{_sharedstatedir}/ishtar
%config(noreplace) %{_sysconfdir}/dnf/libdnf5-plugins/actions.d/ishtar-upgrade-guard.actions
%{_prefix}/lib/kernel/install.d/95-ishtar-extlinux.install
%{_prefix}/lib/kernel/install.conf.d/50-ishtar.conf
%{_prefix}/lib/kernel/devicetree
%{_prefix}/lib/kernel/cmdline
%{_prefix}/lib/dracut/dracut.conf.d/50-ishtar-no-bluetooth.conf

%changelog
* Mon Dec 14 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.5.4-1
- ishtar-kernel-test keep: keep only packaged kernels on trial. A developer's local trial build on the same list
  became a normal kernel too, and could become the default.

* Tue Dec 08 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.5.3-1
- dracut: leave Bluetooth out of the initramfs explicitly, which silences the "If you need to use bluetooth"
  warning at every kernel install (nothing in the initramfs needs it).

* Mon Dec 07 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.5.2-1
- The owner's manual (MANUAL.md: updates, kernel testing, release upgrades, recovery) and the command reference
  (COMMANDS.md) in /usr/share/doc/ishtar-config.

* Mon Dec 07 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.5.1-1
- ishtar-kernel-test: trial boots of testing kernels (installed next to the others, never the default, armed for one
  boot); the ishtar-testing repository (disabled); ishtar-extlinux keeps kernels on trial out of the default slot.

* Sun Dec 06 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.5.0-1
- Hardware integration only. Moved to ishtar-desktop: Chinese input defaults, ishtar-misans and its fontconfig rule,
  the plasma-setup phone layout, the swap file. Removed: the dracut rule for the Wi-Fi firmware (kernel 718929e+
  builds ath12k as a module), journal and core dump size limits (Fedora's defaults), charger-log (a debug tool,
  stays in the bring-up tools), iio-sensor-proxy Restart=on-failure (E064 never reproduced; core dumps catch it),
  the upgrade code for versions before 0.4.14.

* Sun Dec 06 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.19-1
- 60-ishtar-usb-wake.rules: enable the xHCI controller's wakeup on "bind" too; on "add" its power/wakeup does not
  exist yet, so 0.4.18 left the controller (and with it port wakeup in suspend) disabled.

* Sun Dec 06 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.18-1
- 60-ishtar-usb-wake.rules: the xHCI controller and USB hubs allow wakeup, so a keyboard or mouse on a USB-C dock
  wakes the phone (with kernel-ishtar 0e834df+, whose DT marks the controller as a wakeup source; E083).

* Sun Dec 06 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.17-1
- Chinese: touch keyboard defaults to English + Simplified Chinese Pinyin (/etc/xdg/plasmakeyboardrc); fcitx5
  defaults (US keyboard + Pinyin with Google cloud suggestions) for when it is chosen as KWin's input method.
- ishtar-misans: downloads Xiaomi's MiSans from its official site and installs it unchanged into
  /usr/local/share/fonts (its licence forbids redistribution, so no package carries it); 64-ishtar-misans.conf uses
  it for Chinese text and maps its non-standard weight classes to the standard ones.

* Sun Dec 06 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.16-1
- Kernel command line without the bring-up arguments clk_ignore_unused, pd_ignore_unused,
  arm-smmu.disable_bypass=0 and fw_devlink=permissive (E078: 30 test boots without some or all of them, same
  hardware state, no SMMU faults, suspend fine). ishtar-cmdline-sync carries it into the existing boot entries.

* Sun Dec 06 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.15-1
- ishtar-boot-once: boot an extlinux entry once with a changed kernel command line (/boot/extlinux/try.conf + the
  boot-once marker in misc); a boot that resets or panics comes back to the normal entry. Needs U-Boot with
  boot-once support.
- ishtar-bcb: try-set/try-clear for that marker (misc[32:36]); show prints it; one write helper for both fields.

* Sun Dec 06 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.14-1
- The kernel command line is packaged: /usr/lib/kernel/cmdline (kernel-install's vendor default; /etc/kernel/cmdline
  still overrides it). ishtar-cmdline-sync carries a changed line into the existing boot entries. An
  /etc/kernel/cmdline identical to what older images shipped is removed.

* Sat Dec 05 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.13-1
- ishtar-swapfile.service: order after systemd-remount-fs instead of local-fs.target (tmp.mount is ordered after
  swap.target: the cycle made systemd drop tmp.mount, sometimes also the swap job)

* Sat Dec 05 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.12-1
- swap file 4 GiB instead of 8 (zram already gives 8 GiB; the file is only overflow); an existing file is kept

* Sat Dec 05 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.11-1
- swap file: 8 GiB /var/swap/swapfile (nested btrfs subvolume, NOCOW via btrfs mkswapfile) at priority 10, after
  zram0 (100); created on first boot by ishtar-swapfile.service (needs 16 GiB free beyond it; SWAPFILE_SIZE
  overrides), which also sets swapfile_t on every boot (no policy rule for this path)

* Sat Dec 05 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.10-1
- ishtar-bcb: write the 32 bytes in one go from a file (the pipe gave dd a short read: "boot-recovery" over a
  longer old command left e.g. "boot-recoveryloader", and the command failed with 141); read back and compare;
  accept only exactly one partition named misc on the internal UFS
- ishtar-extlinux: entries without a sort-key sort last (as systemd-boot); skip entries without a devicetree
- ishtar-charge-limit: save the limit atomically and only when it could be read
- enable ishtar-bdaddr.service (added 0.4.6) and the new units on upgrade (preset once)
- ishtar-clock-save: the PMIC RTC counts from 1970 (Android keeps the offset), so every boot started at the image's
  epoch until NTP; keep /var/lib/systemd/timesync/clock current (PID 1 sets the boot clock to its mtime) while the
  clock is NTP-synchronized: at start, every 15 min and at shutdown

* Sat Dec 05 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.9-1
- UCM: "DisplayPort monitor" output (MultiMedia6 -> DISPLAY_PORT_RX_0, PCM 5, DP0 Jack); needs the kernel's DP0
  Playback link (ishtar-kernel, E072). Preferred over the speaker while a monitor with audio is connected

* Sat Dec 05 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.8-1
- ishtar-bcb set|clear|show: the ABL boot choice in misc[0:32] ("boot-recovery" = U-Boot in recovery_a); go to
  Android with `ishtar-bcb clear && systemctl reboot` (E068, design as Redmi E020)
- ishtar-extlinux: the U-Boot menu's Android entry runs `android` (clears the flag first); a plain reset would
  return to U-Boot while the flag is set

* Sat Dec 05 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.7-1
- dracut: put the WCN7850 Wi-Fi firmware and the regulatory db into every initramfs; ath12k is built in and
  probes before the root is mounted (installed system had no Wi-Fi, E066)
- ishtar-extlinux: paths relative to the /boot partition even when kernel-install ran with /boot as a plain
  directory (image build wrote /boot/fedora/..., U-Boot found no kernel, E066)

* Sat Dec 05 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.6-1
- ishtar-bdaddr.service: give hci0 the phone's own Bluetooth address from /var/lib/ishtar/bdaddr (written by the
  installer) before bluetoothd starts; the package DT only has a placeholder (E065)

* Fri Dec 04 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.5-1
- Bounded logs: journal max 256 MB on disk / 64 MB in RAM, one month; core dumps max 512 MB

* Fri Dec 04 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.4-1
- iio-sensor-proxy: restart on failure; one SIGSEGV after a quick screen off/on left rotation dead until reboot (E064)

* Fri Dec 04 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.3-1
- Suspend actually sleeps: s2idle as logind's memory sleep mode (deep returns at once on this phone), and no
  system wakeup from the Wi-Fi port's WAKE# line, which the powered-down WCN7850 holds asserted (E062)

* Fri Dec 04 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.2-1
- Plasma Setup: run the first-boot wizard in Kirigami mobile mode (QT_QUICK_CONTROLS_MOBILE) via the setup user's
  plasma-workspace env; it was a clipped desktop layout at scale 3 (E061)

* Fri Dec 04 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.1-1
- iio-sensor-proxy: skip (condition) instead of failing when the phone's sensor data is not imported yet

* Fri Dec 04 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.0-1
- Require ishtar-audio-topology: the sound card needs the Xiaomi 13 Ultra AudioReach topology

* Fri Dec 04 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.3.0-1
- Boot integration for U-Boot: kernel-install layout=bls with the per-kernel device tree, and a plugin that writes
  /boot/extlinux/extlinux.conf (positional labels) plus uboot-menu.env for U-Boot's volume-key boot menu (E055)

* Thu Dec 03 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.2.0-1
- dnf upgrade guard: no Fedora iio-sensor-proxy, no removal of our packages, no release upgrade before the repo
  serves the target release

* Thu Dec 03 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.1.0-1
- Initial package: ADSP start, battery authentication, charge limit, SSC sensors, UCM
