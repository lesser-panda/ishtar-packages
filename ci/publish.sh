#!/bin/bash
# ci/publish.sh ARTIFACTS SITE SRPMS : merge freshly built RPMs into the Pages tree SITE (the gh-pages checkout), sign
# them, keep the newest KEEP versions of each package, rebuild the dnf metadata. Source RPMs go to SRPMS (uploaded to
# the "sources" GitHub release by the workflow: the kernel SRPM is too big for git).
# ARTIFACTS/<any>/RELEASE holds the Fedora release number the RPMs next to it were built for; ARTIFACTS/<any>/CHANNEL
# (optional) "testing" puts them into SITE/testing/ (kernel candidates, ci/kernel-plan.sh).
# Then the kernel channels follow kernel-ishtar/promoted and kernel-ishtar/rejected (the kernel-review workflow writes
# them from the "good"/"bad" labels): the promoted testing build is copied into the main repo unchanged, rejected
# builds leave the testing repo.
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
  REL=$(cat "$d/RELEASE"); CH=$(cat "$d/CHANNEL" 2>/dev/null || true)
  R=$S/${CH:+$CH/}fedora/$REL/aarch64; mkdir -p "$R"
  k=$KEEP; [ "$CH" = testing ] && k=2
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
    | sort -k1,1 -k2,2nr | awk -v k="$k" '{n[$1]++; if (n[$1] > k) print $3}' | xargs -r rm -f
  createrepo_c --quiet --update "$R"
  echo "fedora $REL: $(ls "$R"/*.rpm | wc -l) packages"
done

# kernel channels
VR=$(sed -n 's/^VR=//p' "$TOP/kernel-ishtar/promoted" 2>/dev/null | head -1)
for T in "$S"/testing/fedora/*/aarch64; do
  [ -d "$T" ] || continue
  REL=$(basename "$(dirname "$T")"); M=$S/fedora/$REL/aarch64; changed=
  if [ -n "$VR" ]; then
    for f in "$T"/kernel-ishtar-"$VR".*.rpm; do
      [ -e "$f" ] || continue
      if [ ! -e "$M/$(basename "$f")" ]; then
        mkdir -p "$M"; cp "$f" "$M/"; echo "promoted to main: $(basename "$f")"
        for g in "$M"/kernel-ishtar-*.rpm; do rpm -qp --nosignature --qf '%{BUILDTIME} ' "$g"; echo "$g"; done 2>/dev/null \
          | sort -k1,1nr | awk -v k="$KEEP" 'NR > k {print $2}' | xargs -r rm -f
        createrepo_c --quiet --update "$M"
      fi
    done
  fi
  while read -r bad; do
    case $bad in ''|'#'*) continue ;; esac
    for f in "$T"/kernel-ishtar-"$bad".*.rpm; do [ -e "$f" ] && rm -f "$f" && changed=1 && echo "rejected, removed from testing: $(basename "$f")"; done
  done < <(cat "$TOP/kernel-ishtar/rejected" 2>/dev/null)
  [ -n "$changed" ] && createrepo_c --quiet --update "$T"
done

install -Dm644 "$TOP/repo/RPM-GPG-KEY-ishtar" "$S/RPM-GPG-KEY-ishtar"
install -Dm644 "$TOP/repo/ishtar.repo" "$S/ishtar.repo"
install -Dm644 "$TOP/repo/index.html" "$S/index.html"
touch "$S/.nojekyll"
