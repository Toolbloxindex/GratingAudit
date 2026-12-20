"""Assemble the independent offline integer-geometry calculator."""
from pathlib import Path
import hashlib
def build():
    base=Path('exhibit');folder=Path('demo');folder.mkdir(exist_ok=True)
    doc=(base/'clearance.html').read_text(encoding='utf8')
    for key,file in [('BASE','style.css'),('STYLE','clearance.css'),('ENGINE','clearance-engine.js'),('SCRIPT','clearance-panel.js')]:
        tag='@@'+key+'@@'
        assert doc.count(tag)==1
        src=(base/file).read_text(encoding='utf8')
        assert '</script>' not in src
        doc=doc.replace(tag,src)
    assert '@@' not in doc and 'https://' not in doc
    p=folder/'Clearance.html'
    p.write_text(doc,encoding='utf8',newline='\n')
    print(p,len(p.read_bytes()),hashlib.sha256(p.read_bytes()).hexdigest())
if __name__=="__main__":build()
