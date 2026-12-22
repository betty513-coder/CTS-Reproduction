"""Select a physical checkpoint per design. Keep originals and all failed trials."""
from results import *
from hashlib import sha256
from statistics import mean
def load(k):
    with (tbl/(k+'.csv')).open() as f:return list(csv.DictReader(f))
def materialize():
    rows=load('delta')
    full=load('physical')
    assert len(rows)==4*len(names)==32
    choices=[]
    for n in names:
        base=next(x for x in full if x['design']==n and x['method']=='ref')
        for m in ['R','S','G','H']:
            r=next(x for x in rows if x['design']==n and x['method']==m)
            reason=r['pin_fail'].split('|') if r['pin_fail'] else []
            if int(r['edits'])>0 and float(r['gain_pct'])<=0:reason.append('no_gain')
            if float(r['fall_delta'])>1:reason.append('fall_skew')
            if float(r['rise_max_delta'])>.5:reason.append('rise_latency')
            if reason:
                outcome='rollback'
            else:
                outcome='keep' if int(r['edits']) else 'unchanged'
            src=r['source'] if outcome=='keep' else 'ref'
            source=root/n/src
            edits=lines(source/'edit.tcl') if src!='ref' else ''
            target=Path('v2/selected')/m/n
            target.mkdir(exist_ok=True,parents=True)
            (target/'edit.tcl').write_text(edits)
            chosen=stage_row(n,src,'drt')
            assert chosen['edits']==len(edits.splitlines())
            assert chosen['drc']==0
            assert all(min(0,chosen[k])>=min(0,float(base[k])) for k in keys)
            for k in ('max_slew','max_capacitance'):
                new,_,worse=delta(viol(root/n/'ref'/('drt.'+k)),viol(source/('drt.'+k)))
                assert not new and not worse
            for k in ['fall_skew','max_ps']:
                assert chosen[k]-float(base[k])<=dict(fall_skew=1,max_ps=.5)[k]
            assert chosen['skew']<=float(base['skew'])
            choices.append(dict(design=n,method=m,outcome=outcome,reason='|'.join(reason),source=src,
                                edits=chosen['edits'],base_ps=base['skew'],skew_ps=chosen['skew'],
                                gain_pct=gain(float(base['skew']),chosen['skew']),setup_ws=chosen['setup_ws'],
                                setup_tns=chosen['setup_tns'],hold_ws=chosen['hold_ws'],hold_tns=chosen['hold_tns'],
                                cap=chosen['max_capacitance_rows'],slew=chosen['max_slew_rows'],drc=chosen['drc'],
                                odb=source/'drt.odb',spef=source/'drt.spef',
                                edits_sha256=sha256(edits.encode()).hexdigest()))
    save(tbl/'selected.csv',choices)
    for key in 'RSGH':
        subset=[c for c in choices if c['method']==key]
        print('Selected',key,Counter(c['outcome'] for c in subset),sum(c['edits'] for c in subset),round(mean(c['gain_pct'] for c in subset),4))
if __name__=='__main__':materialize()
