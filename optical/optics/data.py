"""Read the pinned public invrs-gym meta-atom leaderboard without evaluating its code."""
from pathlib import Path
import base64,hashlib,io,json,re,time
import requests
import numpy as np
from datetime import datetime,timezone

SOURCE='https://raw.githubusercontent.com/invrs-io/leaderboard/ed27c5c872940658e637ef37b6554e01785bd04c/'
TIO2='https://raw.githubusercontent.com/invrs-io/gym/e4f4f9c9ce9de287fbe54618c8e6cce7681bc87e/src/invrs_gym/challenges/library/data/nk_tio2.csv'
STORE=Path('cache/optics');STORE.mkdir(parents=True,exist_ok=True)
REPORT=Path('runs/Optics');REPORT.mkdir(parents=True,exist_ok=True)
DEV=[0,27,24]
WAVES=(.45,.55,.65)
def stamp():return datetime.now(timezone.utc).isoformat()
def sha(b):return hashlib.sha256(b).hexdigest()
def get(url):
    if not (url.startswith(SOURCE) or url==TIO2) or '..' in url:raise ValueError("unexpected URL")
    time.sleep(.5)
    with requests.get(url,timeout=(10,25),stream=True) as r:
        r.raise_for_status()
        b=r.raw.read(1_000_001,decode_content=True)
        if len(b)>1_000_000:raise ValueError('artifact too large')
    with (REPORT/'transfer.jsonl').open('a') as f:f.write(json.dumps(dict(when=stamp(),url=url,bytes=len(b),sha256=sha(b)))+'\n')
    return b
def leaderboard():
    p=STORE/'leaderboard.txt'
    if not p.exists():p.write_bytes(get(SOURCE+'challenges/meta_atom_library/leaderboard.txt'))
    r=[dict(pair.split('=',1) for pair in line.split(', ')) for line in p.read_text().strip().splitlines()]
    if len(r)!=42:raise ValueError("unexpected leaderboard version")
    return r
def unpack(v):
    node=v[1]['array'][1]
    if node['dtype'] not in ('float64','float32'):raise ValueError(node['dtype'])
    return np.frombuffer(base64.b64decode(node['bytes'],validate=True),dtype='<f8' if node['dtype']=='float64' else '<f4').reshape(node['shape'])
def fetch(idx):
    rec=leaderboard()[idx]
    key=rec['path']
    if not re.fullmatch(r'challenges/meta_atom_library/solutions/[\w.]+\.json',key):raise ValueError(key)
    b=get(SOURCE+key)
    payload=json.loads(b)
    arr=unpack(payload['density'])
    if arr.shape!=(8,80,80) or np.any((arr!=0)&(arr!=1)):raise ValueError('not binary')
    packed=base64.b64encode(np.packbits(arr.astype('u1')).tobytes()).decode()
    blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b,usedforsecurity=False).hexdigest()
    d=dict(i=idx,rec=rec,sha=blob,shape=list(arr.shape),symmetries=payload['density'][1]['symmetries'],thickness=float(unpack(payload['thickness'])),packed=packed)
    p=STORE/f'{idx}.json'
    if p.exists():assert d==json.loads(p.read_text())
    else:p.write_text(json.dumps(d))
def library(idx):
    p=STORE/f'{idx}.json'
    if not p.exists():fetch(idx)
    info=json.loads(p.read_text())
    if info['i']!=idx or info['shape']!=[8,80,80] or not .5<=info['thickness']<=.7:raise ValueError("invalid design")
    packed=base64.b64decode(info.pop('packed'),validate=True)
    mask=np.unpackbits(np.frombuffer(packed,dtype='u1')).reshape(8,80,80)
    info['mask_sha256']=sha(mask.tobytes())
    return mask,info
def substrate(wl):
    # Fused silica from Malitson 1965. Wavelength in micrometers.
    b=np.array([.6961663,.4079426,.8974794])
    c=np.array([.0684043,.1162414,9.896161])
    return float(np.sqrt(1+np.sum(b*wl**2/(wl**2-c**2))))
def eps_tio2(wl):
    # Knots neighboring the three benchmark wavelengths. Source Chen et al.
    for a,b,n,m in [(.444,.452,2.51101,2.49678),(.548,.556,2.39233,2.38692),(.644,.652,2.34345,2.34056)]:
        if a<=wl<=b:return n*n+(m*m-n*n)*((wl-a)/(b-a))
    p=STORE/'tio2.csv'
    if not p.exists():p.write_bytes(get(TIO2))
    t=np.genfromtxt(p,delimiter=',',comments='#')
    if not .425<=wl<=.7:raise ValueError("outside supported lossless range")
    return float(np.interp(wl,t[:,0],t[:,1]**2))
def orient(arr,mask90=0,all90=False,mask180=0):
    return np.concatenate([np.rot90(a,((mask90>>i)&1)+int(all90)+2*((mask180>>i)&1)) for i,a in enumerate(arr)],axis=0)

