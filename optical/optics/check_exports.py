"""Verify the browser's real export action and altered-report controls."""
import json,sys,collections,copy
from optics.plan_verify import verify,example,read_file,source_bytes

def run():
    tested=collections.Counter()
    first=None
    for line in sys.stdin:
        d=json.loads(line.lstrip('\ufeff'))
        tag=d['label'];report=d['report']
        if tag.startswith('public'):
            index=int(tag[6:])
            raw=source_bytes(read_file(f'cache/optics/{index}.json'))
        else:raw=example(int(tag[-1]))
        outcome=verify(raw,report)
        tested[tuple(outcome['proof'])]+=1
        if outcome['maximum_checked'] and first is None:first=(raw,report)
    if first is None:raise AssertionError('missing reports')
    raw,report=first
    def changed(update):
        q=copy.deepcopy(report)
        update(q)
        try:verify(raw,q)
        except (ValueError,TypeError,KeyError):return
        raise AssertionError('altered report accepted')
    changed(lambda r:r.update(original_binary_sha256='0'*64))
    changed(lambda r:r.update(gap_nm=1.))
    changed(lambda r:r.update(upper_bounds_zero_based_cells_in_initial_rotation_class=[]))
    changed(lambda r:r['instructions_from_original_input'][0].update(x_nm=1))
    changed(lambda r:r['witness_zero_based_cells_in_first_cell_pixel_frame'].update(a=[0,0]))
    count=sum(tested.values())
    if count!=(16 if '--synthetic' in sys.argv else 94):raise AssertionError(count)
    print(count,'export reports verified, five altered reports rejected',dict(tested))
if __name__=='__main__':run()
