"""paras.json for «تحرير المقياس»: paragraphs and headings in reading order.

Read, in document order inside <main id="read"> (not the study or the indexes):
  h2[id]      the author's red heading «القياس» (b1)
  h3.sec      the editor's headings s1…s28 (Sameh, 21 Dec 2026: read them, the epistle has almost
              no headings of its own); only the <span> title, not the «من المحقق» tag
  p[id^=p_]   the text paragraphs, the three taqariz included (Sameh, 21 Dec 2026)
Paragraph cleaning is extract.py's (from the Tuhfa repo).
Usage: python3 extract_all.py ../../reader/site/index.html paras.json
"""
import json, re, sys
from bs4 import BeautifulSoup
from extract import DROP, SPLIT, clean as _clean


def clean(t: str) -> str:
    """extract.clean, then «اهـ» is read «انتهى» and «1326هـ» «1326 للهجرة»."""
    t = _clean(t)
    t = re.sub(r"(\d+)\s*هـ", r"\1 للهجرة", t)
    return re.sub(r"(?<![ء-ي])اهـ", "انتهى", t)

def main(src, dst):
    soup = BeautifulSoup(open(src, encoding="utf-8").read(), "html.parser")
    items = []
    for e in soup.find("main", id="read").find_all(["h2", "h3", "p"]):
        cls = e.get("class") or []
        if e.name == "h2" and e.get("id"):
            items.append({"id": e["id"], "segs": [clean(e.get_text()) + "."], "verses": 0})
        elif e.name == "h3" and "sec" in cls:
            items.append({"id": e["id"], "segs": [clean(e.find("span").get_text()) + "."], "verses": 0})
        elif e.name == "p" and (e.get("id") or "").startswith("p_"):
            for sel in DROP:
                for x in e.select(sel):
                    x.decompose()
            for br in e.find_all("br"):
                br.replace_with(". ")
            verses = len(e.select("span.q"))
            for x in e.select("span.q"):
                x.replace_with(SPLIT)
            segs = [clean(s) for s in e.get_text().split(SPLIT)]
            segs = [s for s in segs if re.search(r"[ء-ي]", s)]
            items.append({"id": e["id"], "segs": segs, "verses": verses})
    json.dump(items, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    chars = sum(len(s) for it in items for s in it["segs"])
    print(f"items {len(items)} (headings {sum(1 for i in items if not i['id'].startswith('p_'))})  "
          f"chars {chars}  verses skipped {sum(i['verses'] for i in items)}  empty {sum(1 for i in items if not i['segs'])}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
