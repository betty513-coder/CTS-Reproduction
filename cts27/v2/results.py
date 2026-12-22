"""Reconstruct guarded experiments from reports. No stale metrics or projected routes."""
import sys,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
sys.path.insert(0,str(Path.cwd()))
from analyze import *
from collections import Counter
from statistics import mean
tbl=Path('v2/tables')
tbl.mkdir(exist_ok=True)
keys=('setup_ws','setup_tns','hold_ws','hold_tns')
def records(p):
    with p.open() as h:return list(csv.DictReader(h,delimiter='\t'))
def viol(p,unit=1):
    assert p.is_file(),p
    raw=[a.split() for a in lines(p).splitlines() if 'VIOLATED' in a]
    data={a[0]:float(a[-2])*unit for a in raw}
    assert len(data)==len(raw),p
    return data
def delta(a,b,tol=1.e-5):
    return (len(b.keys()-a.keys()),len(a.keys()-b.keys()),
            sum(b[k]<a[k]-tol for k in a.keys()&b.keys()))
def cpu(p):
    u,s,w=map(float,p.read_text().split())
    return u+s
def check_pins(n,m,s):
    a=tab(root/n/'ref/cts.tsv','pin')
    b=tab(phys(n,m)/(s+'.tsv'),'pin')
    assert a.keys()==b.keys()
    assert all(a[p][k]==b[p][k] for p in a for k in ('x','y','net'))
def prefix(n):
    folder=root/n/'prefix'
    assert 'PREFIX_DONE' in lines(folder/'search.log')
    rec=records(folder/'checks.tsv')
    skew=records(folder/'skew.tsv')
    assert len(skew)==len(rec)
    for i,(r,s) in enumerate(zip(rec,skew)):
        assert (r['step']=='0' and s['method']=='ref') or r['step']==s['method']+'.'+s['step']
        r.update(design=n,method=s['method'],rise_ps=s['rise_ps'],fall_ps=s['fall_ps'],max_ps=s['max_ps'])
    return rec
def endpoint(n,m,k,b):
    folder=root/n/'prefix'
    src=phys(n,m).name
    assert 'END_DONE' in lines(folder/(src+'.endpoint.log')),(n,m)
    ep=viol(folder/(src+'.'+k+'.end'),1000)
    assert abs(sum(ep.values())-b)<max(.001,abs(b)*1e-6),(n,m,k,sum(ep.values()),b)
    return ep
def diff_row(n,method,m,b,t,pre):
    d=phys(n,m)
    row=dict(design=n,method=method,source=d.name,edits=t['edits'],skew_ps=t['skew'],gain_pct=gain(b['skew'],t['skew']),
             rise_max_delta=t['max_ps']-b['max_ps'],fall_delta=t['fall_skew']-b['fall_skew'],
             drc=t['drc'],wire_pct=-gain(b['wire_um'],t['wire_um']))
    bad=[]
    for k in keys:
        row[k+'_delta']=t[k]-b[k]
        if min(t[k],0)<min(b[k],0):bad.append(k)
    if t['drc']>b['drc']:bad.append('drc')
    e=[]
    for k in ['max_slew','max_capacitance']:
        a=viol(root/n/'ref'/('drt.'+k))
        z=viol(d/('drt.'+k))
        assert len(z)==t[k+'_rows']
        row[k+'_new'],row[k+'_removed'],row[k+'_worse']=delta(a,z)
        if len(z)>len(a):bad.append(k)
        if row[k+'_new'] or row[k+'_worse']:e.append(k)
    row['count_fail']='|'.join(bad)
    row['pin_fail']='|'.join(sorted(set(bad+e)))
    row['retained_pct']=0 if bad or e else row['gain_pct']
    row['count_retained_pct']=0 if bad else row['gain_pct']
    for test,k in [('setup','max'),('hold','min')]:
        a=endpoint(n,'ref',k,b[test+'_tns'])
        z=endpoint(n,m,k,t[test+'_tns'])
        row[test+'_new'],row[test+'_removed'],row[test+'_worse']=delta(a,z,.001)
    replay=metric(lines(root/n/m/'replay.log'))
    final=next((x for x in reversed(pre) if x['method']==m),pre[0])
    assert (t['edits']==0)==(final==pre[0])
    row['predicted_pass']=int(final['decision'] in ('start','pass'))
    for k in (*keys,'skew'):
        field='rise_ps' if k=='skew' else k
        row['est_'+k+'_delta']=float(final[field])-float(pre[0][field])
        row['replay_'+k+'_delta']=replay[k]-b[k]
        row['rerouting_'+k+'_delta']=t[k]-replay[k]
    return row
def process(partial=False):
    raw=[];pairs=[];prefixes=[];search=[];checks=[];summary=[]
    for n in names:
        if partial and not all('DONE' in lines(phys(n,m)/'drt.log') and 'END_DONE' in lines(root/n/'prefix'/(phys(n,m).name+'.endpoint.log')) for m in ('guard','routeopt','ref')+ (('pair',) if (root/n/'pair').is_dir() else ())):continue
        pre=prefix(n)
        prefixes+=pre
        b=stage_row(n,'ref','drt')
        base=stage_row(n,'ref','grt')
        assert abs(float(pre[0]['rise_ps'])-base['skew'])<.003
        for k in keys:assert abs(float(pre[0][k])-base[k])<max(.001,abs(base[k])*1.e-6),(n,k)
        raw.append(b)
        for m in ('routeopt','guard','pair'):
            p=root/n/m
            if m=='pair' and not p.exists():continue
            for stage in ('grt','drt'):
                z=stage_row(n,m,stage)
                assert z
                check_pins(n,m,stage)
                raw.append(z)
            edits=lines(p/'edit.tcl').splitlines()
            assert len(edits)==z['edits']<=12
            prefixes_m=[a for a in pre if a['method']==m]
            assert len(edits)==len(prefixes_m)
            assert all(x.split()[1:]==[a['buf'],a['cell']] for x,a in zip(edits,prefixes_m))
            if m=='routeopt':continue
            scr=records(p/'checks.tsv')[1:]
            for a in scr:checks.append(dict(design=n,method=m,**a))
            rejected=sum(a['decision']!='accept' for a in scr)
            accepted=len(scr)-rejected
            assert accepted*(2 if m=='pair' else 1)==len(edits)
            if prefixes_m:assert prefixes_m[-1]['decision']=='pass'
            if m=='guard':assert all(a['decision']=='pass' for a in prefixes_m)
            if m=='pair':assert not (root/n/'guard/edit.tcl').stat().st_size
            tr=records(p/'search.tsv')
            assert abs(float(tr[-1]['rise_ps'])-float((prefixes_m or pre[:1])[-1]['rise_ps']))<.005
            probes=int(re.search(r'probes (\d+)',lines(p/'search.log'))[1])
            search.append(dict(design=n,method=m,edits=len(edits),probes=probes,checks=len(scr),rejected=rejected,search_cpu=cpu(p/'search.time')))
        if not partial:
            for ctrl,orig in [('fullrc','routeopt'),('repeat','guard')]:
                assert 'SEARCH_MS' in lines(root/n/ctrl/'search.log')
                assert (root/n/ctrl/'edit.tcl').read_bytes()==(root/n/orig/'edit.tcl').read_bytes()
        dest='pair' if (root/n/'pair').is_dir() else 'guard'
        row=dict(design=n,B=b['skew'],sinks=b['sinks'],buffers=b['buffers'])
        stopfile=root/n/'stop/edit.tcl'
        stop='routeopt' if stopfile.stat().st_size else 'ref'
        if stop=='routeopt':assert stopfile.read_bytes()==(root/n/'routeopt/edit.tcl').read_bytes()
        for key,m in [('R','routeopt'),('S',stop),('G','guard'),('H',dest)]:
            t=next(z for z in raw if z['design']==n and z['method']==m and z['stage']=='drt')
            r=diff_row(n,key,m,b,t,pre)
            pairs.append(r)
            row[key]=r['skew_ps']
            for k in ('edits','gain_pct','pin_fail','retained_pct'):row[key+'_'+k]=r[k]
        summary.append(row)
    if not partial:
        assert len(summary)==8
        assert len(search)==10
        assert len({(s['design'],s['source']) for s in raw if s['stage']=='drt'})==17
    for k,data in [('physical',raw),('delta',pairs),('prefixes',prefixes),('checks',checks),('search',search),('comparison',summary)]:
        save(tbl/(k+'.csv'),data)
    print('Designs:',len(summary))
    for r in summary:print(r['design'],*[round(r[k],3) for k in 'BRSGH'],r['G_pin_fail'],r['H_pin_fail'])
    for m in 'RSGH':
        part=[r for r in pairs if r['method']==m]
        if part:print(m,'edits',sum(r['edits'] for r in part),'gain',round(mean(r['gain_pct'] for r in part),4),'screened',round(mean(r['retained_pct'] for r in part),4))
if __name__=='__main__':process('--partial' in sys.argv)
