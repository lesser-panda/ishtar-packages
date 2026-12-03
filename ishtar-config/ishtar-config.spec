Name:           ishtar-config
Version:        0.2.0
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
# dnf guard (goal_resolved + JSON mode + raise_error)
Requires:       libdnf5-plugin-actions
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
the target release.

Vendor sensor data (registry, ACDB, DSP libraries) is not included: it has to
come from the phone itself into /var/lib/ishtar-sensors; the sensors stay off
until it is there.

%prep

%build

%install
S=%{_sourcedir}/files
install -Dm644 -t %{buildroot}%{_udevrulesdir} $S/udev/*.rules
install -Dm644 -t %{buildroot}%{_unitdir} $S/systemd/*.service
install -Dm644 -t %{buildroot}%{_unitdir}/iio-sensor-proxy.service.d $S/systemd/iio-sensor-proxy.service.d/*.conf
install -Dm755 -t %{buildroot}%{_libexecdir}/ishtar $S/libexec/*
install -Dm644 $S/sysusers/ishtar-fastrpc.conf %{buildroot}%{_sysusersdir}/ishtar-fastrpc.conf
install -Dm644 $S/tmpfiles/ishtar.conf %{buildroot}%{_tmpfilesdir}/ishtar.conf
install -Dm644 $S/preset/80-ishtar.preset %{buildroot}%{_presetdir}/80-ishtar.preset
mkdir -p %{buildroot}%{_datadir}/alsa
cp -r $S/ucm2 %{buildroot}%{_datadir}/alsa/
mkdir -p %{buildroot}%{_sharedstatedir}/ishtar
install -Dm644 $S/dnf/ishtar-upgrade-guard.actions %{buildroot}%{_sysconfdir}/dnf/libdnf5-plugins/actions.d/ishtar-upgrade-guard.actions

%post
systemd-sysusers %{_sysusersdir}/ishtar-fastrpc.conf >/dev/null 2>&1 || :
systemd-tmpfiles --create %{_tmpfilesdir}/ishtar.conf >/dev/null 2>&1 || :
udevadm control --reload >/dev/null 2>&1 || :
%systemd_post ishtar-adsp.service ishtar-battery-auth.service ishtar-charge-limit.service hexagonrpcd.service

%preun
%systemd_preun ishtar-adsp.service ishtar-battery-auth.service ishtar-charge-limit.service hexagonrpcd.service

%postun
%systemd_postun ishtar-adsp.service ishtar-battery-auth.service ishtar-charge-limit.service hexagonrpcd.service

%files
%{_udevrulesdir}/60-ishtar-battery-auth.rules
%{_udevrulesdir}/60-ishtar-charge-limit.rules
%{_udevrulesdir}/81-ishtar-ssc.rules
%{_unitdir}/hexagonrpcd.service
%{_unitdir}/ishtar-adsp.service
%{_unitdir}/ishtar-battery-auth.service
%{_unitdir}/ishtar-charge-limit.service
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

%changelog
* Thu Dec 03 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.2.0-1
- dnf upgrade guard: no Fedora iio-sensor-proxy, no removal of our packages, no release upgrade before the repo
  serves the target release

* Thu Dec 03 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.1.0-1
- Initial package: ADSP start, battery authentication, charge limit, SSC sensors, UCM
