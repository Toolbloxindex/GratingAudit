"""Offline consistency checks on least-change and hidden-frequency reports."""
import json,math
from pathlib import Path
ROOT=Path('runs/Optics')
def load(name):return json.loads((ROOT/name).read_text(encoding='utf8'))
def close(a,b):assert math.isclose(a,b,abs_tol=1.e-9,rel_tol=0),(a,b)
def mean(v):return sum(v)/len(v)

def sampling():
    freeze=load('O10_lock.json')
    grids=freeze['grids']
    assert [len(grids[k]) for k in ['threshold','uniform','midpoint']]==[22,22,10]
    anchors=list(range(450,651,20))
    assert len(set(anchors+sum(grids.values(),[])))==63
    low=load('O10_low.json')
    assert low['mode']=='low' and low['cpu']<=900
    checks=0
    for name in ['O10_low.json','O10_high.json']:
        if not (ROOT/name).exists():continue
        d=load(name)
        high=d['mode']=='high'
        assert d['peak']<=1_900_000_000 and d['cpu']<=(2100 if high else 900)
        assert set(d['series'])==({'5','6','7'} if high else {'3','4'})
        for rad,series in d['series'].items():
            points={float(k):row for k,row in series['powers'].items()}
            chosen=set(sum(grids.values(),[])) if not high else {639.5,640.5,*(v['nm'] for v in low['nominated'].values())}
            assert chosen==set(points)
            for nm,pair in points.items():
                assert len(pair)==2
                for turn,q in enumerate(pair):
                    assert q['turn']==turn
                    close(nm,q['nm'])
                    x=series['reference'][turn]
                    assert len(x)==11
                    j=min(9,int((nm-450)//20))
                    close(x[j]+(nm-anchors[j])*(x[j+1]-x[j])/20.,q['linear'])
                    close(q['linear']-q['abs'],q['deficit'])
                    close(q['abs']+q['other']+q['fifth']+q['reflection'],1.)
                    if nm>640:close(q['fifth'],0.)
                    f='f64' if rad in ['5','6'] else 'f32'
                    receipt=ROOT/f'O10/{rad}_{f}_{nm:.8f}_{turn}.json'
                    if (ROOT/'O10_high.json').exists() or receipt.exists():
                        sub=json.loads(receipt.read_text())
                        assert sub['nm']==nm and sub['turn']==turn
                        assert sub['balance']<=(1.e-3 if f=='f32' else 1.e-6)
                        close(q['abs'],mean(sub['absolute']))
                        close(q['minimum_relative'],min(sub['relative']))
                        close(q['fifth'],sum(map(mean,sub['air_minus5_plus5'])))
                    checks+=1
            for key,grid in grids.items():
                if high:
                    picked=low['nominated'][key]
                    assert series['nominated'][key]==points[picked['nm']][picked['turn']]
                else:
                    best=max((q for nm in grid for q in points[nm]),key=lambda row:(row['deficit'],-row['nm'],-row['turn']))
                    assert series['nominated'][key]==best
                    if rad=='4':assert low['nominated'][key]==best
        if high:
            expected={k:[d['series'][r]['nominated'][k]['deficit'] for r in ['5','6','7']] for k in grids}
            assert expected==d['deficits']
            good={k:min(v)>=.05 and abs(v[-1]-v[-2])<=.015 for k,v in expected.items()}
            assert d['substantial']==good
            advantage=good['threshold'] and all(a-b>=.01 for control in ['uniform','midpoint'] for a,b in zip(expected['threshold'],expected[control]))
            assert d['threshold_advantage']==advantage
    return checks

def edits():
    checks=0
    for key in ['zero','selected']:
        file=ROOT/f'O11_{key}.json'
        if not file.exists():continue
        data=json.loads(file.read_text())
        if key=='zero':
            assert [r['idx'] for r in data['rows']]==[15,31,36]
            assert data['controls']['synthetic_masks']>=20 and len(data['controls']['real_pose_checks'])==6
        else:
            assert data['selection']==load('O3g_score.json')['rows']
            assert [(r['idx'],r['index']) for r in data['rows']]==[(r['idx'],r['index']) for r in data['selection'] if not r['ambiguous'] and r['index']!=0]
        for case in data['rows']:
            for tag,a in case['tests'].items():
                free=tag=='adjusted'
                rows=[a[k] for k in a if k.endswith(('_area','_cheap')) and a[k]]
                rows+=[entry['winner'] for entry in a['frontier'][1:]]
                for r in rows:
                    assert r['free']==free
                    assert len(r['plan'])==8
                    half=sum(int(q!=r['common']) for q,x,y in r['plan'])
                    distance=sum(abs(x)+abs(y) for q,x,y in r['plan'])
                    assert half==r['extra_halfturns'] and distance==r['translation_l1_px']
                    assert all(q-r['common'] in [0,2] for q,x,y in r['plan'])
                    if r['motion']=='x':assert all(y==0 for q,x,y in r['plan'])
                    for ref in ['as_supplied','after_switch']:
                        v=r[ref]
                        assert v['h']==sum(v['per_cell_h'])==2*v['moved']
                        close(v['fraction'],v['moved']/case['occupied'])
                        assert v['changed_cells']==sum(x!=0 for x in v['per_cell_h'])
                    v=r['after_switch' if free else 'as_supplied']
                    value=v['h'] if r['rule']=='area' else ((v['changed_cells']*1281+distance)*9+half)
                    assert r['lower_bound']['bound']<=value==r['cost']==min(y['cost'] for y in r['per_common'] if y)
                    x,y=r['witness']['corner_a']
                    u,w=r['witness']['corner_b']
                    assert (x-u)**2+(y-w)**2==r['actual_squared']>=r['target_squared']>=256
                    close(r['witness']['gap_nm'],5*math.sqrt(r['actual_squared']))
                    if r['target_squared']==256:
                        assert r['ruler_pass']==(min(r['periodic_nm'])>=80)
                        assert r['small_change']==(r['ruler_pass'] and r['after_switch']['fraction']<=.05 and r['after_switch']['changed_cells']<=2)
                    checks+=1
                assert a['frontier'][-1]['t']==case['largest_squared']
                costs=[r['cost'] for r in a['frontier']]
                assert sorted(costs)==costs
                assert a['xy_area']['cost']<=a['x_area']['cost']
    return checks
