"""Independent per-cell and periodic ruler checks on unmodified development masks."""
import json
from optics.data import REPORT,DEV,stamp
from optics.clearance import measure
def run():
    report={}
    for i in sorted(DEV):
        report[i]=[measure(i,0,q) for q in (0,1)]
        print(i,report[i][0]['local_min_nm'],[v['periodic_nm'] for v in report[i]])
    (REPORT/'O3e_dev.json').write_text(json.dumps(dict(when=stamp(),cases=report),indent=2))
if __name__=='__main__':run()
