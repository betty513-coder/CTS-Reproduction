"""Create auditable stage, sink and paired result tables. All time unless noted in ps."""
from pathlib import Path
import argparse,csv,re,statistics,math
root=Path('runs')
names=Path('tasklist').read_text().split()
labels=dict(zip(names,['S38584','Dynamic','FIFO','Divider','GCD','AES','Ibex','Salsa20']))
methods=['ref','placeopt','routeopt']
def lines(path):
    return path.read_text(errors='replace') if path.exists() else ''
def save(path,rows):
    if not rows:return
    with open(path,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def tab(path,idx):
    with open(path) as f: a=list(csv.DictReader(f,delimiter='\t'))
    d={r[idx]:r for r in a}
    assert len(d)==len(a)>0,path
    return d
def metric(t):
    def val(s):return 1000*float(re.search(s+r' +([-0-9.]+)',t,re.M)[1])
    lat=re.findall(r'^([0-9.]+) +([0-9.]+) latency$',t,re.M)
    assert len(lat)==2
    lo,hi,flo,fhi=[float(a)*1000 for row in lat for a in row]
    res=dict(skew=hi-lo,min_ps=lo,max_ps=hi,fall_skew=fhi-flo,fall_max=fhi)
    for m in ('setup','hold'):
        k='max' if m=='setup' else 'min'
        res[m+'_ws']=val('^worst slack '+k)
        res[m+'_tns']=val('^tns '+k)
    return res
def arrival(path):
    a=tab(path,'pin')
    return {i:float(x['ps']) for i,x in a.items()}
def tree(path):
    return tab(path,'buf')
def phys(n,m):
    d=root/n/m
    if (d/'reuse').exists():return root/n/lines(d/'reuse').strip()
    return d
def stage_row(n,m,s):
    d=phys(n,m)
    t=lines(d/(s+'.log'))
    if 'DONE' not in t:return None
    r=dict(design=n,method=m,stage=s,source=d.name)
    r.update(metric(t))
    for k in ('setup','hold'):
        r[k+'_pair_signed']=1000*float(re.search(r'^([-0-9.]+) '+k+' skew$',t,re.M)[1])
    for k in ('max_slew','max_capacitance','min_delay','max_delay'):
        data=lines(d/(s+'.'+k))
        if 'delay' in k:r[k+'_rows']=len(re.findall(r'^core\s+-[0-9.]+',data,re.M))
        else:
            violations=[v for v in data.splitlines() if 'VIOLATED' in v]
            r[k+'_rows']=len(violations)
            r[k+'_clkbuf_rows']=sum('clkbuf_' in v for v in violations)
    a=arrival(d/(s+'.tsv'))
    r['sinks']=len(a)
    assert abs(min(a.values())-r['min_ps'])<.002 and abs(max(a.values())-r['max_ps'])<.002,(n,m,s)
    b=tree(d/(s+'.tree'))
    r['buffers']=len(b)
    assert r['buffers']==int(re.search(r'Created (\d+) clock buffers',lines(root/n/'place.log'))[1]),(n,m,s,len(b))
    r['max_fanout']=max(int(v['loads']) for v in b.values())
    base=tree(root/n/'ref/cts.tree')
    assert set(b)==set(base)
    for i in base:
        for key in ['x','y','input','output','loads']:assert base[i][key]==b[i][key],(n,m,s,i,key)
    changes={i:z['cell'] for i,z in b.items() if z['cell']!=base[i]['cell']}
    r['edits']=len(changes)
    if m!='ref':
        expected={l.split()[1]:l.split()[2] for l in lines(root/n/m/'edit.tcl').splitlines()}
        assert changes==expected,(n,m,s)
    r['clock_mw']=1000*float(re.search(r'^Clock\s+\d.+$',t,re.M)[0].split()[4])
    r['power_warning']=int('STA-2402' in t)
    r['wire_um']=''
    r['drc']=''
    r['rcx_nets']=''
    r['routing_s']=''
    r['global_s']=''
    if s!='cts':
        wl={z.split()[1]:float(z.split()[2]) for z in lines(d/(s+'.wl')).splitlines() if z.startswith(s+':')}
        assert set(wl)=={v[k] for v in b.values() for k in ('input','output')},(n,m,s,len(wl))
        r['wire_um']=sum(wl.values())
        log=lines(d/'route.log')
        r['global_s']=int(re.search(r'^GRT_MS (\d+)',log,re.M)[1])/1000
        if s=='drt':
            r['drc']=int(re.findall(r'Number of violations = (\d+)',log)[-1])
            r['rcx_nets']=int(re.search(r'Extract (\d+) nets,',log)[1])
            ann=lines(d/'drt.annotation')
            assert 'Found 0 partially unannotated' in ann and not re.search(r'^\s*(clkbuf_|clk$|CK$|clk_i$)',ann,re.M),(n,m,ann[:70])
            r['routing_s']=int(re.search(r'^RCX_MS (\d+)',log,re.M)[1])/1000
            assert (d/'drc.rpt').exists() and (r['drc']==0)==((d/'drc.rpt').stat().st_size==0)
    return r
def gain(x,y):return 100*(1-y/x)
def centered(a):
    mu=statistics.mean(a.values())
    return {k:v-mu for k,v in a.items()}
def process(strict=False):
    tables=Path('tables')
    tables.mkdir(exist_ok=True)
    rows=[]; main=[]; sinks=[]; mot=[]; internal=[]
    for n in names:
        key={}
        if not (root/n/'ref/cts.tree').exists():continue
        for m in methods:
            for s in (['cts','grt','drt'] if m=='ref' else ['grt','drt']):
                v=stage_row(n,m,s)
                if v:rows.append(v);key[m,s]=v
            if m!='ref' and 'SEARCH_MS' in lines(root/n/m/'search.log'):
                trace=list(tab(root/n/m/'search.tsv','step').values())
                log=lines(root/n/m/'search.log')
                initial,final=trace[0],trace[-1]
                nets={r['net'] for r in tab(root/n/'ref/cts.tsv','pin').values()}
                leaves={i for i,x in tree(root/n/'ref/cts.tree').items() if x['output'] in nets}
                w=dict(design=n,method=m,est_start=float(initial['rise_ps']),est_after=float(final['rise_ps']),edits=len(trace)-1,
                       non_leaf=sum(x['buf'] not in leaves for x in trace[1:]),
                       probes=int(re.search(r'probes (\d+)',log)[1]),search_s=int(re.search(r'SEARCH_MS (\d+)',log)[1])/1000)
                anchor=key.get(('ref','grt' if m=='routeopt' else 'cts'))
                if anchor:assert abs(anchor['skew']-w['est_start'])<.01,(n,m,anchor['skew'],w)
                internal.append(w)
        if all(('ref',s) in key for s in ('cts','grt','drt')):
            a,g,b=[arrival(root/n/'ref'/(s+'.tsv')) for s in ('cts','grt','drt')]
            assert a.keys()==b.keys()==g.keys()
            ac,gc,bc=map(centered,[a,g,b])
            mot.append(dict(design=n,sinks=len(a),cts=key['ref','cts']['skew'],grt=key['ref','grt']['skew'],drt=key['ref','drt']['skew'],
               cts_mae=statistics.mean(abs(ac[i]-bc[i]) for i in b),grt_mae=statistics.mean(abs(gc[i]-bc[i]) for i in b),
               cts_mean_shift=statistics.mean(b[i]-a[i] for i in b),grt_mean_shift=statistics.mean(b[i]-g[i] for i in b)))
            for i in b:sinks.append(dict(design=n,sink=i,cts=a[i],grt=g[i],drt=b[i],err_cts=ac[i]-bc[i],err_grt=gc[i]-bc[i]))
        if all((m,'drt') in key for m in methods):
            b,p,o=[key[m,'drt'] for m in methods]
            main.append(dict(design=n,sinks=b['sinks'],ref=b['skew'],place=p['skew'],route=o['skew'],gain_pct=gain(b['skew'],o['skew']),
                vs_place_pct=gain(p['skew'],o['skew']),edits=o['edits'],buffers=o['buffers'],latency_delta=o['max_ps']-b['max_ps'],
                pair_delta=abs(o['setup_pair_signed'])-abs(b['setup_pair_signed']),setup_ws_delta=o['setup_ws']-b['setup_ws'],
                hold_ws_delta=o['hold_ws']-b['hold_ws'],wl_change_pct=-gain(b['wire_um'],o['wire_um']),power_change_pct=-gain(b['clock_mw'],o['clock_mw']),
                drc=o['drc'],slew_delta=o['max_slew_rows']-b['max_slew_rows'],cap_delta=o['max_capacitance_rows']-b['max_capacitance_rows']))
    for filename,data in [('stages',rows),('paired',main),('motivation',mot),('sinks',sinks),('search',internal)]:
        save(tables/(filename+'.csv'),data)
    print(len(rows),'stage rows,',len(sinks),'matched sinks,',len(main),'paired designs')
    if strict:assert len(rows)==7*len(names) and len(main)==len(names)==len(mot) and len(internal)==2*len(names)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--strict',action='store_true')
    process(p.parse_args().strict)
