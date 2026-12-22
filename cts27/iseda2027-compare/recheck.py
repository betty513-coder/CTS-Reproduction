"""Regenerate the policy-level comparison from final route and endpoint reports.
Run from a cts27 experiment (both routing logs and the v2 tables required).
"""
from pathlib import Path
import sys, csv, os, statistics
base=Path(__file__).resolve().parent
os.chdir(base.parent)
sys.path[:0]=[str(Path.cwd()/'v2'),str(Path.cwd())]
from results import stage_row, phys, names, root, keys, lines, delta, viol, gain, save, labels
def read(name):
    with open('v2/tables/'+name+'.csv') as f:return list(csv.DictReader(f))
sel={(a['design'],a['method']):a for a in read('selected')}
decisions=[]
uniq=set()
for n in names:
    b=stage_row(n,'ref','drt')
    for m,stage in [('B','ref'),('W','slack'),('A','hill'),('D','dsize'),('L','leafopt'),('P','placeopt'),('R','routeopt'),('S','routeopt' if lines(root/n/'stop/edit.tcl') else 'ref'),('G','guard'),('H','pair' if (root/n/'pair/edit.tcl').exists() else 'guard')]:
        d=phys(n,stage)
        uniq.add(d)
        r=stage_row(n,stage,'drt')
        assert r['drc']==0 and r['buffers']==b['buffers']
        if m=='S':assert lines(d/'edit.tcl')==lines(root/n/'stop/edit.tcl')
        fails=[k for k in keys if min(0,r[k])<min(0,b[k])]
        if r['edits'] and r['skew']>=b['skew']:fails.append('skew')
        if r['fall_skew']>b['fall_skew']+1:fails.append('fall_skew')
        if r['max_ps']>b['max_ps']+.5:fails.append('latency')
        if r['drc']>b['drc']:fails.append('drc')
        cap_worse=0
        sensitivity=fails.copy()
        for k in ('max_capacitance','max_slew'):
            new,cleared,worse=delta(viol(root/n/'ref'/('drt.'+k)),viol(d/('drt.'+k)))
            if new or worse:fails.append(k)
            a=viol(root/n/'ref'/('drt.'+k));z=viol(d/('drt.'+k))
            if k=='max_capacitance':
                cap_worse=max([a[i]-z[i] for i in a.keys()&z.keys()]+[0])
                if new or cap_worse>0.01:sensitivity.append(k)
            elif new or worse:sensitivity.append(k)
        g=gain(b['skew'],r['skew'])
        status='rollback' if fails else 'keep' if r['edits'] else 'unchanged'
        rec=dict(design=n,policy=m,source=d.name,base_ps=b['skew'],trial_ps=r['skew'],edits=r['edits'],decision=status,reason='|'.join(fails),raw_pct=g,max_existing_cap_increase_ff=cap_worse,cap_tol_001_pct=0 if sensitivity else g,retained_pct=0 if fails else g,final_ps=b['skew'] if fails else r['skew'])
        if (n,m) in sel:
            orig=sel[n,m]
            assert orig['outcome']==status and float(orig['gain_pct'])==rec['retained_pct']
        decisions.append(rec)
assert len(uniq)==29 and len(decisions)==80
with open('external/comparison.csv') as f:
    check={(r['design'],r['policy']):r for r in csv.DictReader(f)}
with open('dsize/comparison.csv') as f:
    check.update({(r['design'],r['policy']):r for r in csv.DictReader(f)})
for d in decisions:
    if d['policy'] not in 'SGWAD': continue
    other=check[d['design'],d['policy']]
    for k in ('trial_ps','base_ps','final_ps','raw_pct','cap_tol_001_pct','retained_pct'):
        assert d[k]==float(other[k])
    for k in ('decision','source'):
        assert d[k]==other[k]
save(base/'per_design.csv',decisions)
summary=[]
for m in 'LPRGHWADS':
 a=[x for x in decisions if x['policy']==m]
 r=dict(policy=m,edits=sum(x['edits'] for x in a),reroutes=sum(bool(x['edits']) for x in a),rollback=sum(x['decision']=='rollback' for x in a),raw_pct=statistics.mean(x['raw_pct'] for x in a),retained_pct=statistics.mean(x['retained_pct'] for x in a),cap_tol_001_pct=statistics.mean(x['cap_tol_001_pct'] for x in a))
 summary.append(r)
 print(m,r)
 if m in 'LP':print([(x['design'],x['decision'],x['reason']) for x in a])
save(base/'policies.csv',summary)

# Accepted cases, full-precision comparison underlying Table V.
physical={(r['design'],r['method']):r for r in read('physical') if r['stage']=='drt'}
kept=[]
for row in decisions:
    if row['policy']!='S' or row['decision']!='keep': continue
    name=row['design']
    b,s=[physical[name,m] for m in ('ref', row['source'])]
    changes={'d_'+k:float(s[k])-float(b[k]) for k in ('max_ps','fall_skew','setup_ws','setup_tns','hold_ws','hold_tns','wire_um')}
    kept.append(dict(design=name,edits=row['edits'],**changes,setup_ps=s['setup_ws'],hold_ps=s['hold_ws'],cap=s['max_capacitance_rows'],slew=s['max_slew_rows']))
assert len(kept)==4
save(base/'retained.csv',kept)
