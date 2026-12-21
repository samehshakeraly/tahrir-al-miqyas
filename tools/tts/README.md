# Audio reading (Fasih-TTS-V1)

The reader's «استمع» button plays a machine reading of every text paragraph.

- Voice: [Fasih-TTS-V1](https://huggingface.co/NightPrince/Fasih-TTS-V1) by NightPrince, Coqui Public Model License (non-commercial, attribution required). Words the editor left bare are vowelized with CATT; the editor's own vowels are kept.
- Not read: folio numbers, references (`.src`), footnotes. Read: the author's additions (`.add`). Quran verses (`.q`) are skipped with a 0.8 s pause.

## Pipeline
1. `python3 extract.py ../../reader/site/index.html paras.json` — one item per `<p id="pN">` in `#read`.
2. Colab (T4, free): `Fasih-قراءة-الكتاب.ipynb` (built by `make_notebook.py` from `fasih_book.py`) writes `pN.mp3` per paragraph to Drive `fasih-audio/<book>/`, resumable. Measured 16 Dec 2026: 781 paragraphs, 4.79 h audio, 3.19 h generation (1.50×), 9.6 chars/s.
3. `python3 combine.py <dir of pN.mp3> ../../reader/site/audio paras.json` — an artifact version holds at most 512 files, so paragraphs are joined into ~10-minute `aNN.mp3` files plus `map.json` {pN: [file, start_s, end_s]}.
4. `python3 player_patch.py ../..` — inserts the player into `reader/tpl.html` and the map into `reader/build.py` (idempotent); then rebuild with `reader/build.py`.

5. Headings (chapters h2 and fasl h3.fasl; editor headings h3.sec are not read): `python3 headings.py ../../reader/site/index.html headings.json`, generate one mp3 per id in the notebook (CPU is fine, about 1,100 characters), trim any extra babble after a bare «فصل» at its first silence and check durations, then `python3 heading_audio.py <dir of b1.mp3, fs1.mp3…> headings.json ../../reader/site/audio`; this writes `a00.mp3` and adds the heading ids to `map.json`, and the player reads each heading in its place.

For a new book: set `BOOK` in the notebook, set the page `<title>` in `tpl.html` to «Book title — Author» (the player shows it on the lock screen), and credit the voice in the reader's about box.

If the text of a paragraph changes, regenerate that paragraph (`ONLY` in the notebook), then rerun steps 3–4.
