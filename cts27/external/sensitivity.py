"""Sweep only the final cap tolerance. Enumerate all AIMA maximizing tie outcomes."""
from compare import root,here,names,lines,read,edits,save,audit_hill,decision,viol
from statistics import mean
from collections import defaultdict
def inspect_ties():
    # Check that the search paths include every branch of every maximum tie.
    tiecase='dynamic_node_top_wrap'
    rows=[]
    for n in names:
        paths=defaultdict(set)
        options={}
        for tag in (['hill','hill_alt'] if n==tiecase else ['hill']):
            d=root/n/tag
            checks,est,ties=audit_hill(d)
            assert ties==int(n==tiecase)
            choices=[]; prefix=()
            for line in lines(d/'search.log').splitlines():
                z=line.split()
                if line.startswith('MOVE '): choices.append((z[1],z[2],float(z[3])))
                if not line.startswith('PICK '):continue
                best=min(x[2] for x in choices)
                winners={x[:2] for x in choices if x[2]==best}
                assert options.setdefault(prefix,winners)==winners
                pick=choices[int(z[1])][:2]
                paths[prefix].add(pick)
                if len(winners)>1:
                    rows.append(dict(design=n,step=len(prefix)+1,view=tag,seed=2027 if tag=='hill' else 1,
                                     best_J=best,cell=pick[1],buffer=pick[0],num_best=len(winners),
                                     total_edits=len(edits(d)),checks=checks,estimated_skew_ps=est))
                prefix=prefix+(pick,)
                choices=[]
            assert list(prefix)==edits(d)
            if tag=='hill_alt' or n!=tiecase: assert edits(d)==edits(root/n/'guard')
        assert dict(paths)==options
    assert len(rows)==2 and all(x['num_best']==2 and x['step']==1 for x in rows)
    return rows

def score(r,tol):
    if set(r['reason'].split('|'))-{'','max_capacitance'}:return 0.
    if r['max_capacitance_new'] or r['max_capacitance_max_increase']>tol:return 0.
    return r['raw_pct']
def main():
    rows=inspect_ties()
    results={(n,m):decision(n,m) for n in names for m in 'SGWA'}
    for x in rows:
        y=results[x['design'],'A' if x['view']=='hill' else 'G']
        for k in ('trial_ps','reason','retained_pct','cap_tol_001_pct'):
            x[k]=y[k]
    save(here/'tie_paths.csv',rows)
    paired=[]
    for m in ['S','A']:
        for branch in ['CLKBUF_X2','BUF_X1']:
            selected=[];checks=[]
            for n in names:
                dynamic=(n=='dynamic_node_top_wrap')
                alt=(m=='S' and branch=='BUF_X1') or (m=='A' and dynamic and branch=='CLKBUF_X2')
                view=('stop' if m=='S' else 'hill') + ('_alt' if alt else '')
                d=root/n/view
                src=('A' if branch=='BUF_X1' else 'S') if dynamic else m
                assert edits(d)==edits(root/n/('stop' if src=='S' else 'hill'))
                checks.append(len(read(d/'checks.tsv'))-1 if m=='S' else audit_hill(d)[0])
                selected.append(results[n,src])
            paired.append(dict(tied_cell=branch,method=m,checks=sum(checks),
                               edited=sum(r['edits'] for r in selected),
                               reroutes=sum(r['edits']>0 for r in selected),
                               retained_pct=mean(r['retained_pct'] for r in selected),
                               relaxed_pct=mean(r['cap_tol_001_pct'] for r in selected)))
    save(here/'matched_ties.csv',paired)
    report=[]
    for tol in [0.,1e-5,1e-4,1e-3,.01,.1]:
        totals={}
        for m in 'SGWA':
            gains=[score(results[n,m],tol) for n in names]
            if tol in (1e-5,.01):
                assert gains==[results[n,m]['retained_pct' if tol==1e-5 else 'cap_tol_001_pct'] for n in names]
            totals[m]=mean(gains)
        report.append(dict(cap_tolerance_ff=tol,**totals,A_other_tie=totals['G'],
                           A_uniform_mean=(totals['G']+totals['A'])/2,
                           S_minus_W_pp=totals['S']-totals['W'],S_minus_A_pp=totals['S']-totals['A']))
    save(here/'sensitivity.csv',report)
    # Pin audit independent of the aggregation over designs.
    pins=[]
    for (n,m),r in results.items():
        orig=viol(root/n/'ref/drt.max_capacitance')
        new=viol(root/n/r['source']/'drt.max_capacitance')
        for pin in sorted(new):
            if pin in orig and new[pin]>=orig[pin]:continue
            pins.append(dict(design=n,policy=m,pin=pin,base_slack_ff=orig.get(pin,''),trial_slack_ff=new[pin],
                             excess_change_ff=(round(orig[pin]-new[pin],7) if pin in orig else 'new')))
    save(here/'pin_changes.csv',pins)
    print((here/'sensitivity.csv').read_text())
if __name__=='__main__':main()
