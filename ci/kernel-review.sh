#!/bin/bash
# ci/kernel-review.sh : record a verdict on a testing kernel (env VERDICT good|bad, NUMBER, BODY = the issue body with
# its <!-- kernel-candidate VR= UP_TAG= IK= --> marker), push it to main, start the build that applies it.
#   good: kernel-ishtar/promoted = this candidate -> the build copies its RPMs from testing into main (no rebuild);
#         the issue is closed.
#   bad:  VR -> kernel-ishtar/rejected (never built again); a new upstream tag -> kernel-ishtar/held (candidates stay
#         on the older tag until a newer one); the issue stays open with "needs-fix" for the developer.
set -euo pipefail
TOP=$(cd "$(dirname "$0")/.." && pwd); cd "$TOP"
REPO=${GITHUB_REPOSITORY:-lesser-panda/ishtar-packages}
m=$(grep -oE '<!-- kernel-candidate [^>]*-->' <<<"$BODY" | head -1)
VR=$(sed -nE 's/.*VR=([^ ]+).*/\1/p' <<<"$m"); UP_TAG=$(sed -nE 's/.*UP_TAG=([^ ]+).*/\1/p' <<<"$m")
IK=$(sed -nE 's/.*IK=([0-9a-f]{40}).*/\1/p' <<<"$m")
[ -n "$VR" ] && [ -n "$UP_TAG" ] && [ -n "$IK" ] || { gh issue comment -R "$REPO" "$NUMBER" --body \
	"Could not read the kernel version from this issue (marker missing), nothing changed."; exit 1; }
S=kernel-ishtar
P_UP=$(sed -n 's/^UP_TAG=//p' $S/promoted)

case $VERDICT in
good)
	cat > $S/promoted <<EOF
# the kernel the main repo carries: written by the kernel-review workflow when a testing issue is labelled "good"
UP_TAG=$UP_TAG
IK_COMMIT=$IK
VR=$VR
EOF
	msg="kernel: promote $VR to main (#$NUMBER)" ;;
bad)
	grep -qx "$VR" $S/rejected || echo "$VR" >> $S/rejected
	if [ "$UP_TAG" != "$P_UP" ] && ! grep -qx "$UP_TAG" $S/held; then echo "$UP_TAG" >> $S/held; held=1; fi
	msg="kernel: reject $VR (#$NUMBER)" ;;
*) echo "unknown verdict $VERDICT" >&2; exit 1 ;;
esac

git -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
	commit -q -m "$msg [skip ci]" -- $S/promoted $S/rejected $S/held
for i in 1 2 3; do git push -q origin HEAD:main && break; git pull -q --rebase origin main; done
gh workflow run build.yml -R "$REPO" --ref main
run="the [build and publish](https://github.com/$REPO/actions/workflows/build.yml) run started now"

if [ "$VERDICT" = good ]; then
	gh issue close -R "$REPO" "$NUMBER" --comment "Promoted: $run copies \`kernel-ishtar-$VR\` (this exact build) into \
the main repository, usually within 10 minutes. Phones get it with \`sudo dnf upgrade\`."
else
	gh label create needs-fix -R "$REPO" --color d93f0b --description "Waiting for a fix by the developer" 2>/dev/null || true
	gh issue edit -R "$REPO" "$NUMBER" --add-label needs-fix
	gh issue comment -R "$REPO" "$NUMBER" --body "Rejected: $run removes \`kernel-ishtar-$VR\` from testing; it will not \
be built again.${held:+ Upstream $UP_TAG is held: the next candidates use $P_UP (plus any new fixes) until a newer tag is out.}
To uninstall it from the phone: \`sudo ishtar-kernel-test remove\`. This issue stays open until the problem is fixed."
fi
