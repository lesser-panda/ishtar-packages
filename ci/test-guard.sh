#!/bin/bash
# ci/test-guard.sh : test ishtar-upgrade-guard (in a Fedora aarch64 container, as root).
#   1. rule tests (transaction scenarios, incl. release upgrades with/without our builds) + the JSON protocol
#   2. the real thing: dnf5 + the actions plugin + our published packages; Fedora's iio-sensor-proxy and the removal
#      of our packages must be refused, a normal transaction must pass.
# The guard and its actions file are taken from this checkout (the code under test), the packages from the live repo.
set -euo pipefail
TOP=$(cd "$(dirname "$0")/.." && pwd)
G=$TOP/ishtar-config/files/libexec/ishtar-upgrade-guard

echo "== rule tests"
python3 -I - "$G" <<'EOF'
import importlib.machinery, importlib.util, json, subprocess, sys
p = sys.argv[1]
spec = importlib.util.spec_from_loader("g", importlib.machinery.SourceFileLoader("g", p))
g = importlib.util.module_from_spec(spec); sys.dont_write_bytecode = True; spec.loader.exec_module(g)
P = lambda *a: [{"name": n, "action": x} for n, x in a]
inst = ["kernel-ishtar", "ishtar-config", "hexagonrpc", "libssc", "iio-sensor-proxy-ssc"]
cases = {
    "normal update": (P(("libssc", "U"), ("libssc", "O")), "45", "45", inst, False),
    "Fedora iio-sensor-proxy in": (P(("iio-sensor-proxy", "I"), ("iio-sensor-proxy-ssc", "O")), "45", "45", inst, True),
    "removal": (P(("hexagonrpc", "E"),), "45", "45", inst, True),
    "old kernel replaced": (P(("kernel-ishtar", "I"), ("kernel-ishtar", "E")), "45", "45", inst + ["kernel-ishtar"], False),
    "last kernel removed": (P(("kernel-ishtar", "E"),), "45", "45", inst, True),
    "release upgrade, repo ready": (P(*[(n, "U") for n in inst]), "46", "45", inst, False),
    "release upgrade, build missing": (P(*[(n, "U") for n in inst if n != "iio-sensor-proxy-ssc"]), "46", "45", inst, True),
}
bad = 0
for k, (pk, rv, cur, ins, want) in cases.items():
    got = bool(g.check(pk, rv, cur, ins)); bad += got != want
    print(f"{'ok  ' if got == want else 'FAIL'} {k}: {'blocked' if got else 'allowed'}")
pr = subprocess.Popen(["python3", "-I", p], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
for reply in ({"trans_packages": [{"name": "iio-sensor-proxy", "action": "I"}]}, {"vars": [{"name": "releasever", "value": "45"}]}):
    pr.stdout.readline(); pr.stdin.write(json.dumps({"op": "reply", "status": "OK", "return": reply}) + "\n"); pr.stdin.flush()
out = json.loads(pr.stdout.read()); rc = pr.wait()
ok = rc == 1 and out["op"] == "error"; bad += not ok
print(f"{'ok  ' if ok else 'FAIL'} JSON protocol")
sys.exit(1 if bad else 0)
EOF

echo "== real dnf"
curl -sf -o /etc/yum.repos.d/ishtar.repo https://lesser-panda.github.io/ishtar-packages/ishtar.repo
# right after a publish, Pages may still be deploying: retry
for try in 1 2 3 4 5 6; do
  dnf -y -q install libdnf5-plugin-actions iio-sensor-proxy-ssc >/dev/null 2>&1 && break
  [ $try = 6 ] && { echo "FAIL cannot install from the repo"; dnf -y install iio-sensor-proxy-ssc 2>&1 | tail -5; exit 1; }
  dnf clean all >/dev/null; sleep 30
done
install -Dm755 "$G" /usr/libexec/ishtar/ishtar-upgrade-guard
install -Dm644 "$TOP/ishtar-config/files/dnf/ishtar-upgrade-guard.actions" /etc/dnf/libdnf5-plugins/actions.d/ishtar-upgrade-guard.actions
expect_blocked() {   # expect_blocked <what> <dnf args...>
  local what=$1; shift
  if out=$(dnf -y "$@" 2>&1); then echo "FAIL $what: dnf succeeded"; echo "$out" | tail -5; exit 1; fi
  grep -q "ishtar-upgrade-guard stopped" <<<"$out" || { echo "FAIL $what: failed, but not by the guard"; echo "$out" | tail -8; exit 1; }
  echo "ok   $what: $(grep -o 'ishtar-upgrade-guard stopped[^.]*' <<<"$out" | head -1)"
}
expect_blocked "removal of libssc (takes iio-sensor-proxy-ssc along)" remove libssc
# dnf itself already keeps Fedora's build out (by name it resolves to ours, which provides and obsoletes it); the
# guard covers the explicit bypass: Fedora's exact NEVRA with --allowerasing, which would remove ours
F=$(dnf repoquery -q --repo=fedora --repo=updates --latest-limit=1 --qf '%{name}-%{version}-%{release}.%{arch}\n' iio-sensor-proxy | tail -1)
[ -n "$F" ] || { echo "FAIL no Fedora iio-sensor-proxy found"; exit 1; }
expect_blocked "Fedora's $F via --allowerasing" --repo=fedora --repo=updates install --allowerasing "$F"
rpm -q iio-sensor-proxy-ssc libssc >/dev/null
# right after publish GitHub Pages may still serve the previous file set: retry download errors only (a guard block
# is reported at once)
for try in 1 2 3 4 5 6; do
  out=$(dnf -y install hexagonrpc 2>&1) && break
  echo "$out" | grep -q -E 'Cannot download|All mirrors were tried|Status code: 404' && [ $try -lt 6 ] || { echo "FAIL normal install blocked"; echo "$out" | tail -8; exit 1; }
  echo "  download error (Pages not updated yet?), retry $try"; dnf clean all >/dev/null; sleep 30
done
echo "ok   normal install (hexagonrpc) passes"
if ISHTAR_GUARD=off dnf -y -q remove hexagonrpc >/dev/null 2>&1; then echo "ok   ISHTAR_GUARD=off override"; else echo "FAIL ISHTAR_GUARD=off override did not reach the guard"; exit 1; fi
echo "guard tests passed"
