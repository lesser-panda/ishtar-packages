#!/bin/bash
# ci/test-publish.sh : ci/publish.sh's rules on dummy packages, in a Fedora container (CI job publish-test, before every
# real publish):
#   1. kernel artifacts with CHANNEL=testing land in testing/, not in the main repo
#   2. a published file is never replaced by a new build of the same NEVRA
#   3. kernel-ishtar/promoted copies the tested file into main byte for byte; kernel-ishtar/rejected removes it from
#      testing
set -euo pipefail
TOP=$(cd "$(dirname "$0")/.." && pwd)
dnf -y -q install rpm-build rpm-sign createrepo_c gnupg2 >/dev/null
W=$(mktemp -d); export HOME=$W GNUPGHOME=$W/gnupg; mkdir -m700 $GNUPGHOME
gpg --batch --quiet --passphrase '' --quick-gen-key "publish test <test@example.invalid>" ed25519 sign never
export RPM_SIGNING_KEY; RPM_SIGNING_KEY=$(gpg --batch --armor --export-secret-keys)
fail() { echo "FAIL: $*" >&2; exit 1; }
mk() {   # mk RELEASE-STRING MARKER -> a dummy kernel-ishtar RPM in $W/rpms (MARKER makes two builds differ)
	mkdir -p $W/rpms
	printf 'Name: kernel-ishtar\nVersion: 7.4.0\nRelease: %s\nSummary: t\nLicense: MIT\n%%description\n%s\n%%files\n' \
		"$1" "$2" > $W/k.spec
	rpmbuild -bb --quiet --define "_topdir $W/rb" --define "_rpmdir $W/rpms" --define "_build_name_fmt %%{NAME}-%%{VERSION}-%%{RELEASE}.%%{ARCH}.rpm" $W/k.spec
}
# state files: a copy of the repo with its own kernel-ishtar/
cp -r "$TOP" $W/top; T=$W/top; rm -rf $T/.git
printf 'UP_TAG=v7.4-rc5\nIK_COMMIT=x\nVR=7.4.0-0.rc5.1gitold\n' > $T/kernel-ishtar/promoted; : > $T/kernel-ishtar/rejected
A=$(uname -m); SITE=$W/site

mk 0.rc6.2gitgood first; mk 0.rc6.3gitbad first
mkdir -p $W/a1/k; mv $W/rpms/*.rpm $W/a1/k/; echo 45 > $W/a1/k/RELEASE; echo testing > $W/a1/k/CHANNEL
bash $T/ci/publish.sh $W/a1 $SITE $W/srpms >/dev/null
G=kernel-ishtar-7.4.0-0.rc6.2gitgood.$A.rpm; B=kernel-ishtar-7.4.0-0.rc6.3gitbad.$A.rpm
[ -e $SITE/testing/fedora/45/aarch64/$G ] && [ -e $SITE/testing/fedora/45/aarch64/$B ] || fail "1: not in testing"
[ ! -e $SITE/fedora/45/aarch64/$G ] || fail "1: candidate went to main"
echo "ok 1: candidates in testing only"

sum=$(sha256sum < $SITE/testing/fedora/45/aarch64/$G)
mk 0.rc6.2gitgood second; mkdir -p $W/a2/k; mv $W/rpms/*.rpm $W/a2/k/; echo 45 > $W/a2/k/RELEASE; echo testing > $W/a2/k/CHANNEL
bash $T/ci/publish.sh $W/a2 $SITE $W/srpms 2>&1 | grep -q "already published" || fail "2: no warning"
[ "$(sha256sum < $SITE/testing/fedora/45/aarch64/$G)" = "$sum" ] || fail "2: published file replaced"
echo "ok 2: a rebuild of a published NEVRA is dropped"

sed -i 's/^VR=.*/VR=7.4.0-0.rc6.2gitgood/' $T/kernel-ishtar/promoted; echo 7.4.0-0.rc6.3gitbad > $T/kernel-ishtar/rejected
mkdir -p $W/a3; bash $T/ci/publish.sh $W/a3 $SITE $W/srpms >/dev/null
cmp -s $SITE/testing/fedora/45/aarch64/$G $SITE/fedora/45/aarch64/$G || fail "3: promoted file differs or missing"
[ ! -e $SITE/testing/fedora/45/aarch64/$B ] || fail "3: rejected build still in testing"
[ -f $SITE/fedora/45/aarch64/repodata/repomd.xml ] && [ -f $SITE/testing/fedora/45/aarch64/repodata/repomd.xml ] ||
	fail "3: repodata missing"
echo "ok 3: promotion copies the tested file, rejection removes it"
echo "publish test passed"
