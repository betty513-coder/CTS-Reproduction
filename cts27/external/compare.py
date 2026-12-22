"""Post-route audit. Run in a full experiment or the text-only replication bundle."""
import csv,os,sys,statistics as st,hashlib,re
from pathlib import Path
here=Path(__file__).resolve().parent
os.chdir(here.parent)
sys.path[:0]=[str(Path.cwd()/'v2'),str(Path.cwd())]
from results import (stage_row,phys,names,labels,keys,delta,viol,gain,lines,save,root,metric,check_pins)
def read(p):
    with open(p) as f:return list(csv.DictReader(f,delimiter='\t' if str(p).endswith('.tsv') else ','))
def edits(d):
    return [tuple(s.split()[1:]) for s in lines(d/'edit.tcl').splitlines() if s.strip()]
def audit_w(d):
    cand=read(d/'checks.tsv')[1:]
    path=read(d/'search.tsv')
    moves=edits(d)
    assert len(path)==len(moves)+1
    score=lambda a:(float(a['setup_ws']),float(a['setup_tns']),-float(a['score']))
    for step,move in enumerate(moves,1):
        opts=[c for c in cand if int(c['step'])==step and c['decision']=='eligible']
        best=max(opts,key=score)
        assert move==(best['buf'],best['cell']) and abs(float(best['score'])-float(path[step]['score']))<.005
    assert not any(a['decision']=='eligible' and int(a['step'])>len(moves) for a in cand)
    return len(cand),float(path[-1]['rise_ps']),0
def audit_hill(d):
    tests=[];available=[];tied=0;selection=[]
    for line in lines(d/'search.log').splitlines():
        a=line.split()
        if line.startswith('TEST '):tests.append(a)
        elif line.startswith('MOVE '):available.append(a[1:])
        elif line.startswith('PICK '):
            k=int(a[1]); costs=[float(r[2]) for r in available]
            assert costs[k]==min(costs)
            tied+=int(costs.count(min(costs))>1)
            selection.append(tuple(available[k][:2])); available=[]
        elif line.startswith('ANSWER '):rise=float(a[2])
    assert selection==edits(d) and not available
    return len(tests),rise,tied
def audit_reuse(d,src):
    e=edits(d)
    assert len(e)<=12 and len({b for b,c in e})==len(e)
    if d==src:return 'own'
    assert sorted(e)==sorted(edits(src))
    if e==edits(src):return 'same sequence' if e else 'no edit'
    pairs=[r.split() for r in lines(d/'grt_hashes').splitlines()]
    assert len(pairs)==2 and pairs[0][0]==pairs[1][0]
    assert [str(p/'grt.odb') for p in (d,src)]==[j[1] for j in pairs]
    for digest,fn in pairs:
        if Path(fn).exists():assert hashlib.sha256(Path(fn).read_bytes()).hexdigest()==digest
    return 'identical GRT database'
def decision(n,m):
    method={'S':'stop','G':'guard','W':'slack','A':'hill'}[m]
    d=root/n/method
    assert (d/'edit.tcl').is_file()
    if m=='S': tag='routeopt' if edits(d) else 'ref'
    else:tag=method
    src=phys(n,tag)
    share=audit_reuse(d,src)
    if m=='W':checks,est,ties=audit_w(d)
    elif m=='A':checks,est,ties=audit_hill(d)
    else:
        checks=len(read(d/'checks.tsv'))-1
        est=float(read(d/'search.tsv')[-1]['rise_ps']);ties=''
    r=stage_row(n,tag,'drt')
    b=stage_row(n,'ref','drt')
    assert r and b and len(edits(d))==r['edits']
    check_pins(n,tag,'drt')
    flags=[k for k in keys if min(0,r[k])<min(0,b[k])]
    if r['edits'] and r['skew']>=b['skew']:flags.append('skew')
    if r['fall_skew']>b['fall_skew']+1:flags.append('fall_skew')
    if r['max_ps']>b['max_ps']+.5:flags.append('latency')
    if r['drc']>b['drc']:flags.append('drc')
    raw=gain(b['skew'],r['skew'])
    info=dict(design=n,label=labels[n],policy=m,source=src.name,physical_basis=share,edits=r['edits'],
              checks=checks,top_ties=ties,estimated_ps=est,base_ps=b['skew'],trial_ps=r['skew'],raw_pct=raw,
              delta_fall_ps=r['fall_skew']-b['fall_skew'],delta_latency_ps=r['max_ps']-b['max_ps'],
              drc=r['drc'],wire_delta_um=r['wire_um']-b['wire_um'])
    for k in keys:info['delta_'+k+'_ps']=r[k]-b[k]
    relaxed=flags.copy()
    for k in ('max_slew','max_capacitance'):
        v0=viol(root/n/'ref'/('drt.'+k));v1=viol(src/('drt.'+k))
        new,removed,worse=delta(v0,v1)
        info[k+'_new']=new;info[k+'_cleared']=removed;info[k+'_worse']=worse
        inc=max([v0[j]-v1[j] for j in v0.keys()&v1.keys()]+[0.])
        info[k+'_max_increase']=inc
        if new or worse:flags.append(k)
        if new or (worse if k=='max_slew' else inc>.01):relaxed.append(k)
    status='rollback' if flags else 'keep' if r['edits'] else 'unchanged'
    info.update(decision=status,reason='|'.join(flags),retained_pct=0 if flags else raw,
                cap_tol_001_pct=0 if relaxed else raw,final_ps=b['skew'] if flags else r['skew'])
    return info
def main():
    original={(x['design'],x['method']):x for x in read('v2/tables/selected.csv')}
    out=[];stats=[]
    for n in names:
        for m in 'SGWA':
            info=decision(n,m)
            if m in 'SG':
                old=original[n,m]
                assert info['decision']==old['outcome'] and info['retained_pct']==float(old['gain_pct'])
            out.append(info)
    save(here/'comparison.csv',out)
    for m in 'SGWA':
        sub=[r for r in out if r['policy']==m]
        our=[r for r in out if r['policy']=='S']
        assert len(sub)==8 and [r['design'] for r in sub]==[r['design'] for r in our]
        diff=[i['retained_pct']-j['retained_pct'] for i,j in zip(our,sub)]
        wins=sum(x>1e-9 for x in diff);loss=sum(x< -1e-9 for x in diff)
        r=dict(policy=m,edits=sum(x['edits'] for x in sub),checks=sum(x['checks'] for x in sub),
               reroutes=sum(bool(x['edits']) for x in sub),rollback=sum(x['decision']=='rollback' for x in sub),
               kept_edits=sum(x['edits'] for x in sub if x['decision']=='keep'),
               raw_pct=st.mean(x['raw_pct'] for x in sub),retained_pct=st.mean(x['retained_pct'] for x in sub),
               cap_tol_001_pct=st.mean(x['cap_tol_001_pct'] for x in sub),final_mean_ps=st.mean(x['final_ps'] for x in sub),
               S_minus_method_pp=st.mean(diff),S_wins=wins,ties=8-wins-loss,S_losses=loss)
        stats.append(r);print(r)
    save(here/'summary.csv',stats)
    for x in out:
        if x['policy'] in 'WA' and x['design'] in ['ibex_core','dynamic_node_top_wrap']:
            print(x['policy'],x['label'],x['trial_ps'],x['decision'],x['reason'],x['max_capacitance_max_increase'])
if __name__=='__main__':main()
