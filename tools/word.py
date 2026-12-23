"""Build the Word edition: text/النص.md + reader/study.html + reader/idx.html -> build/book.md -> docx (via pandoc).

Usage: python3 tools/word.py OUT.docx REFERENCE.docx
Markup mapping (same as tools/build.py):
  {R:..} red ink -> char style Red      {ADD:..} author's addition -> Addition (light-blue shading)
  {U:..} uncertain reading -> Uncertain (dotted underline)
  {Q:text|ref} -> ﴿text﴾ [ref]           {FN:..} -> real Word footnote (markdown links kept)
  [صN] -> PageMark                       <!--SEC: t--> -> heading 3 in [ ] (editor heading)
  {V:a|b} -> verse table row             ## t -> heading 2
"""
import re, sys, os, subprocess, html
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
OUT, REF = sys.argv[1], sys.argv[2]
TOCJ = sys.argv[3] if len(sys.argv) > 3 else None   # JSON from toc_pages.py: [[title, page], ...]
B = R + 'build/'; os.makedirs(B, exist_ok=True)

def glyphs(s):
    # Somar Sans has no en dash or ellipsis
    s = re.sub(r'(\d)\s*–\s*(\d)', r'\1 إلى \2', s)
    s = s.replace('ﷺ', 'صلّى الله عليه وسلّم')  # not in Somar Sans
    s = re.sub(r'\s*۝\s*', '﴾ ﴿', s)       # end-of-ayah mark: not in Somar Sans
    return s.replace('–', '-').replace('…', '...')

ESC = re.compile(r'([\\*_\[\]<>#`|~^$@])')
def esc(t): return ESC.sub(r'\\\1', t)

LINK = re.compile(r'\[([^\]]+)\]\((https?://[^)\s]+)\)')
def esc_links(t):
    out, i = [], 0
    for m in LINK.finditer(t):
        out.append(esc(t[i:m.start()])); out.append('[' + esc(m.group(1)) + '](' + m.group(2) + ')'); i = m.end()
    out.append(esc(t[i:])); return ''.join(out)

TOK = re.compile(r'\{(R|ADD|U):([^}]*)\}|\{Q:([^|}]*)\|([^}]*)\}|\{FN:([^}]*)\}|\[ص(\d+)\]')
def inline(s):
    out, i = [], 0
    for m in TOK.finditer(s):
        out.append(esc(s[i:m.start()])); i = m.end()
        if m.group(1):
            st = {'R': 'Red', 'ADD': 'Addition', 'U': 'Uncertain'}[m.group(1)]
            out.append(f'[{esc(m.group(2))}]{{custom-style="{st}"}}')
        elif m.group(3) is not None:
            out.append(f'[﴿{esc(m.group(3))}﴾]{{custom-style="Quran"}} [\\[{esc(m.group(4))}\\]]{{custom-style="QuranRef"}}')
        elif m.group(5) is not None:
            out.append('^[' + esc_links(m.group(5)) + ']')
        else:
            out.append(f'[\\[ص{m.group(6)}\\]]{{custom-style="PageMark"}}')
    out.append(esc(s[i:])); return ''.join(out)

# ---------- text blocks (same tokeniser as build.py) ----------
raw = glyphs(open(R + 'text/النص.md', encoding='utf-8').read())
blocks, pending = [], ''
for line in raw.split('\n'):
    line = line.rstrip()
    if not line: continue
    if re.fullmatch(r'\[ص(\d+)\]', line): pending += line + ' '; continue
    if line.startswith('<!--SEC'): blocks.append(('sec', re.search(r'SEC:\s*(.*?)-->', line).group(1))); continue
    if line.startswith('## '): blocks.append(('h2', pending + line[3:])); pending = ''; continue
    if line == 'بسم الله الرحمن الرحيم': blocks.append(('basmala', pending + line)); pending = ''; continue
    vm = re.fullmatch(r'\{V:(.*)\|(.*)\}', line)
    if vm:
        row = (pending + vm.group(1), vm.group(2))
        if blocks and blocks[-1][0] == 'poem': blocks[-1][1].append(row)
        else: blocks.append(('poem', [row]))
        pending = ''; continue
    if pending and blocks and blocks[-1][0] == 'p' and not re.search(r'[.:؟!]$', re.sub(r'\{FN:[^}]*\}$', '', blocks[-1][1])):
        blocks[-1] = ('p', blocks[-1][1] + ' ' + pending + line)
    else:
        blocks.append(('p', pending + line))
    pending = ''

def div(style, body): return f'::: {{custom-style="{style}"}}\n{body}\n:::\n'

md = []
for t, s in blocks:
    if t == 'sec': md.append(f'### \\[{esc(s)}\\]\n')
    elif t == 'h2': md.append(div('BookHeading', inline(s)))
    elif t == 'basmala': md.append(div('Basmala', inline(s)))
    elif t == 'poem':
        rows = '\n'.join(f'| {inline(a)} | {inline(b)} |' for a, b in s)
        md.append(div('Verse', '|  |  |\n|:-:|:-:|\n' + rows))
    else: md.append(inline(s) + '\n')
TEXT = '\n'.join(md)

# ---------- study and indexes (HTML -> markdown via pandoc) ----------
def html2md(path, strip_links=False):
    h = glyphs(open(path, encoding='utf-8').read())
    h = re.sub(r'</?details[^>]*>|<summary>.*?</summary>', '', h, flags=re.S)
    if strip_links: h = re.sub(r'<a class="ixp"[^>]*>(.*?)</a>', r'\1', h)
    # column widths for the index tables
    h = h.replace('<thead><tr><th>الآية</th>', '<colgroup><col width="58%"><col width="27%"><col width="15%"></colgroup><thead><tr><th>الآية</th>')
    h = h.replace('<thead><tr><th>مطلع القطعة</th>', '<colgroup><col width="48%"><col width="22%"><col width="15%"><col width="15%"></colgroup><thead><tr><th>مطلع القطعة</th>')
    h = re.sub(r'<figure><img ([^>]*?)alt="[^"]*"([^>]*)><figcaption>(.*?)</figcaption></figure>',
               lambda m: '<figure><img ' + m.group(1) + 'alt="' + re.sub('<[^>]+>', '', m.group(3)).replace('"', '&quot;') + '"' + m.group(2) + '></figure>', h, flags=re.S)
    h = h.replace('src="pages/', f'src="{R}reader/site/pages/')
    h = re.sub(r'<h3 class="st"[^>]*>(.*?)</h3>', r'<h2>\1</h2>', h)
    h = re.sub(r'<h4>(.*?)</h4>', r'<h3>\1</h3>', h)
    h = re.sub(r'<p class="stlead">', '<p>', h)
    r = subprocess.run(['pandoc', '-f', 'html', '-t', 'markdown-raw_html-native_divs-native_spans-fenced_divs-bracketed_spans-link_attributes', '--wrap=none'],
                       input=h, capture_output=True, text=True, check=True)
    return r.stdout

STUDY = html2md(R + 'reader/study.html')
INDEX = html2md(R + 'reader/idx.html', strip_links=True)

READER = 'https://claude.ai/artifact/1NfXta7Q9q4j6ohxpqjUi1'
COVER = '\n'.join([
    div('CoverTitle', 'تحرير المقياس في تقرير القياس'),
    div('CoverAuthor', 'تأليف الشيخ عثمان أبي المحاسن ابن مصطفى الطبّاع الغزّي الحنفيّ'),
    div('CoverNote', '(1300 إلى 1370هـ = 1882 إلى 1950م)'),
    div('CoverNote', 'حُقّق على نسخة المؤلّف بخطّه، المؤرّخة 8 رجب 1326هـ'),
    div('CoverNote', 'غزّة، مشروع عيون على التراث (Eyes on Heritage) MS 21، مصوّرة مكتبة HMML (vHMML 881328)'),
    div('Waqf', 'هذا التحقيق وقفٌ لله تعالى'),
    div('CoverNote', 'تمّ إنجازه عبر استخدام أدوات الذكاء الاصطناعي، أحد مشاريع سامح شاكر عبد العزيز الخيرية'),
    div('CoverNote', '\u200e\\@samehshakeraly\u200e'),
    div('CoverNote', f'القارئ التفاعليّ بجانب صور المخطوطة: [{READER}]({READER})'),
    div('CoverNote', 'النسخة الأولى، 21 ديسمبر 2026'),
])
import json
def toc_xml():
    from xml.sax.saxutils import escape as x
    ents = json.load(open(TOCJ, encoding='utf-8'))['entries'] if TOCJ else []
    L1 = {'دراسة الكتاب', 'النصّ المحقّق', 'الفهارس'}
    RPR = '<w:rPr><w:rtl/></w:rPr>'
    begin = '<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \\o "1-2" \\h \\z \\u </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r>'
    end = '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
    if not ents:
        return '\n```{=openxml}\n<w:p>' + begin + '<w:r><w:t>حدّث الحقل لعرض المحتويات.</w:t></w:r>' + end + '</w:p>\n```\n'
    ps = []
    for i, (t, pg) in enumerate(ents):
        st = 'TOC1' if t in L1 else 'TOC2'
        body = f'<w:r>{RPR}<w:t xml:space="preserve">{x(t)}</w:t></w:r><w:r><w:tab/></w:r><w:r>{RPR}<w:t>{x(pg)}</w:t></w:r>'
        ps.append(f'<w:p><w:pPr><w:pStyle w:val="{st}"/></w:pPr>' + (begin if i == 0 else '') + body + (end if i == len(ents) - 1 else '') + '</w:p>')
    return '\n```{=openxml}\n' + ''.join(ps) + '\n```\n'
BREAK = '\n```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```\n'
book = '\n'.join([
    COVER, BREAK,
    div('TOC Heading', 'المحتويات'), toc_xml(), BREAK,
    '# دراسة الكتاب\n', STUDY, BREAK,
    '# النصّ المحقّق\n', TEXT, BREAK,
    '# الفهارس\n', INDEX,
])
open(B + 'book.md', 'w', encoding='utf-8').write(book)
# superscript off: it silently swallowed two adjacent notes, ^[..]»^[..]; the other extensions are unused here and can also misread the text
FROM = 'markdown-smart-superscript-subscript-citations-tex_math_dollars'
subprocess.run(['pandoc', B + 'book.md', '-f', FROM, '-o', OUT, '--reference-doc', REF, '-M', 'dir=rtl', '-M', 'lang=ar', '--resource-path', R], check=True)
print('notes', book.count('^['), 'chars', len(book))
