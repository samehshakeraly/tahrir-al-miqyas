"""Join the per-paragraph MP3s into ~10-minute files with a paragraph map.

An artifact version may hold at most 512 files, so 781 paragraph files cannot ship
one by one. Output: audio/aNN.mp3 and map.json {"pN": [file_no, start_s, end_s], ...}.
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np

SRC = Path(sys.argv[1]); OUT = Path(sys.argv[2]); PARAS = sys.argv[3]
SR = 24000; TARGET = 10 * 60
ids = [x["id"] for x in json.load(open(PARAS, encoding="utf-8"))]
OUT.mkdir(parents=True, exist_ok=True)

def pcm(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.int16)

groups, cur, cur_s = [], [], 0.0
pcms = {}
for pid in ids:
    a = pcm(SRC / f"{pid}.mp3"); pcms[pid] = a
    if cur and cur_s + len(a) / SR > TARGET:
        groups.append(cur); cur, cur_s = [], 0.0
    cur.append(pid); cur_s += len(a) / SR
groups.append(cur)

amap = {}
for g, members in enumerate(groups, 1):
    pos, parts = 0, []
    for pid in members:
        a = pcms[pid]
        amap[pid] = [g, round(pos / SR, 3), round((pos + len(a)) / SR, 3)]
        parts.append(a); pos += len(a)
    raw = np.concatenate(parts).tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ac", "1", "-ar", str(SR), "-i", "-",
                    "-b:a", "32k", str(OUT / f"a{g:02d}.mp3")], input=raw, check=True)
json.dump(amap, open(OUT / "map.json", "w"), separators=(",", ":"))
print(len(groups), "files;", sum(len(v) for v in pcms.values()) / SR / 3600, "h")
