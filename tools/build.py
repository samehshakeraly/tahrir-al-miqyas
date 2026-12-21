import re, json, html, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
TPL = R + 'reader/tpl.html'
raw = open(R + 'text/النص.md', encoding='utf-8').read()

notes = []
def mdlinks(t): return re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+)\)', r'<a href="\2" target="_blank" rel="noopener">\1</a>', t)
def plain(s): return html.escape(re.sub(r'<[^>]+>', '', s), quote=True)

def inline(s):
    s = re.sub(r'\{R:([^}]*)\}', r'<span class="r">\1</span>', s)
    s = re.sub(r'\{ADD:([^}]*)\}', r'<span class="add">\1</span>', s)
    s = re.sub(r'\{U:([^}]*)\}', r'<span class="u">\1</span>', s)
    s = re.sub(r'\{Q:([^|}]*)\|([^}]*)\}', r'<span class="q">﴿\1﴾</span> <span class="src">[\2]</span>', s)
    def fn(m):
        notes.append(m.group(1)); n = len(notes)
        return f'<button class="fn" data-n="{n}" data-note="{plain(re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", m.group(1)))}" aria-label="هامش {n}">{n}</button>'
    s = re.sub(r'\{FN:([^}]*)\}', fn, s)
    s = re.sub(r'\[ص(\d+)\]', lambda m: f'<button class="f" data-f="{m.group(1)}" id="p{m.group(1)}">ص{m.group(1)}</button>', s)
    return s

# tokenise into blocks
blocks = []   # (type, text)
pending = ''
for line in raw.split('\n'):
    line = line.rstrip()
    if not line: continue
    m = re.fullmatch(r'\[ص(\d+)\]', line)
    if m: pending += line + ' '; continue
    if line.startswith('<!--SEC'):
        blocks.append(('sec', line)); continue
    if line.startswith('## '):
        blocks.append(('h2', pending + line[3:])); pending = ''; continue
    if line == 'بسم الله الرحمن الرحيم':
        blocks.append(('basmala', pending + line)); pending = ''; continue
    vm = re.fullmatch(r'\{V:(.*)\|(.*)\}', line)
    if vm:
        verse = vm.group(1) + ' *** ' + vm.group(2)
        if pending and blocks and blocks[-1][0] == 'poem':
            blocks[-1] = ('poem', blocks[-1][1] + '<br>' + pending + verse)
        elif blocks and blocks[-1][0] == 'poem':
            blocks[-1] = ('poem', blocks[-1][1] + '<br>' + verse)
        else:
            blocks.append(('poem', pending + verse))
        pending = ''; continue
    # prose
    if pending and blocks and blocks[-1][0] == 'p' and not re.search(r'[.:؟!]$', re.sub(r'\{FN:[^}]*\}$', '', blocks[-1][1])):
        blocks[-1] = ('p', blocks[-1][1] + ' ' + pending + line)
    else:
        blocks.append(('p', pending + line))
    pending = ''

out = []; k = 0; c = 0; pn = 0
for t, s in blocks:
    if t == 'sec':
        k += 1; title = re.search(r'SEC:\s*(.*?)-->', s).group(1)
        out.append(f'<h3 class="sec" id="s{k}"><span>{title}</span><em title="عنوان مضاف من المحقق، ليس في الأصل">من المحقق</em></h3>')
    elif t == 'h2':
        c += 1; out.append(f'<h2 id="b{c}">{inline(s)}</h2>')
    elif t == 'basmala':
        pn += 1; out.append(f'<p class="basmala" id="p_{pn}">{inline(s)}</p>')
    elif t == 'poem':
        pn += 1; out.append(f'<p class="poem" id="p_{pn}">{inline(s)}</p>')
    else:
        pn += 1; out.append(f'<p id="p_{pn}">{inline(s)}</p>')
text = '\n'.join(out)
pages = sorted(set(int(x) for x in re.findall(r'data-f="(\d+)"', text)))
folios = {str(n): f'p{n:02d}' for n in pages}

t = open(TPL, encoding='utf-8').read()
# audio: kept when reader/site/audio/map.json exists (tools/tts/README.md), else stripped
AUDIO_MAP = R + 'reader/site/audio/map.json'
HAS_AUDIO = os.path.exists(AUDIO_MAP)
for a, b in [] if HAS_AUDIO else [('<!--AUDIO-BTN-->', '<!--AUDIO-BTN-END-->'), ('<!--AUDIO-NOTE-->', '<!--AUDIO-NOTE-END-->'), ('<!--AUDIO-HTML-->', '<!--AUDIO-HTML-END-->'), ('/*AUDIO-JS*/', '/*AUDIO-JS-END*/'), ('/*AUDIO-CSS*/', '/*AUDIO-CSS-END*/')]:
    t = re.sub(re.escape(a) + '.*?' + re.escape(b), '', t, flags=re.S)
TITLE = 'تحرير المقياس في تقرير القياس — عثمان الطباع الغزي'
t = t.replace('<title>تحفة ذوي الألباب في محاسن الآداب — العلائي</title>', f'<title>{TITLE}</title>\n<meta name="claude:search" content="قارئ تفاعلي لتحقيق مخطوطة عربية بخط مؤلفها في أصول الفقه: رسالة في القياس. يعرض النص المحقق في الوسط وصورة صفحة المخطوطة بجانبه، مع فهرس وبحث وهوامش. نشرة إلكترونية، تحقيق مخطوطات، كتاب تراثي.">')
t = t.replace('<b>تحفة ذوي الألباب في محاسن الآداب</b><small>البدر محمد بن أحمد العلائي الحنفي (ولد 856هـ) · بخط المؤلف، 890هـ · برنستون، جاريت 1366Y</small>',
              '<b>تحرير المقياس في تقرير القياس</b><small>عثمان أبو المحاسن الطبّاع الغزّي الحنفي (1882–1950م) · بخط المؤلف، 1326هـ · غزة، Eyes on Heritage MS 21</small>')
t = t.replace('الورقة <b id="curF">2ب</b><span class="tot"> من 58</span>', 'الصفحة <b id="curF">1</b><span class="tot"> من 52</span>')
t = t.replace('الأصل المخطوط · الورقة <b id="msF">2ب</b>', 'الأصل المخطوط · الصفحة <b id="msF">1</b>')
t = t.replace('aria-label="الورقة السابقة"', 'aria-label="الصفحة السابقة"').replace('aria-label="الورقة التالية"', 'aria-label="الصفحة التالية"')
t = t.replace('اضغط رقم أي ورقة في النص لعرضها', 'اضغط رقم أي صفحة في النص لعرضها')
t = t.replace('<label for="addT">تمييز إلحاقات المؤلف في الحواشي</label>', '<label for="addT">تمييز إلحاقات المؤلف في الحواشي وبين الأسطر</label>')
t = t.replace('<label for="srcT">إظهار الإحالات إلى «الجامع» وأرقام الآيات</label>', '<label for="srcT">إظهار أرقام الآيات</label>')
t = t.replace('placeholder="ابحث في النص… مثال: الحكمة"', 'placeholder="ابحث في النص… مثال: القياس"')
WAQF = '<div class="waqf"><div class="wt">هذا التحقيق وقفٌ لله تعالى</div><div class="wd">تمّ إنجازه عبر استخدام أدوات الذكاء الاصطناعي — أحد مشاريع <b>سامح شاكر عبد العزيز</b> الخيرية</div><div class="wh">@samehshakeraly</div></div>'
about = re.search(r'<div class="sample">.*?</details>', t, flags=re.S).group(0)
NEW_ABOUT = WAQF + '''<div class="sample">النصّ كاملًا: المتن ص1–49 والتقاريظ ص50–52، ومعه الدراسة والفهارس (21 ديسمبر 2026).</div>
  <details class="about"><summary>عن المخطوطة وطريقة التحقيق</summary><div class="in">
   <p style="font-size:15px;line-height:1.95;margin:0 0 .6em">رسالةٌ في القياس من أصول الفقه، كتبها الشيخ عثمان أبو المحاسن ابن مصطفى الطبّاع الغزّي الحنفي (1882–1950م)، مؤرّخ غزّة وصاحب «إتحاف الأعزّة في تاريخ غزّة». ألّفها بعد عودته من الأزهر لمّا قرأ «الدرس الخاصّ» في مبحث القياس بمحضر علماء غزّة سنة 1322هـ، بعد أن طالع فيه أكثر من خمسة عشر كتابًا من كتب الأصول. والنسخة بخطّ المؤلّف بالرقعة، 16–19 سطرًا في الصفحة، بترقيم صفحات حديث، والعناوين وبعض الكلمات بالحمرة، وفي آخرها تقاريظ. وهي محفوظة في غزة (مشروع Eyes on Heritage، MS 21)، وصوّرتها مكتبة HMML في 4 يونيو 2023 (vHMML 881328).</p>
   <ul>
    <li>الإملاء حديث، وعلامات الترقيم وتقسيم الفقرات من وضع المحقق. والنقط الحمراء التي يفصل بها المؤلّف بين الجمل لم تُثبت، وقام مقامها الترقيم.</li>
    <li>رقم الصفحة في النص مثل <span class="f" style="cursor:default">ص3</span> يدل على بداية الصفحة في الأصل، والضغط عليه يعرض صورتها.</li>
    <li>ما كُتب بالأحمر في الأصل مميَّز بالأحمر، والآيات بين ﴿ ﴾ ورقمها بين [ ].</li>
    <li><span class="add">ما كان بخلفية زرقاء فاتحة</span> فهو إلحاقٌ كتبه المؤلف فوق السطر أو في الهامش، وموضعه مبيَّن في الهامش.</li>
    <li><span class="u">ما تحته خط منقّط أزرق</span> قراءةٌ ظنية.</li>
    <li>العناوين الزرقاء الصغيرة مضافة من المحقق للتسهيل، وليست في الأصل.</li>
    <li>صور الصفحات مأخوذة من عارض vHMML، وهي للمطالعة لا للطباعة.</li>
   {AUDIO_NOTE}</ul></div></details>'''
AUDIO_NOTE = ('<li>القراءة الصوتية (زرّ «استمع» في الشريط العلويّ): صوتٌ آليّ لفقرات المتن والتقاريظ، ومعها عنوان المؤلّف «القياس» وعناوين المحقّق، '
              'بنموذج Fasih-TTS-V1 (NightPrince، برخصة Coqui Public Model License للاستعمال غير التجاريّ)، ومعه مشكِّل CATT للكلمات التي لم يضبطها المحقّق، وما ضبطه المحقّق يُقرأ كما ضُبط. '
              'لا تُقرأ أرقام الصفحات ولا أرقام الآيات ولا الهوامش، وتُقرأ إلحاقات المؤلّف، و«اهـ» تُقرأ «انتهى». والآيات بتلاوة الشيخ عبد الباسط عبد الصمد (من everyayah.com)، يُقتطع منها ما اقتبسه المؤلّف وحده بمحاذاةٍ آليّة للكلمات، وما اقتبس منه كلمةً واحدة يُتخطّى بوقفة قصيرة. '
              'والتشكيل الآليّ قد يخطئ، فالمعتمد هو النصّ المكتوب. وللاستماع من فقرةٍ بعينها: افتح المشغّل ثمّ اضغط الفقرة. وإذا أُخفيت عناوين المحقّق من الإعدادات تخطّاها الصوت.</li>') if HAS_AUDIO else ''
NEW_ABOUT = NEW_ABOUT.replace('{AUDIO_NOTE}', AUDIO_NOTE)
t = t.replace(about, NEW_ABOUT)
STUDY = open(R + 'reader/study.html', encoding='utf-8').read()
t = t.replace('{{STUDY}}', STUDY).replace('{{AUDIO_MAP}}', open(AUDIO_MAP).read().strip() if HAS_AUDIO else '{}').replace('{{INDEX}}', open(R + 'reader/idx.html', encoding='utf-8').read())
END = ''
notes_html = ''.join(f'<li id="n{i+1}">{mdlinks(n)}</li>' for i, n in enumerate(notes))
t = t.replace('{{TEXT}}', text).replace('{{NOTES}}', notes_html).replace('{{FOLIOS}}', json.dumps(folios, ensure_ascii=False)).replace('{{END}}', END)
# page labels in script
t = t.replace('الورقة ${fl.khatima}', 'الصفحة ${fl.khatima}').replace("` · الورقة ${f}`", "` · الصفحة ${f}`")
t = t.replace("pop.textContent=b.dataset.note;", "{const li=document.getElementById('n'+b.dataset.n);if(li)pop.innerHTML=li.innerHTML;else pop.textContent=b.dataset.note}")
t = t.replace('.notes li:target{', '.notes a,.pop a{color:var(--gold)}.notes li:target{')
IXJS = "$$('#idx a.ixp').forEach(a=>a.onclick=e=>{e.preventDefault();const f=a.dataset.f;show(f);const b=document.getElementById('p'+f);if(b){b.scrollIntoView({block:'start',behavior:'instant'});scrollBy({top:-innerHeight*0.25,behavior:'instant'})}if(narrow()){$('#ms').classList.add('sheet');$('#scrim').hidden=false}});"
anchor = "$('#prevF').onclick="
assert t.count(anchor) == 1
t = t.replace(anchor, IXJS + '\n' + anchor)
head, body = t.split('</style>', 1)
head += '.study a.ixp{color:var(--gold);text-decoration:none;font-variant-numeric:tabular-nums;padding:0 1px}.study a.ixp:hover{text-decoration:underline}.study table.ixt tbody th{width:auto;text-align:center}\n'
head += '.read p.basmala{text-align:center;font-family:var(--quran);font-weight:700;font-size:calc(var(--fs) + 2px)}\n'
t = '<!DOCTYPE html>\n<html lang="ar" dir="rtl">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n' + head + '</style>\n</head>\n<body>' + body + '\n</body>\n</html>\n'
open(R + 'reader/site/index.html', 'w', encoding='utf-8').write(t)
print('pages', pages, 'paras', pn, 'secs', k, 'h2', c, 'notes', len(notes),
      'imgs ok', all(os.path.exists(R + 'reader/site/pages/' + v + '.jpg') for v in folios.values()),
      'idx', t.count('class="ixp"'), 'leftover', re.findall(r'\{[A-Z]+:|\(red|\{\{|الورقة', t)[:10])
