"""Baseline clock-net diagnostics. RMST is a reference, not a lower bound."""
import csv, math, statistics
from collections import defaultdict
from analyze import names,root,tree,lines,save,Path
def mst(points):
    # Dense Prim on rectilinear distances, including clock-load cells.
    P=list(points)
    def dist(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])
    v=P.pop()
    total=0
    d=[dist(v,u) for u in P]
    while P:
        i=min(range(len(d)),key=d.__getitem__)
        total+=d.pop(i)
        v=P.pop(i)
        d=[min(x,dist(v,u)) for x,u in zip(d,P)]
    return total
def corr(x,y):
    mx,my=statistics.mean(x),statistics.mean(y)
    denom=(sum((i-mx)**2 for i in x)*sum((j-my)**2 for j in y))**.5
    return sum((i-mx)*(j-my) for i,j in zip(x,y))/denom if denom else 0
def run():
    all_rows=[]; summary=[]
    for name in names:
        d=root/name/'ref'
        if 'DONE' not in lines(d/'drt.log'):continue
        pos=defaultdict(list)
        for r in csv.DictReader(open(d/'pins.tsv'),delimiter='\t'):pos[r['net']].append((float(r['x']),float(r['y'])))
        w={s:{a.split()[1]:float(a.split()[2]) for a in lines(d/(s+'.wl')).splitlines()[1:]} for s in ['grt','drt']}
        tr={s:tree(d/(s+'.tree')) for s in ['cts','grt','drt']}
        outputs={r['output']:i for i,r in tr['cts'].items()}
        assert pos.keys()==outputs.keys()
        leaf={r['net'] for r in csv.DictReader(open(d/'cts.tsv'),delimiter='\t')}
        rows=[]
        for net,buf in outputs.items():
            p=pos[net]; x,y=zip(*p)
            assert len(p)==int(tr['cts'][buf]['loads'])+1
            M=mst(p)
            par=tr['cts'][buf]['input']
            if par not in outputs or M==0:continue
            delays={s:float(t[buf]['ps'])-float(t[outputs[par]]['ps']) for s,t in tr.items()}
            wl_g,wl_d=w['grt'][net],w['drt'][net]
            rows.append(dict(design=name,net=net,driver=buf,leaf=int(net in leaf),fanout=len(p)-1,
                  hpwl=max(x)-min(x)+max(y)-min(y),rmst=M,grt_um=wl_g,drt_um=wl_d,
                  grt_rmst=wl_g/M,drt_rmst=wl_d/M,cts_ps=delays['cts'],grt_ps=delays['grt'],drt_ps=delays['drt']))
        all_rows+=rows
        for k,group in [('leaf',[r for r in rows if r['leaf']]),('internal',[r for r in rows if not r['leaf']])]:
            if not group:continue
            dlen=[r['drt_um']-r['rmst'] for r in group]
            derr=[r['drt_ps']-r['cts_ps'] for r in group]
            dg=[r['grt_ps']-r['cts_ps'] for r in group]
            summary.append(dict(design=name,subset=k,n=len(group),mean_wl_ratio=statistics.mean(r['drt_rmst'] for r in group),
                  r_length_error=corr(dlen,derr),r_delay_change=corr(dg,derr),
                  mae_p=statistics.mean(map(abs,derr)),mae_g=statistics.mean(abs(a-b) for a,b in zip(derr,dg))))
    save(Path('tables/branches.csv'),all_rows)
    save(Path('tables/branch_summary.csv'),summary)
    print(len(all_rows),'branches')
if __name__=='__main__':run()
