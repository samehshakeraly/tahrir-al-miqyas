"""Extract the readable text of a manuscript reader into paras.json for Fasih-TTS.

Audio items: the paragraphs of <main id="read"> that carry an id "pN" (the reader's own
paragraph anchors). Each item keeps that id, so the audio file pN.mp3 belongs to <p id="pN">.

Removed before reading: footnote buttons (.fn), folio buttons (.f), source references
(.src, .qref), uncertain-reading marks (.unc), verse separators (.d), and brackets.
Kept: the author's additions (.add) and uncertain readings (.u), which are part of the text.
Poetry: "***" between hemistichs becomes a comma pause, a line break a full stop.
Quran verses (.q) are not read: the paragraph is split there into segments, and the
audio leaves a short pause between segments.

Usage: python3 extract.py reader.html paras.json
"""
import json
import re
import sys

from bs4 import BeautifulSoup

DROP = ["button.fn", "button.f", "span.src", "span.qref", "span.unc", "span.d"]
SPLIT = "\u0000"  # where a verse was


def clean(t: str) -> str:
    t = t.replace("[…]", " ").replace("…", " ")
    t = t.replace("***", "، ")
    t = re.sub(r"[\[\]«»\"“”()]", " ", t)
    t = re.sub(r"\s+([،؛:.؟!])", r"\1", t)
    t = re.sub(r"([،؛:.؟!])(?:\s*[،؛:.؟!])+", r"\1", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t.strip(" ،؛:")


def main(src: str, out: str) -> None:
    soup = BeautifulSoup(open(src, encoding="utf-8").read(), "html.parser")
    main_el = soup.find("main", id="read")
    items = []
    for p in main_el.select("p[id^=p]"):
        for sel in DROP:
            for e in p.select(sel):
                e.decompose()
        for br in p.find_all("br"):
            br.replace_with(". ")
        verses = len(p.select("span.q"))
        for e in p.select("span.q"):
            e.replace_with(SPLIT)
        segs = [clean(s) for s in p.get_text().split(SPLIT)]
        segs = [s for s in segs if re.search(r"[ء-ي]", s)]
        items.append({"id": p["id"], "segs": segs, "verses": verses})
    json.dump(items, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)

    chars = sum(len(s) for it in items for s in it["segs"])
    words = sum(len(s.split()) for it in items for s in it["segs"])
    empty = sum(1 for it in items if not it["segs"])
    print(f"paragraphs {len(items)}  with text {len(items) - empty}  "
          f"words {words}  chars {chars}  verses skipped {sum(i['verses'] for i in items)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
