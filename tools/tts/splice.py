"""Put the recitation clips (recite.py) into the paragraph audio where the verses were skipped.

fasih_book.py reads a paragraph's text parts with 0.8 s of digital silence between them where a
verse was left out. Here those gaps are found again (runs of samples under 5 of 0.6 s or more, i.e. digital silence;
their number must equal the parts minus one), and each verse's clip is put in its place with
0.35 s of silence on each side. A verse at the start or end of a paragraph goes before or after it.
A verse with no clip (a one-word quote) keeps a 0.8 s pause. The clips are brought to the
loudness of the voice first, and their long pauses are shortened (shorten_pauses).

Usage: python3 splice.py reader.html <paragraph mp3 dir> <clips dir with N.mp3> <out dir>
"""
import json, re, subprocess, sys
from pathlib import Path
import numpy as np
from bs4 import BeautifulSoup
sys.path.insert(0, str(Path(__file__).parent))
from extract import DROP, SPLIT
from extract_all import clean

SR = 24000
PAD = int(0.35 * SR)


def pcm(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32)


def save(a, p):
    raw = np.clip(a, -32768, 32767).astype(np.int16).tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ac", "1", "-ar", str(SR), "-i", "-",
                    "-b:a", "32k", str(p)], input=raw, check=True)


def gaps(a, min_s=0.6, thr=5):
    quiet = np.abs(a) < thr
    out, i, n = [], 0, len(a)
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]:
                j += 1
            if j - i >= min_s * SR:
                out.append((i, j))
            i = j
        else:
            i += 1
    return out


def shorten_pauses(a, longest=1.2, keep=0.9, thr=580):
    """The reciter's files hold pauses of up to 8 s inside an ayah and between two ayahs;
    any quiet run (under about -35 dB) longer than `longest` s is cut down to `keep` s."""
    quiet = np.abs(a) < thr
    out, i, n = [], 0, len(a)
    while i < n:
        j = i
        while j < n and quiet[j] == quiet[i]:
            j += 1
        seg = a[i:j]
        if quiet[i] and j - i > longest * SR:
            h = int(keep * SR / 2)
            seg = np.concatenate([seg[:h], seg[-h:]])
        out.append(seg); i = j
    return np.concatenate(out)


def rms_active(a):
    frames = a[: len(a) // 480 * 480].reshape(-1, 480)
    r = np.sqrt((frames ** 2).mean(1))
    act = r[r > r.max() * 0.1]
    return float(np.sqrt((act ** 2).mean())) if len(act) else 1.0


def main(html, pdir, cdir, odir):
    pdir, cdir, odir = Path(pdir), Path(cdir), Path(odir)
    odir.mkdir(parents=True, exist_ok=True)
    soup = BeautifulSoup(open(html, encoding="utf-8").read(), "html.parser")
    n, report = 0, []
    for p in soup.find("main", id="read").select("p[id^=p_]"):
        if not p.select("span.q"):
            continue
        for sel in DROP:
            for x in p.select(sel):
                x.decompose()
        for br in p.find_all("br"):
            br.replace_with(". ")
        for x in p.select("span.q"):
            x.replace_with(SPLIT)
        parts = [bool(re.search(r"[ء-ي]", clean(t))) for t in p.get_text().split(SPLIT)]
        verses = list(range(n + 1, n + len(parts)))  # global verse numbers in this paragraph
        n += len(parts) - 1
        a = np.ascontiguousarray(pcm(pdir / f"{p['id']}.mp3"))
        g = gaps(a)
        need = sum(parts) - 1
        if len(g) != need:
            raise SystemExit(f"{p['id']}: found {len(g)} gaps, expected {need}")
        # text pieces: cut at the gaps
        bounds = [0] + [x for s, e in g for x in (s, e)] + [len(a)]
        pieces = [a[bounds[2 * k]:bounds[2 * k + 1]] for k in range(len(g) + 1)]
        voice = rms_active(a)
        out, k_piece = [], 0
        for k, has_text in enumerate(parts):
            if has_text:
                out.append(pieces[k_piece]); k_piece += 1
            if k < len(verses):
                v = verses[k]
                clip = cdir / f"{v}.mp3"
                if clip.exists():
                    c = shorten_pauses(pcm(clip)); c *= voice / rms_active(c)
                    out += [np.zeros(PAD, np.float32), c, np.zeros(PAD, np.float32)]
                    report.append((p["id"], v, round(len(c) / SR, 1)))
                else:
                    out.append(np.zeros(int(0.8 * SR), np.float32))
                    report.append((p["id"], v, "pause"))
        save(np.concatenate(out), odir / f"{p['id']}.mp3")
    print(f"verses {n}"); [print(*r) for r in report]


if __name__ == "__main__":
    main(*sys.argv[1:5])
