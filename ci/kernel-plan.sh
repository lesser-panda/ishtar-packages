#!/bin/bash
# ci/kernel-plan.sh : decide the testing kernel candidate (docs: README "Kernel updates").
# One candidate at a time, always = newest usable upstream tag + newest ishtar-kernel commit, so a candidate contains
# every change since the promoted kernel and promoting it can never drop one.
#   ishtar-kernel HEAD           the patch series and config; config/upstream-base = the tag it was exported against
#   upstream tag T               newest torvalds/linux tag >= base, not in kernel-ishtar/held (flagged bad upstream);
#                                if the series does not apply to T: a "patches don't apply" issue, and T = base
#   kernel-ishtar/promoted       what the main repo carries (UP_TAG, IK_COMMIT, VR): same pair -> nothing to build
#   kernel-ishtar/rejected       VRs flagged bad: never built again
# Writes key=value lines to $GITHUB_OUTPUT (or stdout): build, up_tag, up_version, up_pre, ik_commit, ik_date, vr,
# conflict (a tag the series does not apply to), reason.
set -euo pipefail
TOP=$(cd "$(dirname "$0")/.." && pwd)
OUT=${GITHUB_OUTPUT:-/dev/stdout}
S=$TOP/kernel-ishtar
IKR=https://github.com/lesser-panda/ishtar-kernel

IK=$(git ls-remote $IKR refs/heads/main | cut -f1)
# commit date (UTC, YYYYmmddHHMMSS) from git, not the GitHub API: unauthenticated API calls from shared runners hit
# the rate limit and returned nothing (2026-12-14 run 49248940434 failed here)
IKG=$(mktemp -d); git -C "$IKG" init -q; git -C "$IKG" fetch -q --depth=1 $IKR "$IK"
IKD=$(TZ=UTC git -C "$IKG" log -1 --format=%cd --date=format-local:%Y%m%d%H%M%S FETCH_HEAD); rm -rf "$IKG"
[ -n "$IKD" ] || { echo "kernel-plan: no commit date for ishtar-kernel $IK" >&2; exit 1; }
BASE=$(curl -sf "https://raw.githubusercontent.com/lesser-panda/ishtar-kernel/$IK/config/upstream-base" || echo v7.4-rc5)
BASE=$(echo "$BASE" | tr -d '[:space:]')
TAGS=$(git ls-remote --tags https://github.com/torvalds/linux.git 'v*' | grep -v '\^{}' | sed 's#.*refs/tags/##')
HELD=$(grep -v '^#' "$S/held" 2>/dev/null || true)

# newest tag >= BASE, not held (rc < final: v7.4-rc6 < v7.4 < v7.5-rc1); stable vX.Y.Z tags are not in torvalds/linux
T=$(BASE=$BASE HELD="$HELD" python3 -c '
import os, re, sys
def key(t):
    m = re.fullmatch(r"v(\d+)\.(\d+)(?:-rc(\d+))?", t)
    return None if not m else (int(m[1]), int(m[2]), int(m[3]) if m[3] else 1000)
base, held = os.environ["BASE"], set(os.environ["HELD"].split())
ok = [t for t in sys.stdin.read().split() if key(t) and key(t) >= key(base) and (t not in held or t == base)]
print(max(ok, key=key) if ok else base)' <<<"$TAGS")
T=${PLAN_TAG:-$T}   # override for tests (a tag the series is known not to apply to)

CONFLICT=
if [ "$T" != "$BASE" ]; then
	# does the series apply to T? (the real check: the same patch loop as kernel-ishtar.spec %prep)
	w=$(mktemp -d)
	# kernel.org first: GitHub's archive of a new torvalds/linux tag answered 429 for hours (2026-12-14, v7.4-rc7)
	for u in "https://git.kernel.org/torvalds/t/linux-${T#v}.tar.gz" \
		"https://github.com/torvalds/linux/archive/refs/tags/$T.tar.gz"; do
		for try in 1 2 3; do curl -sfL "$u" -o "$w/up.tgz" && tar -xzf "$w/up.tgz" -C "$w" && break 2; sleep 20; done
	done; rm -f "$w/up.tgz"
	[ -d "$w/linux-${T#v}" ] || { echo "kernel-plan: no source tarball for $T" >&2; exit 1; }
	curl -sfL "$IKR/archive/$IK.tar.gz" | tar -xz -C "$w"
	if ! (cd "$w/linux-${T#v}" && while read -r p; do [ -n "$p" ] || continue
			patch -p1 -s --no-backup-if-mismatch < "$w/ishtar-kernel-$IK/patches/$p" >/dev/null || { echo "$p"; exit 1; }
		done < "$w/ishtar-kernel-$IK/patches/series") > "$w/failed"; then
		CONFLICT=$T; echo "series does not apply to $T (first failing: $(cat "$w/failed"))" >&2
		echo "conflict_patch=$(cat "$w/failed")" >> "$OUT"
		T=$BASE
	fi
	rm -rf "$w"
fi

# version: rc -> X.Y.0-0.rcN.<date>git<hash>, final -> X.Y.0-1.<date>git<hash> (sorts after every rc)
v=${T#v}; UPV=${v%%-*}.0
case $v in *-rc*) UPPRE=0.rc${v##*-rc} ;; *) UPPRE=1 ;; esac
VR=$UPV-$UPPRE.${IKD}git${IK:0:7}

build=true; reason="candidate $T + ishtar-kernel ${IK:0:7}"
pget() { sed -n "s/^$1=//p" "$S/promoted" 2>/dev/null | head -1; }
if [ "$T" = "$(pget UP_TAG)" ] && [ "$IK" = "$(pget IK_COMMIT)" ]; then build=false; reason="main already carries $T + ${IK:0:7}"; fi
if grep -qx "$VR" "$S/rejected" 2>/dev/null; then build=false; reason="$VR was flagged bad; waiting for a new ishtar-kernel commit or tag"; fi

cat >> "$OUT" <<EOF
build=$build
up_tag=$T
up_version=$UPV
up_pre=$UPPRE
ik_commit=$IK
ik_date=$IKD
vr=$VR
conflict=$CONFLICT
reason=$reason
EOF
echo "kernel plan: $reason (vr $VR${CONFLICT:+, conflict on $CONFLICT})" >&2
