#!/bin/bash
# ci/kernel-issue.sh candidate|conflict : the GitHub issues of the kernel testing flow (README "Kernel updates").
#   candidate  (env VR, UP_TAG, IK) "Testing kernel <VR>", label kernel-testing: what is new since the main repo's kernel
#              and how to try it. Open, unflagged older candidates are closed as superseded (the new one contains them).
#              Labelling it good/bad is handled by .github/workflows/kernel-review.yml.
#   conflict   (env TAG, PATCH) "Patches don't apply to <TAG>", label kernel-conflict, for the developer.
# Each issue is created once (same title = already there).
set -euo pipefail
TOP=$(cd "$(dirname "$0")/.." && pwd)
REPO=${GITHUB_REPOSITORY:-lesser-panda/ishtar-packages}
exists() { [ -n "$(gh issue list -R "$REPO" --state all --label "$1" --limit 200 --json title \
	--jq ".[] | select(.title == \"$2\") | .title")" ]; }

case ${1:?candidate|conflict} in
conflict)
	t="Patches don't apply to $TAG"
	exists kernel-conflict "$t" && { echo "issue exists: $t"; exit 0; }
	gh issue create -R "$REPO" --label kernel-conflict --title "$t" --body "$(cat <<EOF
Upstream **$TAG** is out, but the ishtar-kernel patch series does not apply to it (first failing patch: \`$PATCH\`).

Testing candidates stay on the series' own base version until it is rebased; our fixes still reach testing.

For the developer: rebase \`sources/linux-ishtar\` onto $TAG, publish with \`tools/publish-kernel.sh\`, close this issue.
EOF
)" ;;

candidate)
	t="Testing kernel $VR"
	exists kernel-testing "$t" && { echo "issue exists: $t"; exit 0; }
	P_UP=$(sed -n 's/^UP_TAG=//p' "$TOP/kernel-ishtar/promoted"); P_IK=$(sed -n 's/^IK_COMMIT=//p' "$TOP/kernel-ishtar/promoted")
	P_VR=$(sed -n 's/^VR=//p' "$TOP/kernel-ishtar/promoted")
	if [ "$UP_TAG" = "$P_UP" ]; then up="unchanged ($UP_TAG)"
	else up="**$P_UP → $UP_TAG** ([release](https://github.com/torvalds/linux/releases/tag/$UP_TAG), [changes](https://github.com/torvalds/linux/compare/$P_UP...$UP_TAG))"; fi
	if [ "$IK" = "$P_IK" ]; then ours="unchanged (ishtar-kernel ${IK:0:7})"
	else ours=$(gh api "repos/lesser-panda/ishtar-kernel/compare/$P_IK...$IK" \
		--jq '.commits[] | "  - [`\(.sha[0:7])`](\(.html_url)) \(.commit.message | split("\n")[0])"' 2>/dev/null ||
		echo "  - ishtar-kernel ${P_IK:0:7} → ${IK:0:7}"); ours=$'\n'"$ours"; fi   # nested under "Our patches"
	n=$(gh issue create -R "$REPO" --label kernel-testing --title "$t" --body "$(cat <<EOF
A new kernel is in the **testing** repository. Normal updates (\`dnf upgrade\`) do not see it.

**New since the kernel in main** (\`$P_VR\`)
- Upstream Linux: $up
- Our patches: $ours

**Try it** (on the phone)
1. \`sudo ishtar-kernel-test\` installs it next to your kernels without making it the default, and arms it for the
   next boot only. Reboot. If it does not come up, the following start is your current kernel again (if the screen
   stays dark with no reboot, long-press Power).
2. Use the phone as usual for as long as you like.
3. \`sudo ishtar-kernel-test keep\` makes it your default; \`sudo ishtar-kernel-test remove\` uninstalls it.

**Then label this issue**
- \`good\`: this exact build goes to the main repository; everyone gets it with \`dnf upgrade\`.
- \`bad\` (add a comment with what broke): it is removed from testing and the issue stays open for a fix.

<!-- kernel-candidate VR=$VR UP_TAG=$UP_TAG IK=$IK -->
EOF
)" | grep -oE '[0-9]+$')
	echo "opened #$n: $t"
	for o in $(gh issue list -R "$REPO" --state open --label kernel-testing --limit 50 --json number,labels \
			--jq ".[] | select(.number != $n) | select([.labels[].name] | index(\"bad\") | not) | .number"); do
		gh issue close -R "$REPO" "$o" --reason "not planned" --comment "Superseded by #$n, which contains these changes too."
	done ;;
esac
