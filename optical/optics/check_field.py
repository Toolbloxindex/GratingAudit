"""Independent, standard-library checks of selected coupled-field receipts."""
import math
from optics.validate import load,power,close,mean,digest

def verify_effect(reference,observed,row):
    absolute=[[y-x for x,y in zip(a,b)] for a,b in zip(reference['absolute'],observed['absolute'])]
    relative=[y-x for a,b in zip(reference['relative'],observed['relative']) for x,y in zip(a,b)]
    a=sum(absolute,[])
    close(row['rmse'],math.sqrt(mean([v*v for v in a])))
    close(row['max_absolute'],max(map(abs,a)))
    close(row['max_relative'],max(map(abs,relative)))
    assert len(absolute)==len(row['by_color_unpol'])
    for z,b in zip(absolute,row['by_color_unpol']):close(mean(z),b)
    for k,v in row['delta'].items():close(v,observed[k]-reference[k])

def repairs():
    v=load('O12_score.json')
    k=load('O12_lock.json')
    assert v['cases']==k['cases'] and v['waves']==k['waves']==[450,550,630,650]
    assert [g['idx'] for g in v['cases']]==[15,31,36]
    records={}
    for candidate,g in zip(load('O3g_score.json')['rows'],v['cases']):
        i=str(g['idx'])
        assert g['idx']==candidate['idx']
        assert g['eligible']==(not candidate['ambiguous'])
        assert g['selector']==(candidate['index'] if g['eligible'] else 0)
        ref='selected' if g['selector'] else 'zero'
        planned=next(r for r in load(f'O11_{ref}.json')['rows'] if r['idx']==g['idx'])
        assert planned['index']==g['selector']
        q=g['geometry']
        assert set(q)=={'base','turned','x_area','x_cheap','xy_area','xy_cheap'}
        deltas={'x':[],'xy':[]}
        for rad,terms in [('4',385),('5',615)]:
            study=v['results'][i][rad]
            z=study['measurements']
            assert set(q)==set(z)
            for tag,b in z.items():
                power(b,len(v['waves']))
                assert b['terms']==terms and b['balance']<=.001
                item=q[tag]
                r=item['turn']
                if tag in ('base','turned'):
                    assert r==int(tag=='turned') and item['plan']==[[r,0,0]]*8
                    expected=planned['baselines'][r]
                else:
                    expected=planned['tests']['adjusted'][tag]
                    assert item['plan']==expected['plan'] and item['gap_nm']>=80
                d=item['layout_sha256']
                assert item['gap_nm']==expected['witness']['gap_nm']>=60
                assert d==expected['layout_sha256'] and item['periodic_nm']==expected['periodic_nm']
                verify_effect(z['turned' if r else 'base'],b,b['same_template'])
                verify_effect(z['base'],b,b['initial'])
                for j,nm in enumerate(v['waves']):
                    name=f'O12/{i}_{d[:20]}_{rad}_{nm}.json'
                    p=load(name)
                    records[name]=p
                    assert p['terms']==terms and p['balance']<=b['balance']
                    for field in ('absolute','relative'):assert p[field]==b[field][j]
                    a=p['settings']
                    assert a['layout_sha256']==d and a['thickness']==g['thickness'] and a['wavelength_nm']==nm
                    assert a['radius']==int(rad) and a['precision']=='f32' and a['subdivision']==1 and a['method']=='normal'
            for axis in ['x','xy']:
                a=axis+'_area'
                c=axis+'_cheap'
                record=study['differences'][axis]
                delta=z[c]['same_template']['rmse']-z[a]['same_template']['rmse']
                deltas[axis].append(delta)
                close(record['cheap_minus_area'],delta)
                assert record['same_turn']==(q[c]['turn']==q[a]['turn'])
                assert record['identical']==(q[c]['layout_sha256']==q[a]['layout_sha256'])
        for axis,d in deltas.items():
            f=v['follow_up'][i][axis]
            for x,y in zip(d,f['cheap_minus_area']):close(x,y)
            a,c=q[axis+'_area'],q[axis+'_cheap']
            decision=g['eligible'] and a['turn']==c['turn'] and a['layout_sha256']!=c['layout_sha256']
            assert f['comparable']==decision
            assert f['promote']==(decision and (min(d)>=.005 or max(d)<=-.005))
    assert len(records)==v['solves']
    assert v['peak']==max(y['peak'] for y in records.values())<=1_900_000_000
    assert max(v['cpu'],v['final_call_cpu'])<=3600
    close(v['cpu'],sum(y['cpu'] for y in records.values()))
    close(v['wall'],sum(y['wall'] for y in records.values()))
    return len(records)

def order():
    v=load('O9b_score.json')
    k=load('O9b_lock.json')
    assert v['geometry']==k['geometry']
    assert v['waves']==k['waves']==list(range(450,651,20))
    assert k['source_report_sha256']==digest('runs/Optics/O9_score.json')
    assert v['controls']==load('O9b_controls.json') and v['controls']['passed']
    assert max(v['controls']['precision'])<=.001 and max(v['controls']['quadrature'])<=.01
    controls=[]
    for rad,terms in [('4',385),('5',615),('6',885),('7',1207)]:
        for q,pair in enumerate(v['series'][rad]):
            for tag,r in zip(('original','feasible'),pair):
                power(r,11)
                geom=next(h for h in k['geometry'] if h['label']==tag and h['q']==q)
                assert r['layout_sha256']==geom['mask'] and r['terms']==terms
                for j,nm in enumerate(v['waves']):
                    p=load(f'O9b/{tag}_{q}_{rad}_{nm}_f32_1.json')
                    assert p['layout_sha256']==geom['mask'] and p['balance']<=r['balance']<=.001
                    assert p['height']==geom['height'] and p['terms']==terms and p['wavelength_nm']==nm
                    for field in ('absolute','relative'):assert p[field]==r[field][j]
                assert (geom['gap']['gap_nm']>=80)==(tag=='feasible' and q==0)
            a,b=pair
            delta=v['ineligible_turned_control' if q else 'change'][rad]
            for field in ('min_rel','unpol_min_abs','mean_abs','mean_rel'):close(delta[field],b[field]-a[field])
            for j,value in enumerate(delta['per_color_abs']):close(value,mean(b['absolute'][j])-mean(a['absolute'][j]))
            if not q and int(rad)>=5:controls.append(delta['min_rel'])
    assert v['substantial_loss']==(max(controls)<=-.05 and abs(controls[-2]-controls[-1])<=.015)
    assert v['cpu']<=3500 and v['peak']<=1_900_000_000
    return v['solves']


def broadband():
    """Recompute O12b contrasts and pass rules directly from single-field records."""
    v=load('O12b_score.json')
    k=load('O12b_lock.json')
    early=load('O12_score.json')
    assert v['cases']==k['cases'] and v['controls']==load('O12b_controls.json')
    assert k['waves']==list(range(450,651,20)) and early['waves']==k['repeated']
    assert k['fresh']==[n for n in k['waves'] if n not in k['repeated']]
    assert [g['idx'] for g in k['cases']]==[15,31]
    records={}
    labels=['template','x_area','x_cheap']
    def fetch(i,h,j,tag,rad,nm,prec='f32',sub=1):
        p=f'O12b/{i}_{tag}_{rad}_{nm}_{prec}_{sub}.json'
        row=load(p)
        records[p]=row
        a=row['settings']
        assert a==dict(idx=i,label=tag,layout_sha256=h,height=j,radius=rad,wavelength_nm=nm,
                       precision=prec,subdivision=sub,method='normal')
        assert row['terms']=={5:615,6:885,7:1207}[rad]
        assert row['balance']<=(.000001 if prec=='f64' else .001)
        return row
    flags=[]
    for q in k['cases']:
        i=q['idx']
        m=q['masks']
        j=q['height']
        init=next(x for x in early['cases'] if x['idx']==i)
        zero=next(x for x in load('O11_zero.json')['rows'] if x['idx']==i)
        assert j==init['thickness'] and init['eligible']
        assert q['local']['space_target_nm']==80
        for tag in labels:
            b=m[tag]
            prior=init['geometry'][q['starting_template'] if tag=='template' else tag]
            assert all(b[h]==val for h,val in prior.items())
            assert b['turn']==m['template']['turn'] and b['gap_nm']>=60
            if tag=='template':assert b['changed_template']==0
            else:
                result=zero['tests']['adjusted'][tag]
                assert b['gap_nm']>=80 and b['changed_template']==result['after_switch']['h']
                assert b['changed_supplied']==result['as_supplied']['h']
        for nm in [450,650]:
            test=next(x for x in v['controls'] if x['idx']==i and x['nm']==nm)
            prec=[]
            pixel=[]
            for tag in labels:
                h=m[tag]['layout_sha256']
                before=load(f'O12/{i}_{h[:20]}_5_{nm}.json')
                after=fetch(i,h,j,tag,5,nm,'f64')
                finer=fetch(i,h,j,tag,5,nm,'f32',2)
                def delta(r):return [y-x for field in ('absolute','relative') for x,y in zip(before[field],r[field])]
                prec.append(delta(after))
                pixel.append(delta(finer))
            sub=[[b-a for a,b in zip(pixel[0],x)] for x in pixel[1:]]
            assert prec==test['precision'] and sub==test['subdivision']
            close(test['precision_max'],max(map(abs,sum(prec,[]))))
            close(test['subdivision_max'],max(map(abs,sum(sub,[]))))
            assert test['passed'] and test['precision_max']<=.001 and test['subdivision_max']<=.010
        out=v['decision'][str(i)]
        for t,rad in enumerate([6,7]):
            tables=v['results'][str(i)][str(rad)]
            for label,series in tables.items():
                wavelengths=k[{'all':'waves','new':'fresh','repeated':'repeated'}[label]]
                assert wavelengths==series['colors']
                data=series['measurements']
                for tag,item in data.items():
                    power(item,len(wavelengths))
                    for f,nm in enumerate(wavelengths):
                        r=fetch(i,m[tag]['layout_sha256'],j,tag,rad,nm)
                        assert r['balance']<=item['balance']
                        for key in ['absolute','relative']:assert r[key]==item[key][f]
                    verify_effect(data['template'],item,item['damage'])
                effect=data['x_cheap']['damage']['rmse']-data['x_area']['damage']['rmse']
                close(effect,series['cheap_minus_area'])
                close(effect,out[label][t])
        f=early['follow_up'][str(i)]['x']
        assert f['promote'] and q['direction'] in (-1,1)
        assert min(q['direction']*x for x in f['cheap_minus_area'])>=.005
        close(out['drift'],abs(out['all'][0]-out['all'][1]))
        decision=out['drift']<=.005 and all(q['direction']*x>=.005 for x in out['all']) and all(q['direction']*x>0 for x in out['new'])
        assert decision==out['passes']
        flags.append(decision)
    assert all(flags)==v['complete_success']
    assert len(records)==v['cost']['n']==156
    assert max(r['peak'] for r in records.values())==v['cost']['peak']<=1_900_000_000
    for key in ['cpu','wall']:close(sum(r[key] for r in records.values()),v['cost'][key],1.e-7)
    assert v['cost']['cpu']<=7200
    return len(records)

