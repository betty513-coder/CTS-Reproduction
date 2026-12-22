"""Cross-check timing, connectivity, replays, runtime and deterministic edits."""
from analyze import *
from collections import Counter
import hashlib
def cpu(f):
    u,s,w=map(float,lines(f).split())
    return u+s
def main():
    rows=[]; timing=[]
    for n in names:
        base=root/n/'ref'
        pins=tab(base/'cts.tsv','pin')
        bt=tree(base/'cts.tree')
        lookup={r['output']:i for i,r in bt.items()}
        leaf={lookup[r['net']] for r in pins.values()}
        visited=set()
        for pin in pins.values():
            net=pin['net']; path=set()
            while net in lookup:
                buf=lookup[net]
                assert buf not in path
                path.add(buf);visited.add(buf)
                net=bt[buf]['input']
            assert net in ('CK','clk','clk_i')
        assert visited==set(bt),(n,len(visited),len(bt))
        for mode in methods:
            d=phys(n,mode)
            for stage in ('grt','drt'):
                a=tab(d/(stage+'.tsv'),'pin')
                assert pins.keys()==a.keys()
                assert all(tuple(pins[k][i] for i in ['net','x','y'])==tuple(a[k][i] for i in ['net','x','y']) for k in pins)
        for mode in ['ref','placeopt','leafopt','routeopt']:
            p=root/n/mode
            t=lines(p/'replay.log')
            assert 'VERIFY_MS' in t and 'ERROR' not in t
            rec=metric(t)
            edits=lines(p/'edit.tcl').splitlines()
            assert len(edits)<=12 and len(set(x.split()[1] for x in edits))==len(edits)
            internal=sum(x.split()[1] not in leaf for x in edits)
            if mode=='leafopt':assert not internal
            if mode=='ref':assert abs(rec['skew']-metric(lines(base/'drt.log'))['skew'])<.002
            if mode in ['routeopt','placeopt']:
                profile=root/n/'profile'
                assert (profile/mode/'edit.tcl').read_bytes()==(p/'edit.tcl').read_bytes()
                assert (profile/(mode+'.capdiff')).stat().st_size==0
                cpu_parts=[cpu(profile/(mode+'.'+s+'.time')) for s in ('pre','filter','search')]
                timing.append(dict(design=n,method=mode,prep_cpu=cpu_parts[0],filter_cpu=cpu_parts[1],search_cpu=cpu_parts[2],total_cpu=sum(cpu_parts),
                      internal_edits=internal,leaf_edits=len(edits)-internal,edit_sha256=hashlib.sha256((p/'edit.tcl').read_bytes()).hexdigest()))
            rows.append(dict(design=n,method=mode,edits=len(edits),internal=internal,**rec))
    save(Path('tables/replay.csv'),rows)
    save(Path('tables/cost.csv'),timing)
    print('PASS: clock connectivity, pin locations, parasitic totals, baseline replay, deterministic edits')
if __name__=='__main__':main()
