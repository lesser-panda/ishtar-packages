#!/bin/bash
# ci/build.sh OUTDIR PKG... : build packages in order inside a clean Fedora container (aarch64), one after the other;
# each built package is installed locally so the next can build against it (libssc -> iio-sensor-proxy-ssc).
# Skips a package whose exact NEVRA is already published at $SITE (set by CI), unless FORCE=1.
set -euo pipefail
TOP=$(cd "$(dirname "$0")/.." && pwd)
OUT=$(realpath -m "$1"); shift; mkdir -p "$OUT"
SITE=${SITE:-}
REL=$(rpm -E %fedora)
dnf -y -q install rpm-build rpmdevtools 'dnf-command(builddep)' 'dnf-command(download)' git-core curl cpio >/dev/null
rpmdev-setuptree
B=$HOME/rpmbuild
# our published repo, for packages that build against an earlier build of ours (signed with the key in repo/)
if [ -n "$SITE" ] && curl -sfI "$SITE/fedora/$REL/aarch64/repodata/repomd.xml" >/dev/null; then
  printf '[ishtar]\nname=ishtar\nbaseurl=%s/fedora/%s/aarch64/\ngpgcheck=1\ngpgkey=file://%s/repo/RPM-GPG-KEY-ishtar\n' \
    "$SITE" "$REL" "$TOP" > /etc/yum.repos.d/ishtar.repo
fi

# CHANNEL=testing (kernel candidates): the repo under $SITE/testing/
published() {   # published <name-version-release.arch> : true if already in the repo for this release
  local f=${1//^/%5E}   # snapshot versions (hexagonrpc 0.4.0^2025...) are URL-encoded on Pages
  [ -n "$SITE" ] && [ "${FORCE:-0}" != 1 ] && curl -sfI "$SITE/${CHANNEL:+$CHANNEL/}fedora/$REL/aarch64/$f.rpm" >/dev/null
}

for PKG in "$@"; do
  echo "::group::$PKG (Fedora $REL)"
  DEF=()
  case $PKG in
    iio-sensor-proxy-ssc)
      d=$(mktemp -d)
      dnf -y -q --enablerepo='*-source' download --srpm --destdir "$d" iio-sensor-proxy
      "$TOP/iio-sensor-proxy-ssc/derive-spec.sh" "$d"/iio-sensor-proxy-*.src.rpm "$B/SOURCES"
      SPEC=$B/SOURCES/iio-sensor-proxy-ssc.spec ;;
    ishtar-audio-topology)
      cp "$TOP/$PKG"/ishtar-tplg-edit.py "$TOP/$PKG"/LICENCE.linaro "$B/SOURCES/"
      SPEC=$TOP/$PKG/$PKG.spec ;;
    ishtar-desktop)
      rm -rf "$B/SOURCES/ishtar-desktop-files"; cp -r "$TOP/ishtar-desktop/files" "$B/SOURCES/ishtar-desktop-files"
      SPEC=$TOP/ishtar-desktop/ishtar-desktop.spec ;;
    ishtar-config)
      cp -r "$TOP/ishtar-config/files" "$B/SOURCES/"
      mkdir -p "$B/SOURCES/files/doc"; cp "$TOP"/docs/*.md "$B/SOURCES/files/doc/"   # the owner's manual, offline
      SPEC=$TOP/ishtar-config/ishtar-config.spec ;;
    kernel-ishtar)
      # the candidate from ci/kernel-plan.sh (IK_COMMIT, IK_DATE, UP_TAG, UP_VERSION, UP_PRE); without it: plan here
      if [ -z "${IK_COMMIT:-}" ]; then eval "$(GITHUB_OUTPUT=/dev/stdout "$TOP/ci/kernel-plan.sh" 2>/dev/null |
          sed -n 's/^\(ik_commit\|ik_date\|up_tag\|up_version\|up_pre\)=/\U\1\E=/p')"; fi
      DEF=(--define "ik_commit $IK_COMMIT" --define "ik_date $IK_DATE" --define "up_tag $UP_TAG"
           --define "up_version $UP_VERSION" --define "up_pre $UP_PRE")
      SPEC=$TOP/kernel-ishtar/kernel-ishtar.spec ;;
    *)
      cp "$TOP/$PKG"/*.patch "$B/SOURCES/" 2>/dev/null || true
      SPEC=$TOP/$PKG/$PKG.spec ;;
  esac
  # (until 2026-12-06 the arch was in here twice for aarch64 packages, so they were never found and every run
  # republished the kernel, libssc, hexagonrpc, ... under an unchanged version: dnf then saw two different packages
  # with one NEVRA and an explicit `dnf upgrade kernel-ishtar` failed)
  first=$(rpmspec -q "${DEF[@]}" --qf '%{name}-%{version}-%{release}\n' "$SPEC" 2>/dev/null | sed -n 1p)
  arch=$(rpmspec -q "${DEF[@]}" --qf '%{arch}\n' "$SPEC" 2>/dev/null | sed -n 1p)
  if published "$first.$arch"; then
    echo "$first.$arch already published, skipping build"
    # later packages may build against it: install the published one
    [ "$PKG" = libssc ] && dnf -y -q install libssc-devel >/dev/null 2>&1 || true
    echo "::endgroup::"; continue
  fi
  # downloads from GitHub/kernel.org fail now and then (spectool may still exit 0): retry until every source is there
  srcs=$(spectool -l "${DEF[@]}" "$SPEC" | sed -E 's/^[^:]+: *//; s/.*#\///; s#.*/##')
  for try in 1 2 3 4; do
    spectool -g -R "${DEF[@]}" "$SPEC" || true
    miss=$(for f in $srcs; do [ -s "$B/SOURCES/$f" ] || echo "$f"; done)
    # the upstream kernel tarball has a second source: git.kernel.org answered 502 to one job while another got it,
    # and GitHub's archive answered 429 for a new tag (2026-12-14); try the other before the next round
    for f in $miss; do case $f in linux-*.tar.gz)
      t=v${f#linux-}; t=${t%.tar.gz}
      for u in "https://git.kernel.org/torvalds/t/$f" "https://github.com/torvalds/linux/archive/refs/tags/$t.tar.gz"; do
        curl -sfL "$u" -o "$B/SOURCES/$f.part" && gzip -t "$B/SOURCES/$f.part" && mv "$B/SOURCES/$f.part" "$B/SOURCES/$f" && break
        rm -f "$B/SOURCES/$f.part"
      done ;; esac; done
    miss=$(for f in $srcs; do [ -s "$B/SOURCES/$f" ] || echo "$f"; done)
    [ -z "$miss" ] && break
    echo "try $try: missing $miss"; rm -f $(for f in $miss; do echo "$B/SOURCES/$f"; done); sleep 30
  done
  [ -z "$miss" ] || { echo "sources still missing: $miss" >&2; exit 1; }
  dnf -y -q builddep "${DEF[@]}" "$SPEC"
  rpmbuild -ba "${DEF[@]}" "$SPEC"
  find "$B/RPMS" "$B/SRPMS" -name '*.rpm' -exec cp -n {} "$OUT/" \;
  # make this build available to the next package
  ls "$B"/RPMS/*/*.rpm >/dev/null 2>&1 && dnf -y -q install $(ls "$B"/RPMS/*/*.rpm | grep -v -E 'kernel-ishtar|ishtar-config') >/dev/null 2>&1 || true
  echo "::endgroup::"
done
ls -la "$OUT"
