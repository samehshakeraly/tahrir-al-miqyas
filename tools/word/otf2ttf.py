import sys
from fontTools.ttLib import TTFont, newTable
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
def conv(src,dst):
    f=TTFont(src); gs=f.getGlyphSet(); order=f.getGlyphOrder()
    glyf={}
    for n in order:
        p=TTGlyphPen(gs); gs[n].draw(Cu2QuPen(p,1.0,reverse_direction=True)); glyf[n]=p.glyph()
    del f['CFF ']
    if 'VORG' in f: del f['VORG']
    g=newTable('glyf'); g.glyphOrder=order; g.glyphs=glyf; f['glyf']=g
    f['loca']=newTable('loca'); f['maxp'].tableVersion=0x00010000
    for a in ['maxZones','maxTwilightPoints','maxStorage','maxFunctionDefs','maxInstructionDefs','maxStackElements','maxSizeOfInstructions','maxComponentElements']: setattr(f['maxp'],a,0)
    f['maxp'].maxZones=1
    f['head'].indexToLocFormat=0; f['head'].glyphDataFormat=0
    f['post'].formatType=2.0; f['post'].extraNames=[]; f['post'].mapping={}; f['post'].glyphOrder=order
    f.sfntVersion='\x00\x01\x00\x00'
    f.save(dst)
F=sys.argv[1]
for w in ['Regular','Bold']:
    conv(f'{F}/SomarSans-{w}.otf', f'fonts/SomarSans-{w}.ttf')
print('ok')
