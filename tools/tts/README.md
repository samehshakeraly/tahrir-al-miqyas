# Audio reading (Fasih-TTS-V1)

The reader's «استمع» button plays a machine reading of the text. Tools copied from the Tuhfa repo (`samehshakeraly/tuhfat-dhawi-al-albab`, `tools/tts/`) and adapted for this book.

- Voice: [Fasih-TTS-V1](https://huggingface.co/NightPrince/Fasih-TTS-V1) by NightPrince, Coqui Public Model License (non-commercial, attribution required). Words the editor left bare are vowelized with CATT; the editor's own vowels are kept.
- Read (Sameh, 21 Dec 2026): all text paragraphs `p_N` including the three taqariz (p_111–p_124), the author's red heading «القياس» (`h2#b1`), and the editor's headings `h3.sec` s1–s28 (title only, not the «من المحقق» tag). The author's additions (`.add`) are read. «اهـ» is read «انتهى», «1326هـ» «1326 للهجرة».
- Not read: page numbers, verse numbers (`.src`), footnotes. Quran verses (`.q`) are skipped with a 0.8 s pause (the model's licence forbids recitation).
- If the reader hides the editor's headings (settings), the player skips them.

## Pipeline
1. `cd tools/tts && python3 extract_all.py ../../reader/site/index.html paras.json` — 153 items in reading order (124 paragraphs + 29 headings), 50,659 characters.
2. `python3 make_notebook.py` builds `Fasih-قراءة-الكتاب.ipynb` with `paras.json` and `fasih_book.py` embedded. Open it from GitHub in Colab (`https://colab.research.google.com/github/samehshakeraly/tahrir-al-miqyas/blob/main/tools/tts/<notebook>`), runtime T4, Run all. It writes `<id>.mp3` per item to Drive `fasih-audio/tahrir-al-miqyas/` (resumable) and zips them to `fasih-audio/tahrir-al-miqyas-audio.zip`.
2b. Getting the files out of Colab: the Drive connector refuses files over 10 MB, so the mp3s were zipped in parts under 10 MB in Colab (`ls *.mp3 | split -n l/3`, then `zip -0` per list) and each part downloaded.
2c. Check every item's duration against its length (about 9.3 characters a second). Short headings and the basmala can carry extra babble after the words: find the first silence (`ffmpeg -af silencedetect=n=-38dB:d=0.25`) and cut 0.2 s after it. On 21 Dec 2026 this was needed for b1, s10, s20, s23, p_1 and p_116.
3. `python3 combine.py <dir of mp3> ../../reader/site/audio paras.json` — joins items in reading order into ~10-minute `aNN.mp3` files plus `map.json` {id: [file, start_s, end_s]}.
4. `python3 tools/build.py` — when `reader/site/audio/map.json` exists the build keeps the player and the audio note and embeds the map; otherwise it strips them.

If the text of a paragraph changes, regenerate that item (`ONLY` in the notebook, e.g. `p_12,s3`), then rerun steps 3–4.
