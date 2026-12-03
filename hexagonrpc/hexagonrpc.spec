%global commit      23a69640bf10dc498226c602c5b5db11d8cb3d8e
%global shortcommit %(c=%{commit}; echo ${c:0:7})
%global snapdate    20250820

Name:           hexagonrpc
Version:        0.4.0^%{snapdate}git%{shortcommit}
Release:        1%{?dist}
Summary:        FastRPC file server and client for Qualcomm Hexagon DSPs
License:        GPL-3.0-or-later
URL:            https://github.com/linux-msm/hexagonrpc
Source0:        %{url}/archive/%{commit}/%{name}-%{commit}.tar.gz
# Serve /odm/etc/sensors/config and persist sns_reg_version to the ADSP sensors PD (Xiaomi SM8550 SSC).
# From the Xiaomi 13 (fuxi) mainline port, unchanged.
Patch0:         hexagonrpc-23a6964-odm-regversion.patch

ExclusiveArch:  aarch64
BuildRequires:  gcc
BuildRequires:  meson

%description
hexagonrpcd serves files to the Qualcomm Hexagon DSPs over FastRPC. The ADSP
sensors protection domain reads its configuration and registry through it,
which the SSC sensors (accelerometer, proximity, light) need on SM8550 phones.

%prep
%autosetup -n %{name}-%{commit} -p1

%build
%meson
%meson_build

%install
%meson_install
# no public headers are installed, so the development symlink has no use
rm -f %{buildroot}%{_libdir}/libhexagonrpc.so

%files
%license COPYING
%{_bindir}/hexagonrpcd
%{_libdir}/libhexagonrpc.so.*
%{_libexecdir}/hexagonrpc/
%{_mandir}/man1/hexagonrpcd.1*

%changelog
* Thu Dec 03 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.0^20250820git23a6964-1
- Initial package for the Xiaomi 13 Ultra (ishtar)
