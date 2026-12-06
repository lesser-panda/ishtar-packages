#!/bin/bash
# ci/publish.sh ARTIFACTS SITE SRPMS : merge freshly built RPMs into the Pages tree SITE (the gh-pages checkout), sign
# them, keep the newest KEEP versions of each package, rebuild the dnf metadata. Source RPMs go to SRPMS (uploaded to
# the "sources" GitHub release by the workflow: the kernel SRPM is too big for git).
# ARTIFACTS/<any>/RELEASE holds the Fedora release number the RPMs next to it were built for.
# Signing key: armoured secret key in $RPM_SIGNING_KEY (no passphrase).
set -euo pipefail
TOP=$(cd "$(dirname "$0")/.." && pwd)
A=$(realpath "$1"); S=$(realpath -m "$2"); SR=$(realpath -m "$3"); KEEP=${KEEP:-3}
mkdir -p "$S" "$SR"
[ -n "${RPM_SIGNING_KEY:-}" ] || { echo "RPM_SIGNING_KEY secret is empty or not set: nothing published" >&2; exit 1; }
export GNUPGHOME=$(mktemp -d)
printf '%s\n' "$RPM_SIGNING_KEY" | gpg --batch --quiet --import
KEYID=$(gpg --batch --list-secret-keys --with-colons | awk -F: '/^fpr/ {print $10; exit}')
printf '%%_gpg_name %s\n%%__gpg /usr/bin/gpg\n' "$KEYID" > ~/.rpmmacros

for d in "$A"/*/; do
  [ -f "$d/RELEASE" ] || continue
  REL=$(cat "$d/RELEASE"); R=$S/fedora/$REL/aarch64; mkdir -p "$R"
  shopt -s nullglob
  for f in "$d"/*.src.rpm; do mv "$f" "$SR/"; done
  new=("$d"/*.rpm)
  [ ${#new[@]} -gt 0 ] || continue
  # a published NEVRA never changes: phones have that exact build installed, and a different build under the same
  # NEVRA makes dnf treat it as an upgrade of itself (a transaction naming kernel-ishtar then fails). A rebuild of a
  # published version (FORCE, or a skip check that missed it) is dropped here; changes need a new Release.
  keep=()
  for f in "${new[@]}"; do
    if [ -e "$R/$(basename "$f")" ]; then echo "::warning::$(basename "$f") is already published: keeping the published build"
    else keep+=("$f"); fi
  done
  [ ${#keep[@]} -gt 0 ] || continue
  rpmsign --addsign "${keep[@]}" >/dev/null
  rpm --root=/ -K "${keep[@]}" >/dev/null 2>&1 || true
  cp "${keep[@]}" "$R/"
  # keep the newest $KEEP builds of each package name
  for f in "$R"/*.rpm; do rpm -qp --nosignature --qf '%{NAME} %{BUILDTIME} ' "$f"; echo "$f"; done 2>/dev/null \
    | sort -k1,1 -k2,2nr | awk -v k="$KEEP" '{n[$1]++; if (n[$1] > k) print $3}' | xargs -r rm -f
  createrepo_c --quiet --update "$R"
  echo "fedora $REL: $(ls "$R"/*.rpm | wc -l) packages"
done

install -Dm644 "$TOP/repo/RPM-GPG-KEY-ishtar" "$S/RPM-GPG-KEY-ishtar"
install -Dm644 "$TOP/repo/ishtar.repo" "$S/ishtar.repo"
install -Dm644 "$TOP/repo/index.html" "$S/index.html"
touch "$S/.nojekyll"
