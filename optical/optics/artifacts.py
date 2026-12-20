"""Create a public source and digest inventory without copying any geometry."""
from pathlib import Path
import base64,csv,hashlib,json
BASE=Path('runs/Optics');STORE=Path('cache/optics')
PREFIX='https://raw.githubusercontent.com/invrs-io/leaderboard/ed27c5c872940658e637ef37b6554e01785bd04c/'
def main():
    source=(STORE/'leaderboard.txt').read_text().splitlines()
    transfers=[json.loads(line) for line in (BASE/'transfer.jsonl').read_text().splitlines()]
    words={j:bytes((j>>k)&1 for k in range(7,-1,-1)) for j in range(256)}
    rows=[]
    for i,line in enumerate(source):
        r=dict(pair.split('=',1) for pair in line.split(', '));p=STORE/f'{i}.json'
        uri=PREFIX+r['path'];seen=[d for d in transfers if d['url']==uri]
        rec=dict(index=i,role='development' if i in (0,24,27) else 'held',status='binary' if p.exists() else 'excluded',
            source=uri,source_bytes=seen[0]['bytes'] if seen else '',artifact_sha256=seen[0]['sha256'] if seen else '',
            blob_id='',mask_uint8_sha256='',height_um='')
        if p.exists():
            m=json.loads(p.read_text())
            assert m['i']==i and m['rec']['path']==r['path']
            buf=b''.join(words[k] for k in base64.b64decode(m['packed'],validate=True))
            assert len(buf)==8*80*80
            rec.update(blob_id=m['sha'],mask_uint8_sha256=hashlib.sha256(buf).hexdigest(),height_um=m['thickness'])
        rows.append(rec)
    assert len(rows)==42 and sum(q['status']=='binary' for q in rows)==36
    with (BASE/'Public-artifacts.csv').open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0]);out.writeheader();out.writerows(rows)
    print('42 source URLs, 36 binary masks, no input rasters included')
if __name__=="__main__":main()
