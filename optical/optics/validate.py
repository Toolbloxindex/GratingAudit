"""Verify numerical receipts and protocol hashes without downloading data."""
from pathlib import Path
import math,csv,json,hashlib
BASE=Path('runs/Optics')
def load(p):return json.loads((BASE/p).read_text(encoding='utf8'))
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def csv_rows(name):
    with (BASE/name).open(encoding='utf8') as f:return list(csv.DictReader(f))
def close(a,b,tol=1e-9):
    if not math.isclose(a,b,abs_tol=tol,rel_tol=0):raise AssertionError((a,b))
def mean(v):return sum(v)/len(v)
def power(m,n):
    a=m['absolute'];r=m['relative']
    assert len(a)==len(r)==n and all(len(x)==2 for x in a+r)
    assert all(0<=z<=1 for row in a+r for z in row)
    close(min(min(x) for x in r),m['min_rel'])
    close(mean([mean(x) for x in a]),m['mean_abs'])
    close(mean([mean(x) for x in r]),m['mean_rel'])
    close(min(mean(x) for x in a),m['unpol_min_abs'])
def check():
    if not __debug__:raise RuntimeError('do not use Python -O for receipt checks')
    locked=0
    for name in ['O3_lock.json','O5_lock.json','O6_lock.json','O7_lock.json','O8_split.json','O9_lock.json','O9a_lock.json','O3f_review_lock.json','O10_lock.json','O9b_lock.json','O11_lock.json','D1_lock.json','O12_lock.json','O12b_lock.json']:
        if not (BASE/name).exists():continue
        d=load(name)
        for k in ('plan','assignment'):
            if k in d:d=d[k]
        for path,sha in d['files'].items():
            if path.startswith('cache/') and not Path(path).exists():continue
            assert digest(path)==sha,path
            locked+=1
    assert load('O0_checks.json')['passed']
    o1=load('O1_score.json');pairs=[o1['pairs'][i] for i in [0,3,4]]
    for i,(u,v) in enumerate(pairs):
        for row in (u,v):power(row,3)
        assert not u['all90'] and v['all90']
        close(o1['summary']['red_gain'][i],mean(v['absolute'][-1])-mean(u['absolute'][-1]))
        close(o1['summary']['relative_gain'][i],v['min_rel']-u['min_rel'])
    assert o1['summary']['passed'] and pairs[-1][0]['terms']==1207
    f=load('O4b_score.json')
    assert f['passed'] and f['max_error']<=.001 and f['rotation_error']<=.0001
    local=[load(f'O4b_24_{q}.json') for q in (0,1)]
    for q,r in enumerate(local):
        power(r,11)
        assert r['mask']==0 and r['layout']==pairs[-1][q]['layout_sha256']
        assert r['max_error']<.001
    g=load('O3_score.json');rows=csv_rows('O3_rows.csv');all_rows=csv_rows('O3c_rows.csv')
    hi=[r for r in rows if float(r['nominal'])>=70]
    assert len(rows)==len({r['sha256'] for r in rows})==33 and len(hi)==14 and len(g['missing'])==6
    assert sum(float(r['deficit'])>=10 for r in hi)==12 and sum(float(r['global_deficit'])>=10 for r in hi)==11
    assert all(float(r['stored_gap'])>=60 for r in rows)
    b=[r for r in all_rows if r['development']=='False' and float(r['minimum'])>=70]
    assert len(b)==14
    assert sum(float(r['minimum'])-float(r['upper'])>=10 for r in b)==8
    assert sum(float(r['minimum'])-float(r['unrestricted'])>=10 for r in b)==9
    for r in all_rows:
        i=r['idx'];d=load(f'O3c/{i}.json')
        for q in [*d['per_turn'],d['unrestricted']]:
            assert q['score']<=q['cap']
            close(q['exact_nm'],5*math.sqrt(q['score']))
            close(q['witness']['gap_nm'],q['exact_nm'])
            dx,dy=(a-b for a,b in zip(q['witness']['corner_a'],q['witness']['corner_b']))
            assert dx*dx+dy*dy==q['score']
        close(float(r['certificate']),max(x['exact_nm'] for x in d['per_turn']))
        close(float(r['unrestricted']),d['unrestricted']['exact_nm'])
    reports=['O1','O3','O3b','O3c','O4b']
    if (BASE/'O3e_score.json').exists():
        reports.append('O3e')
        target=csv_rows('O3e_rows.csv')
        files=csv_rows('Public-artifacts.csv')
        metadata=[json.loads(line) for line in (BASE/'O3e_sources.jsonl').read_text().splitlines()]
        expected=hashlib.sha256(bytes(1 if min(x,79-x,y,79-y)<6 else 0 for x in range(80) for y in range(80))).hexdigest()
        assert len(target)==len(files)==len(metadata)==42
        by_idx={v['idx']:v for v in all_rows}
        for i,(r,f,m) in enumerate(zip(target,files,metadata)):
            assert i==int(r['idx'])==int(f['index'])==m['idx']
            assert m['fixed_void']['hash']==expected and m['periodic']==[False,False]
            assert m['source_sha256']==f['artifact_sha256'] and m['bytes']==int(f['source_bytes'])
            tw,ts=(int(r[k+'_target_nm']) for k in ('width','space'))
            assert tw==5*m['width_px'] and ts==5*m['space_px']
            assert (float(r['local_width_nm'])>=tw and float(r['local_space_nm'])>=ts)==(r['local_met']=='True')
            if r['binary']=='True':
                assert r['local_met']=='True'
                o=by_idx[r['idx']]
                for k,v in [('stored','stored'),('tied','certificate'),('free','unrestricted')]:
                    close(float(r['direct_'+k+'_nm']),float(o[v]))
                    assert (float(o[v])>=ts)==(r[k+'_met']=='True')
                assert (float(r['stored_width_nm'])>=tw and float(r['stored_space_nm'])>=ts)==(r['periodic_met']=='True')
        above=[r for r in target if r['binary']=='True' and r['development']=='False' and int(r['space_target_nm'])>60]
        assert len(above)==13
        results=load('O3e_score.json')['summary']['held_above_guard']
        for k,w in dict(local=13,stored=1,either=1,simple=1,previous=4,tied=4,free=4,periodic=1,periodic_either=3).items():
            assert sum(r[k+'_met']=='True' for r in above)==results[k+'_met']==w
        assert sum(r['impossible_self']=='True' for r in above)==8
        assert sum(r['local_met']=='True' for r in target)==36
    if (BASE/'O2b_score.json').exists():
        yd=load('O2b_score.json');reports.append('O2b')
        for row in yd['data']:
            p=[load(f"O2b_{row['mesh']}_{a}_{q}.json") for q in (0,1) for a in (0,1)]
            for r in p:
                assert r['energy_error']<=.015 and r['drift']<=.005 and r['unexpected']<=.001
                assert r['mask']==pairs[-1][r['turn']]['layout_sha256']
            close(row['effect'],mean([y['target'] for y in p[2:]])-mean([y['target'] for y in p[:2]]))
        close(yd['reference'],o1['summary']['red_gain'][-1])
    if (BASE/'O5_score.json').exists():
        full=load('O5_score.json');reports.append('O5')
        for i,pair in enumerate(full['pairs']['nominal']):
            for q,row in enumerate(pair):
                power(row,11)
                assert [row['absolute'][k] for k in (0,5,10)]==pairs[i][q]['absolute']
                assert row['layout_sha256']==pairs[i][q]['layout_sha256']
    if (BASE/'O3d_score.json').exists():
        v=load('O3d_score.json')['summary']
        assert v['n']==v['global_certified']==v['all_rotations_certified']==33
        reports.append('O3d')
    if (BASE/'O3_counterexample.json').exists():
        u,v=load('O3_counterexample.json')['rows']
        close(u['direct']['gap_nm'],v['direct']['gap_nm'])
        assert u['periodic_nm']==[85,80] and v['periodic_nm']==[85,75]
    if (BASE/'O3f_score.json').exists():
        bank=load('O3f_score.json')['rows']
        assert len(bank)==13 and sum(d['proof']=='O3c upper bound' for d in bank)==9
        for r in bank:
            if r['proof']!='128 classes':continue
            entries=load(f"O3f/{r['idx']}.json")
            assert entries['protocol']=='O3f_review'
            assert r['counts']['representative']==(128 if r['idx']==21 else 0)
            assert r['counts']['x']==r['counts']['xy']==128
            assert r['counts']['turn_mirror']==(64 if r['idx']==15 else 128)
            for k,values in entries['solutions'].items():
                assert len(values)==r['counts'][k] and all(0<=int(x)<128 for x in values)
                for index,key in values.items():
                    assert entries['witnesses'][key['layout_sha256']]['gap_nm']>=r['space']
                    for j,(q,x,y) in enumerate(key['plan']):
                        assert (q-key['extra']-((int(index)>>j)&1))%2==0
        reports.append('O3f')
    if (BASE/'O3g_score.json').exists():
        score=load('O3g_score.json')
        assert [r['idx'] for r in score['rows']]==[15,31,36]
        assert score['summary']['sealed_index']==21
        for r in score['rows']:
            v=load(f"O3g_local_{r['idx']}.json")
            power(v,11)
            assert v['mask']==r['index']
        reports.append('O3g')
    if (BASE/'O9_score.json').exists():
        r=load('O9_score.json')
        power(load('O9_local_26.json'),11)
        audit=csv_rows('O9_orders.csv')
        assert len(audit)==r['orders']==5040 and r['fft_error']<1e-11
        assert len({q['order_0_based'] for q in audit})==5040
        assert sum(int(x['simple']) for x in audit)==28
        assert sum(int(x['feasible']) for x in audit)==r['count']['feasible']
        for k,w in r['winners'].items():
            if w is None:continue
            if w['feasible']:assert w['chosen']['witness']['gap_nm']>=80
            if k.startswith('alternative'):continue
            row=audit[w['order_idx']]
            assert int(row['rotation'])==w['index']
            close(float(row['minimum']),w['minimum']);close(float(row['mean_rel']),w['average'])
        reports.append('O9')
    if (BASE/'O9_verify.json').exists():
        d=load('O9_verify.json')
        assert d['nonadjacent']==3600 and d['classes']==230400 and d['eligible']==896 and d['max_error']<1e-10
        assert d['geometry']['pair_squared']==[[200,145,145,200]]*2
        for k,(v,i,t) in d['checked_optima'].items():
            w=load('O9_score.json')['winners'][k]
            assert i==w['order_idx'] and t==w['index']
            close(v,w['minimum'])
        reports.append('O9_verify')
    if (BASE/'O9a_score.json').exists():
        r=load('O9a_score.json')
        assert len(r['rows'])==8 and r['max_identity_error']<1.e-10
        assert r['n_pass']==sum(d['passes'] for d in r['rows'])
        for d in r['rows']:
            assert (d['limit_nm']>=80)==d['feasible']
            close(d['mean_converted'],r['rows'][0]['mean_converted'])
        reports.append('O9a')
    if (BASE/'D1_ellipse.json').exists():
        for key in ['fin','ellipse']:
            src=load(f'D0_{key}.json')
            d=load(f'D1_{key}.json')
            assert d['source_sha256']==src['sha256']
            assert d['quick_check'] and d['schedule']==load('D1_fin.json')['schedule']
            for side,n in [('upper',1225),('lower',1176)]:
                limits=d[side]
                for cut,entries in limits['results'].items():
                    init=entries['anchors']
                    assert len(entries)==25 and init['shapes']==n and float(cut)==init['threshold']
                    for m,report in entries.items():
                        assert report['coarse_pass']==init['coarse_pass']
                        assert report['severe']==init['severe']
                        assert report['severe']==report['detected']+report['remaining_severe']
                        assert report['strict_detected']<=report['detected']
                        assert report['remaining_severe']<=report['uncaught']<=report['false_pass']
                        assert report['safe_escalation']==report['early_stop']+(190-report['budget'])*report['remaining_pass']
                        if report['severe']:close(report['recall'],report['detected']/report['severe'])
                        if report['full_retest']:close(report['escalation_savings'],1-report['safe_escalation']/report['full_retest'])
                report=limits['results']['0.8']
                assert report['low_2']['remaining_severe']==0 and report['cutoff_20']['detected']==0
            assert not d['upper']['bar_met']
        reports.append('D1')
    if (BASE/'O5b_geometry.json').exists():
        d=load('O5b_score.json')
        geo=load('O5b_geometry.json')['rows']
        assert len(geo)==8
        robust=True
        for key,series in d['pairs'].items():
            for i,(before,after) in enumerate(series):
                delta=d['effects'][key][i]
                for q,v in enumerate([before,after]):
                    power(v,3)
                    g=next(r for r in geo if r['case']==key and r['turn']==q)
                    assert g['layout_sha256']==v['layout_sha256']
                    close(g['gap_nm'],g['witness']['gap_nm'])
                close(delta['red'],mean(after['absolute'][-1])-mean(before['absolute'][-1]))
                close(delta['relative'],after['min_rel']-before['min_rel'])
                robust=robust and delta['red']<=-.04 and (i==0 or delta['relative']>.02)
        assert robust==d['verdict']['robust']
        reports.append('O5b_geometry')
    if (BASE/'O10_low.json').exists():
        from optics.check_extra import sampling
        assert sampling()>=208
    if (BASE/'O11_zero.json').exists():
        from optics.check_extra import edits
        assert edits()>0
        reports.append('O11')
    if (BASE/'O12_score.json').exists():
        from optics.check_field import repairs
        assert repairs()>0
        reports.append('O12')
    if (BASE/'O12b_score.json').exists():
        from optics.check_field import broadband
        assert broadband()==156
        reports.append('O12b')
    if (BASE/'O9b_score.json').exists():
        from optics.check_field import order
        assert order()>0
        reports.append('O9b')
    for f in ['O10_low.json','O10_high.json','O5b_score.json','O6_score.json','O6_high.json','O7_score.json','O7_high.json']:
        if (BASE/f).exists():load(f);reports.append(Path(f).stem)
    return dict(locked_references=locked,reports=reports,layout_count=len(all_rows),held_count=len(rows),
        red_incident_change=o1['summary']['red_gain'][-1])
if __name__=="__main__":print(json.dumps(check(),indent=2))

