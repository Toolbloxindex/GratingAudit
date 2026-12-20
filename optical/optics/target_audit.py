"""Compare historical and measured local features to the per-file targets.

A direct gap is a Euclidean separation between distinct cells, including
periodic copies. A ruler result is the width or space from an image metric.
Only compare each to a requirement on the corresponding quantity.
"""
from pathlib import Path
from datetime import datetime,timezone
import json,csv,hashlib,collections
P=Path('runs/Optics')
def read(name):return json.loads((P/name).read_text())
def target_rows():
    sources=[json.loads(line) for line in (P/'O3e_sources.jsonl').read_text().splitlines()]
    with (P/'Public-artifacts.csv').open() as f:files={int(r['index']):r for r in csv.DictReader(f)}
    records=[dict(z.split('=',1) for z in line.split(', ')) for line in Path('cache/optics/leaderboard.txt').read_text().splitlines() if line.strip()]
    assert len(records)==len(files)==len(sources)==42 and [r['idx'] for r in sources]==list(range(42))
    frame=bytes(1 if min(x,79-x,y,79-y)<6 else 0 for x in range(80) for y in range(80))
    expected=hashlib.sha256(frame).hexdigest()
    dev=read('O3e_dev.json')['cases']
    by_index={v['row']['idx']:v['row'] for v in read('O3b_score.json')['results']}
    rows=[]
    for src,entry in zip(sources,records):
        i=src['idx'];f=files[i]
        assert src['source_sha256']==f['artifact_sha256'] and f['source'].endswith('/'+entry['path'])
        assert src['fixed_void']['hash']==expected and src['fixed_void']['shape']==[80,80]
        assert src['periodic']==[False,False] and src['shape']==[8,80,80]
        assert src['lower_bound']==0.0 and src['upper_bound']==1.0 and 'fixed_solid' not in src
        tw,ts=(src[k]*5 for k in ('width_px','space_px'))
        w,s=(float(entry[k])*5 for k in ('minimum_width','minimum_spacing'))
        def satisfied(a,b):return a>=tw and b>=ts
        row=dict(idx=i,binary=i in by_index,development=str(i) in dev,
                 width_target_nm=tw,space_target_nm=ts,local_width_nm=w,local_space_nm=s,
                 width_met=w>=tw,space_met=s>=ts,local_met=satisfied(w,s))
        rows.append(row)
        if i not in by_index:
            assert 1<=i<=6
            continue
        if str(i) in dev:
            a,b=dev[str(i)]
            assert a['mask']==b['mask']==0
            local=a['local_min_nm'];A=a['periodic_nm'];B=b['periodic_nm']
            g=a['intercell_gap_nm'];h=b['intercell_gap_nm']
        else:
            raw=read(f'O3/{i}.json');local=raw['local']
            a,b=(raw['variants'][k] for k in ('stored0','stored1'))
            A=[a['solid'],a['void']];B=[b['solid'],b['void']]
            g=a['witness']['gap_nm'];h=b['witness']['gap_nm']
        assert [w,s]==local
        v=by_index[i];opt=read(f'O3c/{i}.json')
        t=opt['summary']
        assert abs(g-t['stored'])<1e-8 and abs(max(g,h)-v['best_switch'])<1e-8
        selected=max(opt['per_turn'],key=lambda x:x['score'])
        C=selected['feature_nm']
        assert abs(selected['exact_nm']-t['certificate'])<1e-8
        row.update(stored_width_nm=A[0],stored_space_nm=A[1],turned_width_nm=B[0],turned_space_nm=B[1],
              tied_witness_width_nm=C[0],tied_witness_space_nm=C[1],
              periodic_width_met=A[0]>=tw,periodic_space_met=A[1]>=ts,
              periodic_met=satisfied(*A),periodic_either_met=satisfied(*A) or satisfied(*B),
              tied_witness_met=satisfied(*C),direct_stored_nm=g,direct_turned_nm=h,
              direct_simple_nm=t['simple'],direct_previous_nm=t['old'],
              direct_tied_nm=t['certificate'],direct_free_nm=t['unrestricted'],
              stored_met=g>=ts,either_met=max(g,h)>=ts,simple_met=t['simple']>=ts,previous_met=t['old']>=ts,
              tied_met=t['certificate']>=ts,free_met=t['unrestricted']>=ts,
              impossible_self=v['optimistic']<ts,free_deficit_nm=ts-t['unrestricted'])
    return rows
def stats(rows):
    counts={k:sum(r[k] for r in rows) for k in rows[0] if k.endswith('_met') or k=='impossible_self'}
    return dict(n=len(rows),**counts)
def run():
    rows=target_rows()
    binary=[r for r in rows if r['binary']]
    held=[r for r in binary if not r['development']]
    groups=dict(binary=binary,held=held,original_high=[r for r in held if min(r['local_width_nm'],r['local_space_nm'])>=70],
        held_at_least_60=[r for r in held if r['space_target_nm']>=60],
        held_above_guard=[r for r in held if r['space_target_nm']>60],
        all_above_guard=[r for r in binary if r['space_target_nm']>60],
        held_local_met=[r for r in held if r['local_met']])
    summary=dict(all_local=stats([{k:r[k] for k in ('width_met','space_met','local_met')} for r in rows]),
                 target_counts=dict(collections.Counter(r['space_target_nm'] for r in rows)),
                 **{k:stats(rs) for k,rs in groups.items()})
    with (P/'O3e_rows.csv').open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=binary[0]);out.writeheader();out.writerows(rows)
    (P/'O3e_score.json').write_text(json.dumps(dict(when=datetime.now(timezone.utc).isoformat(),summary=summary),indent=2))
    print(summary['all_local'],summary['target_counts'])
    for k in ('binary','held','held_above_guard'):print(k,summary[k])
    for r in rows:
        if not r['local_met'] or r['space_target_nm']>60:
            print(*[round(float(r[k]),1) if k in r else '-' for k in ('idx','space_target_nm','local_width_nm','local_space_nm','stored_width_nm','stored_space_nm','direct_stored_nm','direct_turned_nm','direct_simple_nm','direct_previous_nm','direct_tied_nm','direct_free_nm')])
if __name__=='__main__':run()
