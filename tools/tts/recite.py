"""Recitation clips for the Quran quotations of the reader (run in Colab).

For each {Q:quote|سورة: آية} in text/النص.md: download the ayah MP3 from everyayah.com
(RECITER folder), align the ayah's words with torchaudio's MMS forced aligner (uroman
romanization), and cut the words the author quoted. Quotes of one word are skipped
(Sameh, 21 Dec 2026). Writes <out>/<n>-full.mp3 and <out>/<n>.mp3 (the cut) plus
<out>/clips.json [{n, ref, quote, words, start, end, full_s, cut_s}].

Usage (Colab): python recite.py quotes.json OUT [n,n,...]
quotes.json: [{"n": 1, "quote": "...", "ref": "الحشر: 2"}, ...] (from make_quotes in this file)
"""
import json, re, subprocess, sys, urllib.request
from pathlib import Path

RECITER = "AbdulSamad_64kbps_QuranExplorer.Com"
SURAH = {"البقرة": 2, "المائدة": 5, "الأنعام": 6, "التوبة": 9, "يوسف": 12, "النحل": 16,
         "العنكبوت": 29, "ص": 38, "الزمر": 39, "الحشر": 59}
PAD_IN, PAD_OUT = 0.12, 0.30


def norm(w):
    w = re.sub(r"[\u064B-\u065F\u0670\u06D6-\u06ED\u0640]", "", w)
    w = re.sub(r"[أإآٱ]", "ا", w).replace("ى", "ي").replace("ة", "ه").replace("ؤ", "و").replace("ئ", "ي")
    return re.sub(r"[^ء-ي]", "", w)


def make_quotes(text_md, out):
    t = open(text_md, encoding="utf-8").read()
    qs = [{"n": i + 1, "quote": q.strip(), "ref": r.strip()}
          for i, (q, r) in enumerate(re.findall(r"\{Q:([^|}]*)\|([^}]*)\}", t))]
    json.dump(qs, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return qs


def ayahs(ref):
    s, a = ref.split(":")
    a = a.strip().replace("–", "-")
    lo, _, hi = a.partition("-")
    return SURAH[s.strip()], list(range(int(lo), int(hi or lo) + 1))


def get(url, path):
    if not Path(path).exists():
        urllib.request.urlretrieve(url, path)
    return path


def main(qfile, out, only=None):
    import numpy as np
    import torch, torchaudio
    from uroman import Uroman
    ur = Uroman()
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    bundle = torchaudio.pipelines.MMS_FA
    model = bundle.get_model(with_star=False).to(dev)
    tok, aligner = bundle.get_tokenizer(), bundle.get_aligner()
    DICT = bundle.get_dict(star=None)
    res = []

    def one(q):
        qw = [norm(w) for w in q["quote"].replace("۝", " ").split() if norm(w)]
        if len(qw) < 2:
            print(q["n"], "one word, skipped"); return
        s, ays = ayahs(q["ref"])
        words, wavs = [], []
        for a in ays:
            mp3 = get(f"https://everyayah.com/data/{RECITER}/{s:03d}{a:03d}.mp3", f"/tmp/{s:03d}{a:03d}.mp3")
            txt = json.load(urllib.request.urlopen(f"https://api.alquran.cloud/v1/ayah/{s}:{a}/quran-simple-clean"))["data"]["text"]
            if s != 1 and a == 1:
                txt = txt.replace("بسم الله الرحمن الرحيم ", "", 1)
            words += txt.split()
            # decode with ffmpeg: torchaudio's own decoder refused some of these MP3s
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp3, "-f", "s16le", "-ac", "1", "-ar",
                                  str(bundle.sample_rate), "-"], capture_output=True, check=True).stdout
            wavs.append(torch.from_numpy(np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768).unsqueeze(0))
        wav = torch.cat(wavs, 1)
        # locate the quote in the ayah words
        nw = [norm(w) for w in words]
        best = None
        for i in range(len(nw) - len(qw) + 1):
            score = sum(a == b for a, b in zip(nw[i:i + len(qw)], qw))
            if best is None or score > best[0]:
                best = (score, i)
        i0, i1 = best[1], best[1] + len(qw) - 1
        # align
        roms = [re.sub(r"[^a-z']", "", ur.romanize_string(w).lower()) or "a" for w in words]
        roms = ["".join(c for c in r if c in DICT) or "a" for r in roms]
        # emissions in 20 s chunks: one pass over a long ayah (al-Baqara 282) runs out of memory on CPU
        step = 20 * bundle.sample_rate
        with torch.inference_mode():
            em = torch.cat([model(wav[:, i:i + step].to(dev))[0] for i in range(0, wav.shape[1], step)], 1)
        spans = aligner(em[0], tok(roms))
        ratio = wav.shape[1] / em.shape[1] / bundle.sample_rate
        st = [sp[0].start * ratio for sp in spans]; en = [sp[-1].end * ratio for sp in spans]
        full = wav.shape[1] / bundle.sample_rate
        a0 = st[i0] - PAD_IN if i0 == 0 else max((en[i0 - 1] + st[i0]) / 2, st[i0] - PAD_IN)
        a1 = min(full, en[i1] + PAD_OUT) if i1 == len(words) - 1 else min((en[i1] + st[i1 + 1]) / 2, en[i1] + PAD_OUT)
        a0 = max(0.0, a0)
        n = q["n"]
        full_mp3 = out / f"{n}-full.mp3"
        src = [f"/tmp/{s:03d}{a:03d}.mp3" for a in ays]
        cat = "|".join(src)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"concat:{cat}", "-ac", "1", "-ar", "24000", "-b:a", "48k", str(full_mp3)], check=True)
        # seek on the input so the fade times below count from the start of the cut
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a0:.3f}", "-t", f"{a1 - a0:.3f}", "-i", str(full_mp3),
                        "-af", f"afade=t=in:d=0.04,afade=t=out:st={max(0, a1 - a0 - 0.08):.3f}:d=0.08",
                        "-ac", "1", "-ar", "24000", "-b:a", "48k", str(out / f"{n}.mp3")], check=True)
        r = {"n": n, "ref": q["ref"], "quote": q["quote"], "matched": " ".join(words[i0:i1 + 1]),
             "match_score": f"{best[0]}/{len(qw)}", "words": len(words), "start": round(a0, 2), "end": round(a1, 2),
             "full_s": round(full, 2), "cut_s": round(a1 - a0, 2)}
        res.append(r); print(r)

    def save():
        old = json.load(open(out / "clips.json")) if (out / "clips.json").exists() else []
        keep = {x["n"]: x for x in old}; keep.update({x["n"]: x for x in res})
        json.dump(sorted(keep.values(), key=lambda x: x["n"]), open(out / "clips.json", "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)

    for q in json.load(open(qfile, encoding="utf-8")):
        if only and q["n"] not in only:
            continue
        try:
            one(q)
        except Exception as e:  # report and go on; the quote is retried with ONLY
            print(q["n"], "ERROR", repr(e)[:300])
        save()


if __name__ == "__main__":
    only = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else None
    main(sys.argv[1], sys.argv[2], only)
