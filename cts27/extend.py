from analyze import *
import sys
# Extra fully routed control. The same command list shares one physical result.
def generate(preview=False):
    table=Path('tables')
    rows=list(csv.DictReader(open(table/'stages.csv')))
    base={r['design']:r for r in rows if r['method']=='ref' and r['stage']=='drt'}
    more=[];main=[]
    for name in names:
        opts={v:next(r for r in rows if r['method']==v and r['design']==name and r['stage']=='drt') for v in methods}
        if preview:
            o=next(k for k in csv.DictReader(open(table/'replay.csv')) if k['design']==name and k['method']=='leafopt')
            l=o
        else:
            g,l=[stage_row(name,'leafopt',s) for s in ('grt','drt')]
            assert g and l,name
            more.extend([g,l])
            for s in ('grt','drt'):
                original=tab(root/name/'ref/cts.tsv','pin')
                test=tab(phys(name,'leafopt')/(s+'.tsv'),'pin')
                assert original.keys()==test.keys() and all(original[i][k]==test[i][k] for i in test for k in ('net','x','y'))
        b,p,r=[opts[v] for v in methods]
        def quality(z):
            # Retrospective policy. Hard gate against worsening negative slack,
            # violation counts or route markers. Each comparison uses raw reports.
            tests=['setup_ws','hold_ws','setup_tns','hold_tns']
            fails=[k for k in tests if min(0,float(z[k]))<min(0,float(b[k]))]
            fails.extend([k for k in ('max_slew_rows','max_capacitance_rows','drc') if float(z[k])>float(b[k])])
            return '|'.join(fails)
        vals=[float(z['skew']) for z in [b,l,p,r]]
        fail=quality(r)
        main.append(dict(design=name,sinks=b['sinks'],buffers=b['buffers'],B=vals[0],L=vals[1],P=vals[2],R=vals[3],
            L_edits=l['edits'],P_edits=p['edits'],R_edits=r['edits'],
            R_vs_B=gain(vals[0],vals[3]),R_vs_P=gain(vals[2],vals[3]),R_vs_L=gain(vals[1],vals[3]),
            P_vs_B=gain(vals[0],vals[2]),L_vs_B=gain(vals[0],vals[1]),guard_failed=fail,guard_gain=0 if fail else gain(vals[0],vals[3])))
    if not preview:
        save(table/'all_stages.csv',rows+more);save(table/'comparison.csv',main)
        print('Detailed route checks',len({str(phys(n,m)) for n in names for m in methods+['leafopt']}),'unique designs or variants')
    return main
if __name__=='__main__':
    generate()
