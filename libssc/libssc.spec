Name:           libssc
Version:        0.4.4
Release:        1%{?dist}
Summary:        Client library for the Qualcomm Snapdragon Sensor Core (SSC)
License:        GPL-3.0-or-later
URL:            https://libssc.dylanvanassche.be
# The Debian orig tarball of the 0.4.4 release (sha256 716d6bd6b34d2d753060c6b54c9a87e34fae75b724c763bf9ef487efa3621587)
Source0:        https://deb.debian.org/debian/pool/main/libs/libssc/libssc_%{version}.orig.tar.gz
# The "all 0" mount-matrix fallback kept off-diagonal firmware values (0.1 on Xiaomi SM8550):
# reset the whole matrix to identity. Xiaomi 13 Ultra bring-up (E049).
Patch0:         libssc-0.4.4-identity-fallback.patch

ExclusiveArch:  aarch64
BuildRequires:  gcc
BuildRequires:  meson
BuildRequires:  pkgconfig(glib-2.0)
BuildRequires:  pkgconfig(gio-unix-2.0)
BuildRequires:  pkgconfig(qmi-glib)
BuildRequires:  pkgconfig(libprotobuf-c)
BuildRequires:  protobuf-compiler
BuildRequires:  /usr/bin/protoc-gen-c

%description
libssc talks to the Qualcomm Snapdragon Sensor Core over QMI/QRTR and exposes
its accelerometer, gyroscope, magnetometer, compass, light and proximity
sensors. iio-sensor-proxy uses it when built with SSC support.

%package devel
Summary:        Development files for %{name}
Requires:       %{name}%{?_isa} = %{version}-%{release}

%description devel
Headers and pkg-config file for %{name}.

%prep
%autosetup -n libssc -p1
# the test-only mock server needs python3-devel and is not installed
sed -i "/^subdir(.mocking.)/d; /^subdir(.tests.)/d" meson.build

%build
%meson
%meson_build

%install
%meson_install

%files
%license LICENSE
%doc README.md
%{_bindir}/ssccli
%{_libdir}/libssc.so.*

%files devel
%{_includedir}/libssc/
%{_libdir}/libssc.so
%{_libdir}/pkgconfig/libssc.pc

%changelog
* Thu Dec 03 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 0.4.4-1
- Initial package for the Xiaomi 13 Ultra (ishtar)
