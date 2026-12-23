"""Post-process the pandoc docx: A4 page with RTL section and page numbers, embedded Somar Sans, TOC update on open.
Usage: python3 tools/word_post.py IN.docx OUT.docx FONTDIR   (FONTDIR holds SomarSans-Regular.ttf and SomarSans-Bold.ttf)
"""
import sys, zipfile, re, uuid
IN, OUT, FD = sys.argv[1:4]
zin = zipfile.ZipFile(IN)
files = {n: zin.read(n) for n in zin.namelist() if not n.endswith('/')}

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'

# footer with centred page number
files['word/footer1.xml'] = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr xmlns:w="{W}" xmlns:r="{REL}">'
    '<w:p><w:pPr><w:bidi/><w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:rFonts w:ascii="Somar Sans" w:hAnsi="Somar Sans" w:cs="Somar Sans"/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r>'
    '<w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>').encode()
rels = files['word/_rels/document.xml.rels'].decode()
rels = rels.replace('</Relationships>', '<Relationship Id="rIdFtr1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>')
ct = files['[Content_Types].xml'].decode()
ct = ct.replace('</Types>', '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>')

doc = files['word/document.xml'].decode()
SECT = ('<w:sectPr><w:footerReference w:type="default" r:id="rIdFtr1"/><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1418" w:right="1418" w:bottom="1418" w:left="1418" w:header="709" w:footer="709" w:gutter="0"/>'
        '<w:titlePg/><w:bidi/></w:sectPr>')
doc, n = re.subn(r'<w:sectPr\b.*?</w:sectPr>|<w:sectPr\b[^>]*/>', SECT, doc, flags=re.S)
if n == 0: doc = doc.replace('</w:body>', SECT + '</w:body>')
if 'xmlns:r=' not in doc[:2000]: doc = doc.replace('<w:document ', f'<w:document xmlns:r="{REL}" ', 1)
# tables right-to-left
doc = re.sub(r'(<w:tblPr>(?:<w:tblStyle [^>]*/>)?)(?!<w:bidiVisual/>)', r'\1<w:bidiVisual/>', doc)
doc = re.sub(r'(<w:tblLook [^>]*/>)<w:jc w:val="[a-z]+" ?/>', r'<w:jc w:val="center"/>\1', doc)
# tables: full text width, grid scaled to 9070 twips keeping pandoc's proportions
def fullw(m):
    t = m.group(0)
    t = re.sub(r'<w:tblW [^>]*/>', '<w:tblW w:type="pct" w:w="5000"/>', t, count=1)
    cols = [int(c) for c in re.findall(r'<w:gridCol w:w="(\d+)" ?/>', t)]
    if cols:
        tot = sum(cols); new = [round(c * 9070 / tot) for c in cols]; it = iter(new)
        t = re.sub(r'<w:gridCol w:w="\d+" ?/>', lambda _: f'<w:gridCol w:w="{next(it)}"/>', t)
    return t
doc = re.sub(r'<w:tblPr>.*?</w:tblGrid>', fullw, doc, flags=re.S)
# in RTL paragraphs Word reads left/right relative to direction: drop pandoc's cell 'left' so they align to the start
doc = re.sub(r'(<w:pPr>(?:(?!</w:pPr>).)*?)<w:jc w:val="left" ?/>', r'\1', doc)
# pStyle must be the first child of pPr
doc = re.sub(r'<w:pPr>((?:(?!</w:pPr>).)*?)(<w:pStyle [^>]*/>)', r'<w:pPr>\2\1', doc)
# adjacent notes: a raised comma between the two numbers, otherwise 36 and 37 read as one number
doc = re.sub(r'(<w:footnoteReference [^>]*/></w:r>)(?=<w:r>(?:<w:rPr>(?:(?!</w:rPr>).)*</w:rPr>)?<w:footnoteReference )',
             r'\1<w:r><w:rPr><w:vertAlign w:val="superscript"/><w:rtl/></w:rPr><w:t xml:space="preserve">، </w:t></w:r>', doc, flags=re.S)
files['word/document.xml'] = doc.encode()

# embed fonts (ECMA-376 obfuscation: XOR first 32 bytes with reversed GUID bytes)
ft = files['word/fontTable.xml'].decode()
frels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
emb = ''
for i, (tag, fn) in enumerate([('embedRegular', 'SomarSans-Regular.ttf'), ('embedBold', 'SomarSans-Bold.ttf')], 1):
    g = uuid.uuid4(); key = bytes(reversed(g.bytes))
    data = bytearray(open(f'{FD}/{fn}', 'rb').read())
    for j in range(32): data[j] ^= key[j % 16]
    files[f'word/fonts/font{i}.odttf'] = bytes(data)
    frels.append(f'<Relationship Id="rIdF{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/font" Target="fonts/font{i}.odttf"/>')
    emb += f'<w:{tag} r:id="rIdF{i}" w:fontKey="{{{str(g).upper()}}}"/>'
files['word/_rels/fontTable.xml.rels'] = (''.join(frels) + '</Relationships>').encode()
font = f'<w:font w:name="Somar Sans"><w:charset w:val="00"/><w:family w:val="auto"/><w:pitch w:val="variable"/>{emb}</w:font>'
ft = re.sub(r'<w:font w:name="Somar Sans">.*?</w:font>', '', ft, flags=re.S)
ft = re.sub(r'(<w:fonts\b[^>]*>)', r'\1' + font.replace('\\', '\\\\'), ft, count=1)
if 'xmlns:r=' not in ft: ft = ft.replace('<w:fonts ', f'<w:fonts xmlns:r="{REL}" ', 1)
files['word/fontTable.xml'] = ft.encode()
if 'Extension="odttf"' not in ct:
    ct = ct.replace('<Default ', '<Default Extension="odttf" ContentType="application/vnd.openxmlformats-officedocument.obfuscatedFont"/><Default ', 1)
files['[Content_Types].xml'] = ct.encode(); files['word/_rels/document.xml.rels'] = rels.encode()

st = files['word/settings.xml'].decode()
st = st.replace('<w:embedSystemFonts', '<w:embedTrueTypeFonts/><w:embedSystemFonts', 1) if '<w:embedSystemFonts' in st else re.sub(r'(<w:settings\b[^>]*>)', r'\1<w:embedTrueTypeFonts/>', st, count=1)
files['word/settings.xml'] = st.encode()

z = zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED)
order = ['[Content_Types].xml'] + [n for n in files if n != '[Content_Types].xml']
for n in order: z.writestr(n, files[n])
z.close(); print('post ok', len(files), 'parts')
