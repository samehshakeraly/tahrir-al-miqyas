# Open a docx in headless LibreOffice, update its table of contents, print the entries as JSON.
import sys, json, time, subprocess, uno, os
from com.sun.star.beans import PropertyValue
path = os.path.abspath(sys.argv[1])
p = subprocess.Popen(['soffice', '--headless', '--invisible', '--norestore', '--accept=socket,host=localhost,port=2002;urp;'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
ctx = None
for _ in range(60):
    try:
        local = uno.getComponentContext()
        res = local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver', local)
        ctx = res.resolve('uno:socket,host=localhost,port=2002;urp;StarOffice.ComponentContext'); break
    except Exception: time.sleep(1)
smgr = ctx.ServiceManager
desk = smgr.createInstanceWithContext('com.sun.star.frame.Desktop', ctx)
pv = PropertyValue(); pv.Name = 'Hidden'; pv.Value = True
doc = desk.loadComponentFromURL('file://' + path, '_blank', 0, (pv,))
idx = doc.getDocumentIndexes()
out = []
if idx.getCount():
    ix = idx.getByIndex(0); ix.update()
    for line in ix.getAnchor().getString().split('\n'):
        if '\t' in line:
            t, pg = line.rsplit('\t', 1); out.append([t.strip(), pg.strip()])
print(json.dumps({'indexes': idx.getCount(), 'entries': out, 'pages': doc.getCurrentController().getPropertyValue('PageCount') if False else None}, ensure_ascii=False))
doc.close(True); p.terminate()
