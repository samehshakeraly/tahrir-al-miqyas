"""Build the Colab notebook that reads a book aloud with Fasih-TTS-V1."""
import json
from pathlib import Path

HERE = Path(__file__).parent
ENGINE = (HERE / "fasih_book.py").read_text(encoding="utf-8")
PARAS_TEXT = (HERE / "paras.json").read_text(encoding="utf-8")


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip("\n")}


def code(text, form=False):
    meta = {"cellView": "form"} if form else {}
    return {"cell_type": "code", "metadata": meta, "execution_count": None,
            "outputs": [], "source": text.strip("\n")}


RTL = '<div dir="rtl" align="right">\n\n{}\n\n</div>'

cells = [
    md(RTL.format("""
# قراءة الكتاب المحقق بصوت «فصيح»

يصنع هذا الدفتر ملف صوت لكل فقرة من نص الكتاب، بنموذج **Fasih-TTS-V1**، ويحفظها في Google Drive.

**قبل التشغيل:** من القائمة اختر **Runtime ← Change runtime type ← T4 GPU**، ثم احفظ.

**التشغيل:** اضغط **Runtime ← Run all**. سيطلب منك الإذن بالوصول إلى Google Drive فوافق. والنص (`paras.json`) مضمَّن في الدفتر.

**إن انقطع:** شغّل **Run all** مرة أخرى؛ يكمل من حيث توقّف ولا يعيد ما صُنع.

> الصوت من نموذج Fasih-TTS-V1 (NightPrince)، برخصة Coqui Public Model License للاستعمال غير التجاري.
""")),
    code('''
#@title ١ · الإعدادات
BOOK = "tahrir-al-miqyas"   #@param {type:"string"}
#@markdown معرّفات بعينها مفصولة بفواصل (مثل `p_1,s1`)، أو اتركه فارغًا لقراءة الكتاب كله.
ONLY = ""   #@param {type:"string"}
#@markdown يتوقف بعد هذه الدقائق لتبقى الجلسة المجانية سليمة (0 = بلا حد).
STOP_AFTER_MIN = 0      #@param {type:"number"}
KBPS = 32               #@param [24, 32, 48] {type:"raw"}
''', form=True),
    md(RTL.format("الخلية التالية تكتب نص الكتاب (paras.json) في ملف؛ لا حاجة إلى قراءتها.")),
    code("%%writefile /content/paras.json\n" + PARAS_TEXT),
    code('''
#@title ٢ · التحقق من كرت الشاشة وربط Google Drive
import torch, os
if not torch.cuda.is_available():
    raise SystemExit("لا يوجد كرت شاشة. اختر Runtime ← Change runtime type ← T4 GPU ثم شغّل من جديد.")
print("كرت الشاشة:", torch.cuda.get_device_name(0))
from google.colab import drive
drive.mount("/content/drive")
OUT = f"/content/drive/MyDrive/fasih-audio/{BOOK}"
os.makedirs(OUT, exist_ok=True)
PARAS = f"{OUT}/paras.json"
open(PARAS, "w", encoding="utf-8").write(open("/content/paras.json", encoding="utf-8").read())
print("النص:", PARAS)
''', form=True),
    code('''
#@title ٣ · تثبيت النموذج (أول مرة نحو 5 دقائق)
import subprocess, sys
def sh(c):
    r = subprocess.run(c, shell=True, capture_output=True, text=True)
    if r.returncode: print(r.stdout[-2000:], r.stderr[-3000:]); raise SystemExit("فشل: " + c)
sh('pip install -q "coqui-tts==0.27.5" "transformers>=4.57,<5.0" pytorch-lightning kaldialign pyarabic num2words pyyaml')
if not os.path.exists("/content/fasih"):
    sh("git clone -q --depth 1 https://github.com/NightPrinceY/Fasih-TTS-V1.git /content/fasih")
os.makedirs("/content/catt", exist_ok=True)
CATT = "/content/catt/best_ed_mlm_ns_epoch_178.pt"
if not os.path.exists(CATT):
    sh(f"wget -q -O {CATT} https://github.com/abjadai/catt/releases/download/v2/best_ed_mlm_ns_epoch_178.pt")
from huggingface_hub import snapshot_download
MODEL = snapshot_download("NightPrince/Fasih-TTS-V1", local_dir="/content/fasih-model",
                          allow_patterns=["model.pth", "config.json", "vocab.json", "speaker_latents.pt"])
print("جاهز.")
''', form=True),
    md(RTL.format("الخلية التالية تكتب محرّك القراءة في ملف؛ لا حاجة إلى قراءتها.")),
    code("%%writefile /content/fasih_book.py\n" + ENGINE),
    code('''
#@title ٥ · القراءة
import importlib, sys
sys.path.insert(0, "/content")
import fasih_book; importlib.reload(fasih_book)
def parse(s):
    s = s.replace(" ", "").strip(",")
    return s.split(",") if s else None
reader = fasih_book.Reader("/content/fasih", MODEL, CATT)
fasih_book.run(reader, PARAS, OUT, only=parse(ONLY), kbps=KBPS,
               stop_after_minutes=STOP_AFTER_MIN or None)
''', form=True),
    code('''
#@title ٦ · ضغط الملفات لإرسالها إلى Claude
import shutil, glob
n = len(glob.glob(f"{OUT}/p*.mp3"))
zip_path = shutil.make_archive(f"/content/drive/MyDrive/fasih-audio/{BOOK}-audio", "zip", OUT)
print(f"{n} ملف صوت مضغوطة في:", zip_path)
print("حمّله من Google Drive وأرسله في المحادثة.")
''', form=True),
]

nb = {"nbformat": 4, "nbformat_minor": 0,
      "metadata": {"colab": {"provenance": [], "gpuType": "T4"},
                   "kernelspec": {"name": "python3", "display_name": "Python 3"},
                   "accelerator": "GPU"},
      "cells": cells}
out = HERE / "Fasih-قراءة-الكتاب.ipynb"
out.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
print(out)
