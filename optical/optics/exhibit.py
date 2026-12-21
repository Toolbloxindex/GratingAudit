"""Build the standalone engineering exhibit from measured numerical records."""
from pathlib import Path
import sys,json,hashlib,html,csv
import numpy as np
from optics.data import library,REPORT,sha,SOURCE,orient
if Path('vendor').exists():sys.path.insert(0,str(Path('vendor').resolve()))
import cv2 as cv
cv.setNumThreads(1)
BASE=Path('exhibit');OUT=Path('demo')
OUT.mkdir(exist_ok=True)
def load(name):return json.loads((REPORT/name).read_text(encoding='utf8'))
def contour(cell):
    # Extract the measured top-view boundary on a magnified raster. Simplify
    # within 0.75 original pixel, about 3.75 nm, for compact illustrations.
    # This intentionally describes a diagram, not a reconstruction file.
    raster=np.repeat(np.repeat(cell.T.astype('u1'),6,axis=0),6,axis=1)
    edges,_=cv.findContours(raster,cv.RETR_CCOMP,cv.CHAIN_APPROX_SIMPLE)
    parts=[]
    for edge in edges:
        p=(cv.approxPolyDP(edge,4.5,True)[:,0,:]+.5)/6.
        if len(p)<3:continue
        parts.append('M'+' L'.join(f'{x:.1f} {80-y:.1f}' for x,y in p)+'Z')
    if not parts:raise ValueError('empty contour')
    x,y=np.nonzero(cell)
    return dict(path=' '.join(parts),width=5*int(x.max()-x.min()+1),height=5*int(y.max()-y.min()+1),
                area=int(cell.sum())*25)
def trace():
    lib,source=library(24)
    manifest=load('O1_score.json')
    layouts=load('clearance.json')['cases']['24']
    upper=load('O3b_score.json')
    lower=load('O3_score.json')
    d=next(x for x in upper['results'] if x['row']['idx']==24)
    fields=['terms','relative','absolute','balance','precision','cpu','layout_sha256']
    pairs=[]
    for j in (0,3,4):
        pair=manifest['pairs'][j]
        assert len(pair)==2
        for i,s in enumerate(pair):
            assert s['layout_sha256']==sha(orient(lib,0,i).tobytes())==layouts[i]['sha256']
            a=np.asarray(s['absolute']);r=np.asarray(s['relative'])
            assert a.shape==(3,2) and r.shape==a.shape and np.all(a<=r) and np.all((r>0)&(r<=1))
            assert np.all(a/r<=1.0001)
        pairs.append([{k:s[k] for k in fields} for s in pair])
    diagram=[]
    for q in (0,1):
        m=np.rot90(lib,q,axes=(1,2))
        w=d['witnesses'][q]
        assert abs(min(d['limits'][q])-layouts[q]['intercell_gap_nm'])<1e-8
        diagram.append(dict(cells=[contour(a) for a in m],witness=w,dist=d['limits'][q],
            spacing=layouts[q]['periodic_nm'][1],width=layouts[q]['periodic_nm'][0]))
    local=load('local_24_normal_8.0.json')
    anchor={k:local[k] for k in ('relative','absolute','min_rel','tie_error','term_count')}
    official=None
    if (REPORT/'O4b_score.json').exists() and load('O4b_score.json')['passed']:
        a=load('O4b_24_0.json');b=load('O4b_24_1.json')
        if a['mask']==b['mask']==0:
            official=dict(minimum=[a['min_rel'],b['min_rel']],reference=a['reference'][0],terms=a['terms'],
                delta=load('O4b_score.json')['rotation_error'],mask=a['mask'],waves=a['waves'],
                absolute=[a['absolute'][j] for j in (0,5,10)],relative=[a['relative'][j] for j in (0,5,10)])
    band=None
    if (REPORT/'O5_score.json').exists():
        assert official is not None
        raw=load('O5_score.json')
        series=[]
        names=[key for key in fields if key!='precision']
        for k,r in enumerate(raw['pairs']['nominal']):
            for q,v in enumerate(r):
                base=pairs[k][q]
                assert base['terms']==v['terms'] and base['layout_sha256']==v['layout_sha256']
                assert v['wavelengths']==list(range(450,651,20))
                for attr in ('absolute','relative'):
                    assert [v[attr][j] for j in (0,5,10)]==base[attr]
            series.append([{key:v[key] for key in names} for v in r])
        band=dict(pairs=series,local={key:a[key] for key in ('relative','absolute')},
            waves=raw['pairs']['nominal'][0][0]['wavelengths'],verdict=raw['verdict'])
    with (REPORT/'O3_rows.csv').open() as f:
        values={int(v['idx']):v for v in csv.DictReader(f)}
    with (REPORT/'O3c_rows.csv').open() as f:
        placed={int(v['idx']):v for v in csv.DictReader(f)}
    with (REPORT/'O3e_rows.csv').open() as f:
        targets={int(v['idx']):v for v in csv.DictReader(f)}
    target_rows=[]
    for i,v in targets.items():
        if v['binary']=='True' and v['development']=='False' and int(v['space_target_nm'])>60:
            target_rows.append([i,int(v['space_target_nm']),int(float(v['local_space_nm'])),
                round(float(v['direct_stored_nm']),3),round(float(v['direct_tied_nm']),3),
                round(float(v['direct_free_nm']),3),int(v['impossible_self']=='True')])
    assert len(target_rows)==13 and all(d[2]>=d[1] for d in target_rows)
    assert [sum(d[k]>=d[1] for d in target_rows) for k in (3,4,5)]==[1,4,4]
    assert sum(d[-1] for d in target_rows)==8
    assert int(targets[24]['space_target_nm'])==120
    high=[]
    for p in upper['results']:
        row=p['row'];i=row['idx']
        if i not in values or row['minimum']<70:continue
        v=values[i]
        high.append([i,int(row['minimum']),int(v['stored']),int(v['global_best']),round(row['upper'],3),
                     int(row['shortage']>=10),round(float(placed[i]['certificate']),3),round(float(placed[i]['unrestricted']),3),
                     int(row['minimum']-float(placed[i]['unrestricted'])>=10)])
    assert len(high)==lower['high']['n']==14
    assert sum(d[1]-d[2]>=10 for d in high)==12
    assert sum(d[1]-d[3]>=10 for d in high)==11
    assert sum(d[5] for d in high)==upper['summary']['high']['shortage']==8
    assert sum(d[-1] for d in high)==load('O3c_score.json')['high']['no_rotation_repair']==9
    yee=None
    if (REPORT/'O2b_score.json').exists():yee=load('O2b_score.json')
    extra=None
    if band and (REPORT/'O10_high.json').exists():
        check=load('O10_high.json')
        waves=[600.,522.25522409,639.5,640.5]
        rows=[]
        for j,r in enumerate([5,6,7]):
            prec='f32' if r==7 else 'f64'
            comparison=[]
            for q in (0,1):
                values=[load(f'O10/{r}_{prec}_{w:.8f}_{q}.json') for w in waves]
                assert all(v['layout']==pairs[j][q]['layout_sha256'] for v in values)
                comparison.append({key:[v[key] for v in values] for key in ('absolute','relative')})
            rows.append(comparison)
        stress=load('O5b_score.json')
        cases=[stress['effects'][k][-1] for k in ('short','tall','thin','wide')]
        extra=dict(waves=waves,pairs=rows,miss=check['deficits']['midpoint'],stress=[[d['red'],d['relative']] for d in cases])
    src='https://github.com/invrs-io/leaderboard/blob/'+SOURCE.split('/')[-2]+'/'+source['rec']['path']
    return dict(pair=pairs,band=band,extra=extra,diagram=diagram,anchor=anchor,official=official,yee=yee,high=high,targets=target_rows,
        summary=manifest['summary'],source=src,source_blob=source['sha'],height=1000*source['thickness'])
def build():
    values=trace()
    data=json.dumps(values,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<','\\u003c')
    doc=(BASE/'template.html').read_text(encoding='utf8')
    for tag,payload in [('STYLE',(BASE/'style.css').read_text(encoding='utf8')),
        ('METRICS',data),('SCRIPT',(BASE/'panel.js').read_text(encoding='utf8')),
        ('LICENSE',html.escape((BASE/'INVRS-LICENSE.txt').read_text(encoding='utf8')))]:
        key='@@'+tag+'@@'
        assert doc.count(key)==1
        doc=doc.replace(key,payload)
    assert '@@' not in doc
    file=OUT/'Grating.html'
    file.write_text(doc,encoding='utf8',newline='\n')
    print(file,len(file.read_bytes()),sha(file.read_bytes()))
if __name__=="__main__":build()
