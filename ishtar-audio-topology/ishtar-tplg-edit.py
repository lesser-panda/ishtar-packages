#!/usr/bin/python3 -I
"""ishtar-tplg-edit.py QRD.conf OUT.conf : turn the decompiled SM8550 QRD AudioReach topology (linux-firmware,
BSD-3-Clause, from linux-msm/audioreach-topology) into the Xiaomi 13 Ultra's: the primary MI2S playback path
(device16: logger -> i2s_rx) becomes secondary MI2S on data line SD1 (GPIO 124, this phone's vendor tdm1_dout):
DAI index token1 16 -> 18, i2s HW_IF_IDX token250 0 -> 1, SD_LINE_IDX token256 1 -> 2, stream/mixer names renamed.
Same edit as the bring-up's tools/ishtar-audio-tplg.sh (verified on the phone, E042-E045) and the Xiaomi 13 port."""
import re
import sys

s = open(sys.argv[1]).read()
# alsatplg 1.2.x decompile quirk: the manifest is written as a reference that does not compile back
s = re.sub(r"\A.*\n", "SectionManifest.manifest {}\n", s, count=1)
s = s.replace("\t'manifest:data0'.'stream0", "\t'stream0")


def edit_block(s, name, subs):
    i = s.index(f"\t'{name}' {{")
    depth, j = 0, s.index("{", i)
    while True:
        c = s[j]
        depth += c == "{"
        depth -= c == "}"
        j += 1
        if depth == 0:
            break
    blk = s[i:j]
    for tok, old, new in subs:
        blk, n = re.subn(rf"(\t{tok}) {old}\n", rf"\g<1> {new}\n", blk)
        assert n == 1, (name, tok, n)
    return s[:i] + blk + s[j:]


s = edit_block(s, "device16.logger1:tuple0", [("token1", 16, 18)])
s = edit_block(s, "device16.i2s_rx1:tuple0", [("token1", 16, 18), ("token250", 0, 1), ("token256", 1, 2)])
s = edit_block(s, "PRIMARY_MI2S_RX Audio Mixer:tuple0", [("token1", 16, 18)])
s = s.replace("PRIMARY_MI2S_RX Audio Mixer", "SECONDARY_MI2S_RX Audio Mixer")
s = s.replace("Primary MI2S Playback", "Secondary MI2S Playback")
open(sys.argv[2], "w").write(s)
