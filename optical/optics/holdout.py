"""Assign an optical holdout from public geometry metadata only."""
from pathlib import Path
import csv,json,hashlib
from datetime import datetime,timezone
BASE=Path('runs/Optics')
def read(name):
    with (BASE/name).open() as f:return list(csv.DictReader(f))
def plan():
    rows={int(r['idx']):r for r in read('O3_rows.csv')}
    geometry={int(r['idx']):r for r in read('O3c_rows.csv') if r['development']=='False'}
    assert set(rows)==set(geometry) and len(rows)==33 and not set(rows)&{0,24,27}
    buckets={k:[] for k in 'ABCD'}
    for idx,row in rows.items():
        minimum=float(row['nominal'])
        if minimum>=70:key='A' if minimum-float(geometry[idx]['unrestricted'])>=10 else 'B'
        else:key='C' if minimum==60 else 'D'
        assert minimum>=70 or minimum<=60
        buckets[key].append(idx)
    for indices in buckets.values():
        indices.sort(key=lambda i:(i!=7,rows[i]['sha256']))
        assert len(indices)>=2
    assert 7==buckets['D'][0]
    pilot=[buckets[k][0] for k in 'AD']
    test=[i for v in buckets.values() for i in v[:2] if i not in pilot]
    extra=[i for v in buckets.values() for i in v[2:]]
    paths=[Path('optics/holdout.py'),BASE/'O8_split.md',BASE/'O3_rows.csv',BASE/'O3c_rows.csv']
    return dict(pilot=pilot,test=test,extra=extra,groups=buckets,files={p.as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
def main():
    result=plan()
    p=BASE/'O8_split.json'
    if p.exists():assert json.loads(p.read_text())['assignment']==result
    else:p.write_text(json.dumps(dict(when=datetime.now(timezone.utc).isoformat(),assignment=result),indent=2))
    print(result['pilot'],result['test'],len(result['extra']))
if __name__=="__main__":main()
