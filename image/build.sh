#!/bin/bash
# build.sh [--setup-only] [OUT]: build the installable Fedora image, OUT/image/ishtar-fedora.tar (default OUT: out/
# at the repository root). Unprivileged; on an x86_64 host the aarch64 scriptlets run through qemu-user binfmt.
# mkosi: v26 (pinned commit) in OUT/venv-mkosi with one local patch, mkosi-v26-no-sandbox-xattrs.patch: mkosi copies
# the tools tree's crypto-policies into its sandbox with xattrs, and an unprivileged build cannot recreate their SELinux
# labels (EPERM on SELinux hosts). The venv is created on first use; caches go to OUT/mkosi-cache + OUT/mkosi-work.
# Needs: python3, git, patch, network; on x86_64 the qemu-aarch64 binfmt (Fedora: qemu-user-static-aarch64).
set -euo pipefail
SETUP_ONLY=0; [ "${1:-}" = --setup-only ] && { SETUP_ONLY=1; shift; }
# OUT relative to the caller's directory; default: out/ at the repository root (mkosi refuses a workspace inside
# its source directory, image/)
OUT=$(realpath -m "${1:-$(dirname "$0")/../out}")
cd "$(dirname "$0")"
case $OUT/ in "$PWD"/*) echo "build.sh: OUT must not be inside $PWD (mkosi source directory)" >&2; exit 1;; esac
MKOSI_COMMIT=84af20892b61c8e177e391f997ded8b4cb5514f2 # tag v26
V=$OUT/venv-mkosi
PATCH=$PWD/mkosi-v26-no-sandbox-xattrs.patch

patched() { grep -qs "ishtar local patch" "$V"/lib*/python3*/site-packages/mkosi/__init__.py; }
if ! [ -x "$V/bin/mkosi" ] || ! patched; then
	echo ">>> mkosi v26 into $V"
	rm -rf "$V"; python3 -m venv "$V"
	"$V/bin/pip" install -q "git+https://github.com/systemd/mkosi@$MKOSI_COMMIT"
	site=$("$V/bin/python" -c 'import mkosi, os; print(os.path.dirname(os.path.dirname(mkosi.__file__)))')
	patch -s -d "$site" -p1 < "$PATCH"
	patched || { echo "build.sh: mkosi patch did not apply" >&2; exit 1; }
fi
[ $SETUP_ONLY = 1 ] && { echo ">>> $V/bin/mkosi ready"; exit 0; }

if [ "$(uname -m)" != aarch64 ] && ! grep -qs '^enabled' /proc/sys/fs/binfmt_misc/qemu-aarch64; then
	echo "build.sh: no qemu-aarch64 binfmt on this $(uname -m) host (install qemu-user-static-aarch64)" >&2; exit 1
fi
mkdir -p "$OUT/image"
exec "$V/bin/mkosi" --force --output-directory="$OUT/image" --cache-directory="$OUT/mkosi-cache" \
	--workspace-directory="$OUT/mkosi-work" build
