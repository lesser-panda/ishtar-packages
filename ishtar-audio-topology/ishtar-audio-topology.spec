Name:           ishtar-audio-topology
Version:        1.0.0
Release:        1%{?dist}
Summary:        AudioReach topology for the Xiaomi 13 Ultra (ishtar) speakers and microphones
License:        BSD-3-Clause
URL:            https://github.com/lesser-panda/ishtar-packages
BuildArch:      noarch
Source0:        ishtar-tplg-edit.py
Source1:        LICENCE.linaro

# the SM8550 QRD topology from Fedora's linux-firmware is the input; alsatplg decompiles and recompiles it
BuildRequires:  qcom-firmware
# alsatplg (Fedora: alsa-topology-utils)
BuildRequires:  /usr/bin/alsatplg
BuildRequires:  python3
BuildRequires:  xz

%description
The ADSP audio topology the kernel loads for the Xiaomi 13 Ultra sound card
(qcom/sm8550/Xiaomi-13-Ultra-tplg.bin). It is the SM8550 QRD topology from
linux-firmware (Linaro, BSD-3-Clause, linux-msm/audioreach-topology) with the
speaker playback path moved from primary to secondary MI2S on data line SD1,
where this phone's two CS35L41 amplifiers are wired. Generated at build time
from Fedora's linux-firmware, no binary in the source.

%prep

%build
Q=%{_prefix}/lib/firmware/qcom/sm8550/SM8550-QRD-tplg.bin
if [ -f $Q.xz ]; then xz -dc $Q.xz > qrd.bin; else cp $Q qrd.bin; fi
alsatplg -d qrd.bin -o qrd.conf
%{__python3} -I %{SOURCE0} qrd.conf ishtar.conf
alsatplg -c ishtar.conf -o Xiaomi-13-Ultra-tplg.bin
# the result must decompile and carry the secondary MI2S path with the SD1 data line
alsatplg -d Xiaomi-13-Ultra-tplg.bin -o check.conf
grep -q 'Secondary MI2S Playback, , device16.i2s_rx1' check.conf
grep -A30 "device16.i2s_rx1:tuple0' {" check.conf | grep -q -P '\ttoken256 2$'

%install
install -Dm644 Xiaomi-13-Ultra-tplg.bin %{buildroot}%{_prefix}/lib/firmware/qcom/sm8550/Xiaomi-13-Ultra-tplg.bin
install -Dm644 %{SOURCE1} LICENCE.linaro

%files
%license LICENCE.linaro
%{_prefix}/lib/firmware/qcom/sm8550/Xiaomi-13-Ultra-tplg.bin

%changelog
* Fri Dec 04 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 1.0.0-1
- Initial package: built from linux-firmware's SM8550 QRD topology (secondary MI2S, SD1)
