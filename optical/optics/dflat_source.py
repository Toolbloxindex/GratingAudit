"""D0. Read only the pinned public D-Flat optical tables. Never execute upstream code."""
from pathlib import Path
import hashlib,json,re,sys,time
from urllib.parse import urlparse
import numpy as np
from optics.data import sha,stamp,REPORT

COMMIT="ea91d4fb45684cd4ea3e5b7652ebe25d39c1e637"
BASE=f"https://raw.githubusercontent.com/DeanHazineh/DFlat/{COMMIT}/dflat/"
LOCAL=Path('cache/dflat')
NAMES={'fin':'Nanofins','ellipse':'Nanoellipse'}
SIZES={'fin':31450849,'ellipse':31560054,'TiO2':23832,'SiO2':23832}
def read(key):return (LOCAL/(key+'.mat')).read_bytes()
def unlock():
    plan=json.loads((REPORT/'D1_lock.json').read_text())
    for name,value in plan['files'].items():
        if sha(Path(name).read_bytes())!=value:raise ValueError(f'changed {name}')
def transfer(key,url):
    import requests
    LOCAL.mkdir(exist_ok=True,parents=True)
    file=LOCAL/('loader.txt' if key=='loader' else key+'.mat')
    if not file.exists():
        limit=SIZES.get(key,100_000)
        log=LOCAL/'requests.jsonl'
        total=512
        if log.exists():total+=sum(json.loads(s)['bytes'] for s in log.read_text().splitlines())
        if total+limit+1>70_000_000:raise ValueError('exceeds D0 transfer budget')
        time.sleep(1)
        try:
            with requests.get(url,timeout=(15,60),stream=True) as response:
                if response.status_code!=200:raise ValueError(f'{key}: HTTP {response.status_code}')
                for part in [*response.history,response]:
                    info=urlparse(part.url)
                    if info.scheme!='https' or not (info.hostname in ('raw.githubusercontent.com','www.dropbox.com') or info.hostname.endswith('.dropboxusercontent.com')):
                        raise ValueError('unexpected host')
                b=response.raw.read(limit+1,decode_content=True)
        except requests.RequestException:
            raise OSError(f'Could not read public {key} table') from None
        with log.open('a') as f:f.write(json.dumps(dict(when=stamp(),key=key,bytes=len(b),sha256=sha(b)))+'\n')
        if len(b)>limit or (key in SIZES and len(b)!=limit):raise ValueError(f'{key} unexpected length {len(b)}')
        if key!='loader' and not b.startswith(b'MATLAB'):raise ValueError(f'{key} unexpected header')
        file.write_bytes(b)
    data=file.read_bytes()
    if key in SIZES and len(data)!=SIZES[key]:raise ValueError(f'{key} length mismatch')
    return data

def fetch(key):
    if key=='ellipse':unlock()
    loader=transfer('loader',BASE+'metasurface/datasets.py').decode()
    for name in ['TiO2','SiO2']:transfer(name,BASE+f'rcwa/material_index/{name}_Index.mat')
    cname=NAMES[key]+'_TiO2_U350nm_H600nm'
    source=loader.split('class '+cname+'(',1)[1].split('class ',1)[0]
    url=re.search(r'online_path = "(https://www\.dropbox\.com/[^"]+)"',source)[1]
    if Path(urlparse(url).path).name!=NAMES[key]+'_TiO2_Unit350nm_Height600nm_FDTD.mat':raise ValueError('unexpected download')
    transfer(key,url)
    print(key,'downloaded and checked',SIZES[key])

def bounds(x):
    return [float(np.nanmin(x)),float(np.nanmax(x))]
def describe(x):
    return dict(shape=list(x.shape),dtype=str(x.dtype),finite=int(np.isfinite(x).sum()),n=x.size,range=bounds(x))

def material(name):
    sys.path.insert(0,str(Path('vendor/dflat').absolute()))
    import h5py
    with h5py.File(LOCAL/f'{name}.mat','r') as f:
        index=np.array(f['index']).squeeze()
        w=np.array(f['w']).squeeze()*1e9
        n=index['real']-1j*index['imag']
    order=np.argsort(w)
    w,n=w[order],n[order]
    assert np.isfinite(w).all() and np.isfinite(n).all() and np.all(np.diff(w)>0)
    assert w[0]<=450 and w[-1]>=650
    return w,n

def dispersion():
    from scipy.optimize import brentq
    out={}
    for name in ('TiO2','SiO2'):
        w,n=material(name)
        band=np.interp(np.arange(450,651),w,n)
        out[name]=dict(bytes=len(read(name)),sha256=sha(read(name)),wavelength_nm=describe(w),
                       real_index=describe(n.real),imag_index=describe(n.imag),
                       band_real=bounds(band.real),band_imag=bounds(band.imag))
    out['cutoff_nm']=float(brentq(lambda x:350*np.interp(x,w,n.real)-x,450,650))
    return out

def load(key):
    from scipy.io import loadmat
    d=loadmat(LOCAL/(key+'.mat'),variable_names=['wavelength_m','phase','transmission','lenx','leny'])
    x,y,w=[d[k].ravel()*1e9 for k in ('lenx','leny','wavelength_m')]
    t=d['transmission']
    p=d['phase']
    if any(not np.isfinite(a).all() for a in [x,y,w,t,p]):raise ValueError('nonfinite table')
    assert x.shape==y.shape==(49,) and np.allclose(x,y,atol=1e-5,rtol=0) and np.all(np.diff(x)>0)
    assert t.shape==p.shape==(2,49,49,441)
    assert w.shape==(441,) and np.allclose(w,np.arange(310,751),atol=1e-5,rtol=0)
    return t[:,:,:,140:341].copy()

def inspect(key):
    from scipy.io import loadmat,whosmat
    if key=='ellipse':unlock()
    file=LOCAL/(key+'.mat')
    d=loadmat(file,variable_names=['wavelength_m','phase','transmission','lenx','leny'])
    w=d['wavelength_m'].ravel()*1e9
    t=d['transmission']
    def anomalies(a):
        return dict(n=a.size,negative=int(np.count_nonzero(a<0)),above_one=int(np.count_nonzero(a>1)),
                    range=bounds(a),finite=int(np.isfinite(a).sum()))
    rot=np.abs(t[0]-t[1].swapaxes(0,1))
    row=dict(utc=stamp(),commit=COMMIT,library=key,bytes=len(read(key)),sha256=sha(read(key)),
             loader_sha256=sha((LOCAL/'loader.txt').read_bytes()),names=whosmat(file),materials=dispersion(),
             arrays={k:describe(v) for k,v in d.items() if not k.startswith('_')},
             wavelength_step_nm=bounds(np.diff(w)),all=anomalies(t),band=anomalies(t[:,:,:,(w>449.999)&(w<650.001)]),
             absolute_rotation_error=dict(max=float(np.max(rot)),median=float(np.median(rot)),q99=float(np.quantile(rot,.99))))
    print(json.dumps({k:v for k,v in row.items() if k not in ('names','utc')}))
    (REPORT/f'D0_{key}.json').write_text(json.dumps(row,indent=2)+'\n')
    load(key)

if __name__=='__main__':
    action,key=sys.argv[1:]
    if key not in NAMES:raise ValueError('unknown library')
    {'fetch':fetch,'inspect':inspect}[action](key)
