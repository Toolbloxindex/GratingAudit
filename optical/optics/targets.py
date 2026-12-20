"""Read per-file feature targets independently of the placement calculations."""
from pathlib import Path
import math,csv,hashlib,time,json,base64,requests,sys
from datetime import datetime,timezone
BASE=Path('runs/Optics')
LEDGER=BASE/'O3e_sources.jsonl'
def digest(b):return hashlib.sha256(b).hexdigest()
def fetch():
    with (BASE/'Public-artifacts.csv').open() as f:rows=list(csv.DictReader(f))
    prior=[json.loads(line) for line in LEDGER.read_text().splitlines()] if LEDGER.exists() else []
    fetched={q['idx'] for q in prior};cost=sum(q['bytes'] for q in prior)
    for rec in rows:
        i=int(rec['index']);n=int(rec['source_bytes'])
        if i in fetched:continue
        if n>500_000 or cost+n+1>13_000_000:raise ValueError('payload cap')
        url=rec['source']
        assert url.startswith('https://raw.githubusercontent.com/invrs-io/leaderboard/ed27c5c872940658e637ef37b6554e01785bd04c/challenges/meta_atom_library/solutions/')
        time.sleep(.65)
        with requests.get(url,timeout=(12,28),stream=True) as resp:
            resp.raise_for_status()
            b=resp.raw.read(n+1,decode_content=True)
        assert len(b)==n and digest(b)==rec['artifact_sha256']
        cost+=len(b)
        d=json.loads(b)['density'][1]
        r=dict(when=datetime.now(timezone.utc).isoformat(),idx=i,bytes=n,source_sha256=digest(b),
            width_px=d.get('minimum_width'),space_px=d.get('minimum_spacing'),periodic=d.get('periodic'),
            lower_bound=d.get('lower_bound'),upper_bound=d.get('upper_bound'),symmetries=d.get('symmetries'),
            shape=d['array'][1]['shape'],fields=sorted(d.keys()))
        for k in ('fixed_solid','fixed_void'):
            v=d.get(k)
            if v is not None:
                obj=v[1] if isinstance(v,list) else v
                r[k]=dict(shape=obj.get('shape'),dtype=obj.get('dtype'))
                if obj.get('dtype')=='bool':
                    arr=base64.b64decode(obj['bytes'],validate=True)
                    r[k].update(count=arr.count(1),hash=digest(arr))
                    if len(arr)==8*80*80:
                        six=bytes(1 if min(x,79-x,y,79-y)<6 else 0 for x in range(80) for y in range(80))*8
                        r[k]['six_pixel_guard']=arr==six
        with LEDGER.open('a') as f:f.write(json.dumps(r)+'\n')
        print(i,r['width_px'],r['space_px'],r['periodic'],cost,flush=True)
if __name__=="__main__":fetch()
