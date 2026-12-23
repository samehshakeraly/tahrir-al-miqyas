"""Compare the footnotes of the Word file with those of text/النص.md, one by one and in order.

Usage: python3 tools/word/check_word.py BOOK.docx   (exit code 1 on any difference)
"""
import difflib, html, os, re, sys, zipfile
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/'

def norm(s): return re.sub(r'\W', '', html.unescape(s))
def runs(xml): return ''.join(re.findall(r'<w:t(?: [^>]*)?>([^<]*)', xml))
def source(s):
    s = re.sub(r'\[([^\]]+)\]\(https?://[^)\s]+\)', r'\1', s)
    s = re.sub(r'(\d)\s*–\s*(\d)', r'\1 إلى \2', s)           # same replacements as glyphs() in word.py
    return norm(s.replace('ﷺ', 'صلّى الله عليه وسلّم'))

text = open(R + 'text/النص.md', encoding='utf-8').read()
want = [source(x) for x in re.findall(r'\{FN:([^}]*)\}', text)]
z = zipfile.ZipFile(sys.argv[1])
notes = {i: norm(runs(b)) for i, b in re.findall(r'<w:footnote w:id="(\d+)">(.*?)</w:footnote>', z.read('word/footnotes.xml').decode(), re.S)}
got = [notes[i] for i in re.findall(r'<w:footnoteReference w:id="(\d+)"', z.read('word/document.xml').decode())]

bad = 0
for op, a, b, c, d in difflib.SequenceMatcher(None, want, got, autojunk=False).get_opcodes():
    if op != 'equal':
        bad += 1
        print(op, f'{a + 1}-{b}', [x[:120] for x in want[a:b]], '|', [x[:120] for x in got[c:d]])
print('هوامش', len(got), 'من', len(want), '| فروق', bad)
sys.exit(bool(bad))
