"""Reconstruct a stop-on-first-failure control using measured R prefixes."""
from results import *
def run():
    selected=list(csv.DictReader(open(tbl/'selected.csv')))
    rows=[]
    for n in names:
        traj=[q for q in prefix(n) if q['method']=='routeopt']
        edit=lines(root/n/'routeopt/edit.tcl').splitlines(keepends=True)
        assert len(traj)==len(edit)
        first=next((i for i,q in enumerate(traj) if q['decision']!='pass'),len(edit))
        keep=''.join(edit[:first])
        # Only reuse a database for an exact match. No interpolated route.
        if keep:
            assert keep==''.join(edit),n
            physical=phys(n,'routeopt')
        else:
            physical=root/n/'ref'
        trace=records(root/n/'guard/checks.tsv')[1:]
        for a,b in zip(traj[:first+1],trace):
            assert (a['buf'],a['cell'])==(b['buf'],b['cell'])
            assert (a['decision']=='pass')==(b['decision']=='accept')
        assert len(trace)>=min(len(edit),first+1)
        g=next(q for q in selected if q['method']=='G' and q['design']==n)
        assert keep==lines(Path('v2/selected/G')/n/'edit.tcl')
        assert g['source']==physical.name
        measured=root/n/'stop'
        assert 'SEARCH_MS' in lines(measured/'search.log')
        assert (measured/'edit.tcl').read_text()==keep
        assert len(records(measured/'checks.tsv'))-1==min(len(edit),first+1)
        target=Path('v2/selected/S')/n
        target.mkdir(parents=True,exist_ok=True)
        (target/'edit.tcl').write_text(keep)
        rows.append(dict(design=n,checked=min(len(edit),first+1),edits=first,source=physical.name,
                         stop_reason=traj[first]['decision'] if first<len(edit) else 'end_of_search',
                         search_cpu=cpu(measured/'search.time'),base_ps=g['base_ps'],skew_ps=g['skew_ps'],gain_pct=g['gain_pct']))
    save(tbl/'stop_first.csv',rows)
    print('S matches all eight final G outcomes, checks',sum(r['checked'] for r in rows),'edits',sum(r['edits'] for r in rows))
if __name__=='__main__':run()
