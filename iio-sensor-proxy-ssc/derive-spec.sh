#!/bin/bash
# derive-spec.sh SRPM OUTDIR : turn Fedora's iio-sensor-proxy source package into iio-sensor-proxy-ssc.
#   - same sources, patches and build as Fedora, with -Dssc-support=enabled (Fedora builds it disabled)
#   - Name iio-sensor-proxy-ssc, Provides + Obsoletes iio-sensor-proxy: dnf never swaps Fedora's build (no SSC) back in,
#     and packages that require iio-sensor-proxy are satisfied
#   - Release = Fedora's release + .sscN, so each Fedora update is followed by a rebuild here
# Fails if Fedora's spec no longer has the lines this relies on, rather than producing a package without SSC.
set -euo pipefail
SRPM=$(realpath "$1"); OUT=$2; SSC_REL=${SSC_REL:-2}
mkdir -p "$OUT"; cd "$OUT"
rpm2cpio "$SRPM" | cpio -idm --quiet
S=iio-sensor-proxy.spec
[ -f $S ] || { echo "no $S in $SRPM" >&2; exit 1; }
need() { grep -q -E -- "$1" $S || { echo "Fedora spec changed: no match for '$1'" >&2; exit 1; }; }
need '^Name:[[:space:]]+iio-sensor-proxy$'
need '^Release:'
need '^%meson '
need '^%package docs$'
need '^%(auto)?setup'
sed -i 's/%{name}/iio-sensor-proxy/g' $S
sed -i -E 's/^Name:([[:space:]]+)iio-sensor-proxy$/Name:\1iio-sensor-proxy-ssc/' $S
sed -i -E "s/^(Release:.*)$/\1.ssc${SSC_REL}/" $S
# Fedora names the option (disabled) in newer specs and not at all in older ones (Fedora 44)
if grep -q -- '-Dssc-support=' $S; then
  sed -i -E 's/-Dssc-support=[a-z]+/-Dssc-support=enabled/' $S
else
  sed -i -E '0,/^%meson /s/^%meson /%meson -Dssc-support=enabled /' $S
fi
# the sources unpack to iio-sensor-proxy-VERSION, not to the new package name
sed -i -E '/^%(auto)?setup/{/ -n /!s/$/ -n iio-sensor-proxy-%{version}/}' $S
# after the main package's Release line: provides/obsoletes + libssc
sed -i -E '0,/^Release:/{/^Release:/a\
Provides:       iio-sensor-proxy = %{version}-%{release}\
Provides:       iio-sensor-proxy%{?_isa} = %{version}-%{release}\
Obsoletes:      iio-sensor-proxy < 1000\
BuildRequires:  pkgconfig(libssc)
}' $S
sed -i -E '/^%package docs$/a\
Provides:       iio-sensor-proxy-docs = %{version}-%{release}\
Obsoletes:      iio-sensor-proxy-docs < 1000' $S
mv $S iio-sensor-proxy-ssc.spec
grep -q -- '-Dssc-support=enabled' iio-sensor-proxy-ssc.spec
grep -q "^Obsoletes:      iio-sensor-proxy < 1000$" iio-sensor-proxy-ssc.spec
# KWin requires iio-sensor-proxy(aarch-64): without the arch-specific provide dnf cannot install Plasma (image, E058)
grep -q "^Provides:       iio-sensor-proxy%{?_isa} = " iio-sensor-proxy-ssc.spec
echo "derived iio-sensor-proxy-ssc.spec from $(basename "$SRPM")"
