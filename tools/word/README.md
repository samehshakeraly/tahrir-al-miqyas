# نسخة Word

1. `python3 tools/word/otf2ttf.py <مجلد خطوط Somar Sans OTF>` يكتب `fonts/SomarSans-{Regular,Bold}.ttf` (Word يضمّن TrueType فقط). ثبّتهما في `~/.fonts` ليعرضهما LibreOffice.
2. `python3 tools/word/mkref.py` (يُشغَّل من مجلد فيه `ref/` من `pandoc --print-default-data-file reference.docx`) يكتب `reference.docx` بأنماط الكتاب.
3. `python3 tools/word.py raw.docx tools/word/reference.docx [tools/word/toc.json]` ثمّ `python3 tools/word_post.py raw.docx book.docx fonts` (A4، اتّجاه من اليمين، رقم الصفحة، تضمين الخطّ).
4. `python3 tools/word/toc_pages.py book.docx > tools/word/toc.json` يحسب أرقام صفحات المحتويات في LibreOffice؛ ثمّ يُعاد الخطوة 3 بالملف، ويُتأكّد أنّ الأرقام ثابتة.
5. `python3 tools/word/check_word.py book.docx` يقابل هوامش الملف بهوامش `text/النص.md` واحدًا واحدًا، ويجب أن تكون الفروق صفرًا.
- امتداد superscript في pandoc كان يحوّل هامشين متجاورين (`^[..]^[..]`) إلى نصّ مرفوع في المتن بلا خطأ، فعُطّل في `word.py`.
- لا تُستعمل محاذاة left/right في الفقرات (Word يعكسهما في الفقرات العربية): المحاذاة الافتراضية من اليمين، والمتن والجداول بلا ضبط.
- ﷺ و۝ والشرطة القصيرة وعلامة الحذف ليست في Somar Sans، فتُبدَّل في `glyphs()`.
