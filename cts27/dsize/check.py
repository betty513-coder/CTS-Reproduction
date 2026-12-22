"""Replay the recorded decision tree, certify optimality within each round, and recheck routed trees."""
from driver import tm,solve,parse
from pathlib import Path
from statistics import mean
import sys,random,csv
sys.path.insert(0,str(Path.cwd()))
from external.compare import root,names,lines,edits,audit_reuse,phys,stage_row,check_pins,save,keys,viol,delta,gain
out=Path('dsize')
def audit(n):
    d=root/n/'dsize'
    history=[];trials=[];accepted=[];available=[];rounds=[]
    generators=[random.Random(seed) for seed in [2027]+list(range(32))]
    for line in lines(d/'search.log').splitlines():
        z=line.split()
        if line.startswith('ROOT '): cur=('-','-',float(z[1]),tm(z[2],z[3]))
        if line.startswith('TEST '):
            trials.append(z);history.append(z)
        if line.startswith('MOVE '):available.append(z[1:3])
        if line.startswith('CHOOSE '):step=int(z[1])
        if line.startswith('DECIDE '):
            assert step==len(rounds)+1 and all(int(t[1])==step for t in trials)
            options=parse(trials)
            assert [list(x[:2]) for x in options]==available
            k=int(z[1]); idx,visits=solve(cur,options,generators[0])
            assert k==idx and visits==list(map(int,z[2:]))
            # Recompute loss using integer 1e-5 ps slack units, independent of the search arithmetic.
            scores=[(-100*min(0,round(float(t[5])*1e5))-round(float(t[6])*1e5),float(t[4]),i)
                    for i,t in enumerate(x for x in trials if len(x)==7)]
            scores.append((round(float(cur[3])*1e8),cur[2],-1))
            assert min(scores)[2]==k,(n,step,k,scores)
            assert all(solve(cur,options,g)[0]==k for g in generators[1:])
            nxt=cur if k<0 else options[k]
            tied=sum(x[0]==min(scores)[0] for x in scores)
            rounds.append(dict(design=n,step=step,checked=len(trials),eligible=len(options),optimal_incl_noop=tied,
                flat=int(len(options)>0 and tied==len(scores)),before_loss=cur[3],after_loss=nxt[3],chosen=k,
                chosen_buffer=nxt[0] if k>=0 else '',chosen_cell=nxt[1] if k>=0 else '',seeds_verified=33))
            if k>=0:accepted.append(nxt[:2])
            cur=nxt
            trials=[];available=[]
        if line.startswith('ANSWER '):
            assert abs(float(z[1])-cur[2])<.005
            est=float(z[2])
    assert edits(d)==accepted and (len(accepted)==12 or rounds[-1]['chosen']==-1)
    assert 'VERIFY_MS' in lines(d/'replay.log')
    return rounds,est
def evaluate(n,rounds,est):
    d=root/n/'dsize'
    src=phys(n,'dsize')
    how=audit_reuse(d,src)
    b=stage_row(n,'ref','drt')
    r=stage_row(n,'dsize','drt')
    check_pins(n,'dsize','drt')
    assert len(edits(d))==r['edits'] and r['buffers']==b['buffers']
    bad=[k for k in keys if min(0,r[k])<min(0,b[k])]
    if r['edits'] and r['skew']>=b['skew']:bad.append('skew')
    if r['fall_skew']>b['fall_skew']+1:bad.append('fall_skew')
    if r['max_ps']>b['max_ps']+.5:bad.append('latency')
    if r['drc']>b['drc']:bad.append('drc')
    a=viol(root/n/'ref/drt.max_slew');z=viol(src/'drt.max_slew')
    new,cleared,worse=delta(a,z)
    if new or worse:bad.append('max_slew')
    a=viol(root/n/'ref/drt.max_capacitance');z=viol(src/'drt.max_capacitance')
    new,cleared,worse=delta(a,z)
    inc=max([a[i]-z[i] for i in a.keys()&z.keys()]+[0.])
    relaxed=bool(bad or new or inc>.01)
    if new or worse:bad.append('max_capacitance')
    g=gain(b['skew'],r['skew'])
    return dict(design=n,policy='D',source=src.name,reuse=how,edits=r['edits'],checks=sum(t['checked'] for t in rounds),
                loss_ties=sum(t['optimal_incl_noop']>1 for t in rounds),estimated_ps=est,
                decision='rollback' if bad else 'keep' if r['edits'] else 'unchanged',reason='|'.join(bad),
                base_ps=b['skew'],trial_ps=r['skew'],final_ps=b['skew'] if bad else r['skew'],raw_pct=g,
                retained_pct=0 if bad else g,cap_tol_001_pct=0 if relaxed else g,new_cap=new,worse_cap=worse,
                max_cap_increase_ff=inc,**{'delta_'+k:r[k]-b[k] for k in keys})
if __name__=='__main__':
    rows=[];details=[]
    for n in names:
        rounds,est=audit(n);details+=rounds
        rows.append(evaluate(n,rounds,est))
    save(out/'rounds.csv',details);save(out/'comparison.csv',rows)
    summary=dict(policy='D',edits=sum(x['edits'] for x in rows),kept_edits=sum(x['edits'] for x in rows if x['decision']=='keep'),
                 checks=sum(x['checks'] for x in rows),reroutes=sum(x['edits']>0 for x in rows),
                 rollback=sum(x['decision']=='rollback' for x in rows),flat=sum(x['flat'] for x in details),
                 rounds_with_options=sum(x['eligible']>0 for x in details),
                 **{k:mean(r[k] for r in rows) for k in ['raw_pct','retained_pct','cap_tol_001_pct','final_ps']})
    print(summary)
    save(out/'summary.csv',[summary])
