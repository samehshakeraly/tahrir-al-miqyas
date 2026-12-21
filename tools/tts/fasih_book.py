"""Read a whole edited manuscript aloud with Fasih-TTS-V1, one MP3 per paragraph.

Input: paras.json from extract.py  -> [{"id": "p6", "segs": ["...", "..."], "verses": 1}, ...]
Output: <out>/p6.mp3 ... (named by the reader paragraph id), <out>/progress.csv, <out>/durations.json

Resumable: a paragraph whose MP3 already exists is skipped, so a cut session is simply
run again. Uses the Fasih repo's own front-end (normalize, numbers, CATT, lexicon, chunking),
with one change: a word the editor already vowelized keeps the editor's vowels; CATT only
fills the words that have none.
"""
from __future__ import annotations

import csv
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

SR = 24000
# a word counts as vowelized by the editor only if it carries a vowel, tanween or sukun;
# a shadda alone (لمّا، منّ) is not enough, so CATT still supplies its vowels
HARAKAT = re.compile(r"[ً-ِْٰ]")
CHUNK_GAP = 0.12   # seconds between model chunks (as in the Fasih server)
VERSE_GAP = 0.8    # seconds where a Quran verse was left out


class Reader:
    def __init__(self, repo: str, model_dir: str, catt_ckpt: str, temperature: float = 0.65):
        sys.path.insert(0, str(Path(repo) / "src"))
        os.chdir(repo)  # the lexicon is read from configs/data/lexicon_ar.yaml
        from tts.text.diacritize import Diacritizer, _TOKEN_RE, _IS_WORD_RE
        from tts.text.pipeline import TextPipeline
        from tts.text.normalize import normalize
        from tts.text.numbers import expand_numbers
        from tts.text.chunk import chunk_text

        self.tok, self.isword = _TOKEN_RE, _IS_WORD_RE
        self.normalize, self.expand, self.chunk = normalize, expand_numbers, chunk_text
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.diac = Diacritizer(ckpt=catt_ckpt, device=self.device)
        self.pipe = TextPipeline(diacritizer=self.diac)
        self.temperature = temperature
        self.model = None
        self.model_dir = model_dir

    # ---------- text ----------
    def vowelize(self, text: str) -> str:
        """CATT for bare words, the editor's own vowels kept where present.
        Long paragraphs go to CATT in sentence groups of up to 400 characters."""
        t = self.expand(self.normalize(text))
        parts = self.chunk(t, 400) or [t]
        return " ".join(self._vowelize_part(p) for p in parts)

    def _vowelize_part(self, t: str) -> str:
        auto = self.diac.diacritize_texts([t])[0]
        a, b = self.tok.findall(t), self.tok.findall(auto)
        if len(a) == len(b):
            out = []
            for orig, mach in zip(a, b):
                keep = self.isword.match(orig) and HARAKAT.search(orig)
                out.append(orig if keep else mach)
            auto = "".join(out)
        return self.pipe._apply_lexicon(self.normalize(auto))

    def chunks(self, text: str) -> list[str]:
        return self.chunk(self.vowelize(text), 160)

    # ---------- audio ----------
    def load_model(self):
        from TTS.tts.configs.xtts_config import XttsConfig
        from TTS.tts.models.xtts import Xtts
        d = self.model_dir
        cfg = XttsConfig()
        cfg.load_json(f"{d}/config.json")
        m = Xtts.init_from_config(cfg)
        m.load_checkpoint(cfg, checkpoint_path=f"{d}/model.pth", vocab_path=f"{d}/vocab.json",
                          use_deepspeed=False)
        m.to(self.device).eval()
        lat = torch.load(f"{d}/speaker_latents.pt", map_location=self.device)
        self.gpt = lat["gpt_cond_latent"].to(self.device)
        self.spk = lat["speaker_embedding"].to(self.device)
        self.model = m

    @torch.inference_mode()
    def speak_segment(self, text: str) -> np.ndarray:
        pieces = []
        for i, ch in enumerate(self.chunks(text)):
            if i:
                pieces.append(np.zeros(int(SR * CHUNK_GAP), np.float32))
            out = self.model.inference(ch, "ar", self.gpt, self.spk,
                                       temperature=self.temperature, repetition_penalty=2.0,
                                       enable_text_splitting=False)
            pieces.append(np.asarray(out["wav"], dtype=np.float32))
        return np.concatenate(pieces) if pieces else np.zeros(1, np.float32)

    def speak_paragraph(self, segs: list[str]) -> np.ndarray:
        parts = []
        for i, s in enumerate(segs):
            if i:
                parts.append(np.zeros(int(SR * VERSE_GAP), np.float32))
            parts.append(self.speak_segment(s))
        return np.concatenate(parts)


def to_mp3(wav: np.ndarray, path: Path, kbps: int = 32) -> None:
    tmp = path.with_suffix(".wav")
    sf.write(tmp, wav, SR)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp), "-ac", "1",
                    "-ar", "24000", "-b:a", f"{kbps}k", str(path)], check=True)
    tmp.unlink()


def run(reader: Reader, paras_json: str, out_dir: str, only: list[str] | None = None,
        kbps: int = 32, stop_after_minutes: float | None = None) -> None:
    items = json.load(open(paras_json, encoding="utf-8"))
    if only is not None:
        items = [it for it in items if it["id"] in set(only)]
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    log = out / "progress.csv"
    new_log = not log.exists()
    dur_path = out / "durations.json"
    durs = json.load(open(dur_path)) if dur_path.exists() else {}
    todo = [it for it in items if it["segs"] and not (out / f"{it['id']}.mp3").exists()]
    total_chars = sum(len(s) for it in todo for s in it["segs"])
    print(f"باقٍ {len(todo)} فقرة ({total_chars} حرفًا)؛ أُنجز قبلُ {len(items) - len(todo)}")
    if not todo:
        print("كل الفقرات المطلوبة جاهزة. شغّل الخلية الأخيرة لضغطها.")
        return
    if reader.model is None:
        reader.load_model()
    t_start, done_chars, gen_s, aud_s = time.time(), 0, 0.0, 0.0
    with open(log, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new_log:
            w.writerow(["n", "chars", "audio_s", "gen_s", "status"])
        for k, it in enumerate(todo, 1):
            n, chars = it["id"], sum(len(s) for s in it["segs"])
            t0 = time.time()
            try:
                wav = reader.speak_paragraph(it["segs"])
                to_mp3(wav, out / f"{n}.mp3", kbps)
                a, g = len(wav) / SR, time.time() - t0
                durs[n] = round(a, 2)
                json.dump(durs, open(dur_path, "w"))
                w.writerow([n, chars, round(a, 1), round(g, 1), "ok"])
                gen_s, aud_s, done_chars = gen_s + g, aud_s + a, done_chars + chars
            except Exception as e:  # keep going; the paragraph is retried on the next run
                w.writerow([n, chars, 0, round(time.time() - t0, 1), f"error: {e}"[:200]])
                print(f"خطأ في الفقرة {n}: {e}")
            f.flush()
            if done_chars:
                left = total_chars - done_chars
                eta_min = left * (gen_s / done_chars) / 60
                print(f"{k}/{len(todo)}  الفقرة {n}  صوت {aud_s / 60:.1f} د  "
                      f"السرعة {aud_s / max(gen_s, 1e-6):.2f}×  الباقي نحو {eta_min:.0f} د")
            if stop_after_minutes and (time.time() - t_start) / 60 > stop_after_minutes:
                print("توقّف عند الحدّ الزمني المضبوط؛ شغّل الخلية مرة أخرى للإكمال.")
                break
    if aud_s:
        print(f"انتهت الجولة: {aud_s / 60:.1f} دقيقة صوت في {gen_s / 60:.1f} دقيقة توليد "
              f"({aud_s / gen_s:.2f}×). المعدّل {done_chars / aud_s:.1f} حرف/ثانية صوت.")
