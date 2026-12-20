import sys
from PIL import Image
import os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
D=R+'shots/'
import numpy as np, cv2
def uncursor(im,off):
    global NOC
    a=np.array(im); x0=715-off; y0=322
    box=a[y0:y0+34, x0:x0+26]
    if box.size==0 or NOC: return im
    g=box.min(axis=2); mx=box.max(axis=2)
    m=((mx>238)&(g>238))|(mx<45)
    mask=np.zeros(a.shape[:2],np.uint8); mask[y0:y0+34,x0:x0+26]=m.astype(np.uint8)*255
    mask=cv2.dilate(mask,np.ones((3,3),np.uint8))
    return Image.fromarray(cv2.inpaint(a,mask,3,cv2.INPAINT_TELEA))
# ص49 وص52: اللقطة السفلى من y=2100 (تنتهي العليا عندها) لأنّ النصّ ينزل إلى أسفل الصفحة
for n in range(int(sys.argv[1]) if len(sys.argv)>1 else 1, int(sys.argv[2])+1 if len(sys.argv)>2 else 43):
    NOC = n>14
    right = n%2==1
    W = 2450 if right else (2500 if n==14 else 2400)
    sc = min(1400/W, 657/1700); w=round(W*sc); off=(1440-w)//2
    def ld(p):
        im=Image.open(p); oy=(im.height-657)//2; return im.crop((off,oy,off+w,oy+657))
    if n==1: a=ld(D+'p01a_full.jpg')
    else: a=ld(D+f'p{n:02d}a.jpg')
    a=uncursor(a,off); 
    b=uncursor(ld(D+f'p{n:02d}b.jpg'),off)
    ov = 0 if n in (1,49,52) else (round(150*sc) if (n<=14 or n>=29) else round(50*sc))
    b=b.crop((0,ov,w,657))
    im=Image.new('RGB',(w,657+b.height)); im.paste(a,(0,0)); im.paste(b,(0,657))
    im.save(R+f'reader/site/pages/p{n:02d}.jpg',quality=72)
    print(n,im.size)
