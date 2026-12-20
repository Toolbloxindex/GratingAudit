"""Keep the exploratory plans and implementations for O3f, O3g and O9 intact."""
import sys,json
from pathlib import Path
from optics.data import REPORT,stamp,sha
LOCK=REPORT/'O9_lock.json'
def files():
    src=[Path('optics')/f'{name}.py' for name in ('o3f','o3g','selector','o9','o9_lock','official11','data','o0','o3','placement2d')]
    docs=[REPORT/name for name in ('O3f.md','O3g.md','O9.md','O8_split.json','O3e_rows.csv','O3c_rows.csv','Public-artifacts.csv')]
    return {p.as_posix():sha(p.read_bytes()) for p in src+docs}
def guard():
    assert json.loads(LOCK.read_text())['files']==files()
def freeze():
    if LOCK.exists():raise FileExistsError(LOCK)
    for name in ('O9_local_26.json','O9_score.json','O3f_score.json','O3g_score.json'):
        if (REPORT/name).exists():raise FileExistsError(name)
    assert not list(REPORT.glob('O3g_local_*.json'))
    lock=dict(when=stamp(),files=files(),o8_reserve_exclusions=[26,11,32],local_selector_only=[15,31,36])
    LOCK.write_text(json.dumps(lock,indent=2))
    print('locked',len(lock['files']),sha(LOCK.read_bytes()))
if __name__=='__main__':
    if 'freeze' in sys.argv:freeze()
    guard()
