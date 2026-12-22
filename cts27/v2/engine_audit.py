"""Treat useful-skew as a separate CTS-stage check, with exact DEF comparisons."""
from results import *
def verify():
    rows=[]
    for n in names:
        t=root/n
        if not (t/'useful/physical.sha256').exists():continue
        hashes={}
        stats={}
        for m in ('normal','useful'):
            q=t/m
            s=lines(q/'engine.log')
            assert 'ENGINE_DONE' in s
            stats[m]=metric(s)
            hashes[m]=[s.split()[0] for s in lines(q/'physical.sha256').splitlines()]
            assert len(hashes[m])==3
        r,u=stats['normal'],stats['useful']
        b=metric(lines(t/'ref/cts.log'))
        assert abs(r['skew']-b['skew'])<.002,n
        identical=hashes['useful'][0]==hashes['normal'][0]
        rows.append(dict(design=n,original_odb_match=int(hashes['normal'][1]==hashes['normal'][2]),
                         identical_def=int(identical),no_insert_warning=int('CTS-0231' in lines(t/'useful/engine.log')),
                         cts_skew_ps=r['skew'],useful_skew_ps=u['skew'],setup_ws_delta=u['setup_ws']-r['setup_ws'],
                         hold_ws_delta=u['hold_ws']-r['hold_ws'],setup_tns_delta=u['setup_tns']-r['setup_tns']))
    save(tbl/'engine.csv',rows)
    print('CTS comparisons:',len(rows),'identical DEF:',sum(z['identical_def'] for z in rows))
if __name__=='__main__':verify()
