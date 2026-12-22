"""Budgeted minimax leaf sizing. No detailed-route input is visible to the selector."""
import csv, sys, math, time
from pathlib import Path
CELLS={'orig':'CLKBUF_X3','weak':'CLKBUF_X2','weakest':'CLKBUF_X1','buf1':'BUF_X1','buf2':'BUF_X2'}
VIEWS={'place':['cts'],'global':['grt'],'joint':['cts','grt']}
def read(f):
    with open(f) as h:
        data={r['net']:r for r in csv.DictReader(h,delimiter='\t')}
    assert data
    return data
def score_view(path,stage):
    tabs={key:read(path/f'{stage}.{key}') for key in CELLS}
    base=tabs['orig']
    assert all(t.keys()==base.keys() for t in tabs.values())
    mx=max(float(v['hi_ps']) for v in base.values())
    mn=min(float(v['lo_ps']) for v in base.values())
    radius=(mx-mn)*.5
    center=mn+radius
    assert radius>0
    cost={}
    for n,row in base.items():
        for k,tab in tabs.items():
            v=tab[n]
            assert row['buf']==v['buf'] and row['n']==v['n']
            # Remove common-path changes induced by probing all leaves at once.
            correction=float(row['in_ps'])-float(v['in_ps'])
            l=float(v['lo_ps'])+correction
            u=float(v['hi_ps'])+correction
            cost[n,k]=max(center-l,u-center)/radius
    return base,cost,radius
def select(data,views,budget=.20):
    nominal=data[views[0]][0]
    assert all(data[v][0].keys()==nominal.keys() for v in views)
    # Require 0.5 ps reduction in worst normalized radius, scaled by the
    # smallest half-range. Very small trees may legitimately receive no edit.
    margin=.5/min(data[v][2] for v in views)
    options=[]
    for n,r in nominal.items():
        scores={k:max(data[v][1][n,k] for v in views) for k in CELLS}
        b=min(CELLS,key=scores.get)
        if scores['orig']-scores[b]<margin: b='orig'
        options.append((scores['orig'],n,r['buf'],b,scores[b]))
    options.sort(key=lambda row:(-row[0],row[1]))
    cap=math.floor(len(nominal)*budget)
    selected=set(row[1] for row in [r for r in options if r[3]!='orig'][:cap])
    achieved=max(r[4] if r[1] in selected else r[0] for r in options)
    # Exact lower bound under a unit edit cost and the local eligibility rule.
    bound=max(max(r[4] for r in options),options[cap][0] if cap<len(options) else 0)
    assert abs(achieved-bound)<1e-10
    return options,selected,achieved
def run(name):
    start=time.monotonic()
    root=Path('runs')/name
    data={s:score_view(root/'ref',s) for s in ('cts','grt')}
    for mode,views in VIEWS.items():
        out=root/mode
        out.mkdir(exist_ok=True)
        options,sel,bound=select(data,views)
        with (out/'edit.tcl').open('w') as h,(out/'selection.csv').open('w') as g:
            w=csv.writer(g)
            w.writerow(['net','buffer','r0','candidate','r_best','edit'])
            for initial,n,buf,choice,cost in options:
                w.writerow([n,buf,initial,CELLS[choice],cost,int(n in sel)])
                if n in sel: print('replace_cell {%s} %s'%(buf,CELLS[choice]),file=h)
        print(name,mode,len(sel),len(options),round(bound,4))
    (root/'ref'/'select_ms').write_text(str(round(1000*(time.monotonic()-start),2)))
if __name__=='__main__':
    for name in sys.argv[1:]:run(name)
