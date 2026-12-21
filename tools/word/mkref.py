import zipfile, shutil
F='Somar Sans'
def rpr(sz=None,b=False,color=None,extra=''):
    s=f'<w:rFonts w:ascii="{F}" w:hAnsi="{F}" w:cs="{F}" w:eastAsia="{F}"/>'
    if b: s+='<w:b/><w:bCs/>'
    if color: s+=f'<w:color w:val="{color}"/>'
    s+=extra
    if sz: s+=f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>'
    return '<w:rPr>'+s+'<w:rtl/></w:rPr>'
def ppr(jc='both',before=0,after=120,line=360,keep=False,tabs='',ind='',lvl=None):
    k='<w:keepNext/><w:keepLines/>' if keep else ''
    o=f'<w:outlineLvl w:val="{lvl}"/>' if lvl is not None else ''
    return f'<w:pPr>{k}{tabs}<w:bidi/><w:spacing w:before="{before}" w:after="{after}" w:line="{line}" w:lineRule="auto"/>{ind}{'' if jc=='right' else f'<w:jc w:val="{jc}"/>'}{o}</w:pPr>'
def pstyle(id,name,based='Normal',p='',r='',nxt=None,default=False,q=True):
    d=' w:default="1"' if default else ''
    nx=f'<w:next w:val="{nxt}"/>' if nxt else ''
    return f'<w:style w:type="paragraph"{d} w:styleId="{id}"><w:name w:val="{name}"/>'+(f'<w:basedOn w:val="{based}"/>' if based else '')+nx+('<w:qFormat/>' if q else '')+p+r+'</w:style>'
def cstyle(id,name,r):
    return f'<w:style w:type="character" w:styleId="{id}"><w:name w:val="{name}"/><w:basedOn w:val="DefaultParagraphFont"/>{r}</w:style>'
BLUE='1F4E9C'
S=[]
S.append(pstyle('Normal','Normal',None,ppr('right'),rpr(26),default=True))
S.append(pstyle('BodyText','Body Text','Normal',ppr('both')))
S.append(pstyle('FirstParagraph','First Paragraph','BodyText'))
S.append(pstyle('Compact','Compact','Normal',ppr('right',after=40,line=300)))
for i,(sz,col,bef,jc) in enumerate([(40,BLUE,360,'center'),(32,BLUE,320,'right'),(28,BLUE,240,'right')],1):
    S.append(pstyle(f'Heading{i}',f'heading {i}','Normal',ppr(jc,bef,160,300,keep=True,lvl=i-1),rpr(sz,True,col),'BodyText'))
S.append(pstyle('FootnoteText','footnote text','Normal',ppr(after=60,line=264),rpr(20)))
S.append(pstyle('Caption','caption','Normal',ppr('center',60,200,264),rpr(20,False,'555555')))
S.append(pstyle('ImageCaption','Image Caption','Caption'))
S.append(pstyle('TableCaption','Table Caption','Caption'))
S.append(pstyle('Figure','Figure','Normal',ppr('center',120,60,240),''))
S.append(pstyle('CaptionedFigure','Captioned Figure','Figure'))
S.append(pstyle('TOCHeading','TOC Heading','Normal',ppr('center',0,240,300),rpr(36,True,BLUE)))
S.append(pstyle('TOC1','toc 1','Normal',ppr('right',120,40,300,tabs='<w:tabs><w:tab w:val="left" w:leader="dot" w:pos="8600"/></w:tabs>'),rpr(26,True)))
S.append(pstyle('TOC2','toc 2','Normal',ppr('right',0,20,280,tabs='<w:tabs><w:tab w:val="left" w:leader="dot" w:pos="8100"/></w:tabs>',ind='<w:ind w:right="440"/>'),rpr(24)))
S.append(pstyle('BlockText','Block Text','Normal'))
# custom paragraph styles
S.append(pstyle('CoverTitle','CoverTitle','Normal',ppr('center',2400,600,300),rpr(56,True,BLUE)))
S.append(pstyle('CoverAuthor','CoverAuthor','Normal',ppr('center',0,200,300),rpr(32,True)))
S.append(pstyle('CoverNote','CoverNote','Normal',ppr('center',0,100,300),rpr(24,False,'333333')))
S.append(pstyle('Waqf','Waqf','Normal',ppr('center',1200,120,300),rpr(30,True,BLUE)))
S.append(pstyle('BookHeading','BookHeading','Normal',ppr('center',240,240,300,keep=True),rpr(34,True,'C00000')))
S.append(pstyle('Basmala','Basmala','Normal',ppr('center',120,240,300),rpr(30,True)))
S.append(pstyle('Verse','Verse','Normal',ppr('center',0,0,300),rpr(26)))
# character styles
S.append('<w:style w:type="character" w:default="1" w:styleId="DefaultParagraphFont"><w:name w:val="Default Paragraph Font"/><w:uiPriority w:val="1"/><w:semiHidden/></w:style>')
S.append(cstyle('BodyTextChar','Body Text Char',''))
S.append(cstyle('FootnoteReference','footnote reference','<w:rPr><w:vertAlign w:val="superscript"/></w:rPr>'))
S.append(cstyle('Hyperlink','Hyperlink',f'<w:rPr><w:color w:val="{BLUE}"/></w:rPr>'))
S.append(cstyle('Red','Red','<w:rPr><w:color w:val="C00000"/></w:rPr>'))
S.append(cstyle('Addition','Addition','<w:rPr><w:shd w:val="clear" w:color="auto" w:fill="D7E3FC"/></w:rPr>'))
S.append(cstyle('Uncertain','Uncertain',f'<w:rPr><w:u w:val="dotted" w:color="{BLUE}"/></w:rPr>'))
S.append(cstyle('PageMark','PageMark','<w:rPr><w:color w:val="7A7A7A"/><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr>'))
S.append(cstyle('Quran','Quran','<w:rPr><w:b/><w:bCs/><w:color w:val="1D6B3A"/></w:rPr>'))
S.append(cstyle('QuranRef','QuranRef','<w:rPr><w:color w:val="7A7A7A"/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr>'))
S.append(cstyle('VerbatimChar','Verbatim Char',''))
S.append(cstyle('SectionNumber','Section Number',''))
# table style without borders except light lines
S.append('<w:style w:type="table" w:default="1" w:styleId="Table"><w:name w:val="Table"/><w:pPr><w:spacing w:after="0" w:line="300" w:lineRule="auto"/></w:pPr><w:rPr><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr><w:tblPr><w:bidiVisual/><w:jc w:val="center"/><w:tblBorders><w:top w:val="single" w:sz="4" w:color="C1D3FE"/><w:bottom w:val="single" w:sz="4" w:color="C1D3FE"/><w:insideH w:val="single" w:sz="4" w:color="E2EAFC"/></w:tblBorders><w:tblCellMar><w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblStylePr w:type="firstRow"><w:rPr><w:b/><w:bCs/></w:rPr><w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="EDF2FB"/></w:tcPr></w:tblStylePr></w:style>')
xml=('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
 f'<w:docDefaults><w:rPrDefault>{rpr(26)}</w:rPrDefault><w:pPrDefault><w:pPr><w:bidi/></w:pPr></w:pPrDefault></w:docDefaults>'+''.join(S)+'</w:styles>')
open('ref/word/styles.xml','w',encoding='utf-8').write(xml)
import os
z=zipfile.ZipFile('reference.docx','w',zipfile.ZIP_DEFLATED)
for root,_,files in os.walk('ref'):
    for f in files:
        p=os.path.join(root,f); z.write(p,os.path.relpath(p,'ref'))
z.close(); print('ref ok')
