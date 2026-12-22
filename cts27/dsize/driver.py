"""Restricted single-buffer Gumbel sizing, full timing from an OpenROAD subprocess."""
import math,random,csv,subprocess,sys,os
from pathlib import Path
from collections import defaultdict
from decimal import Decimal
os.chdir(Path(__file__).resolve().parents[1])
def tm(a,b):
    return -Decimal('0.1')*min(0,Decimal(a))-Decimal('0.001')*Decimal(b)
def parse(s):
    return [(p[2],p[3],float(p[4]),tm(p[5],p[6])) for p in s if len(p)==7]
def solve(cur,moves,rng):
    groups=defaultdict(list)
    for i,r in enumerate(moves):groups[r[0]].append(i)
    sampled={-1}
    visits=[0]*(len(moves)+1)
    for ids in groups.values():
        ids=[-1]+ids
        costs=[float(cur[3] if i<0 else moves[i][3]) for i in ids]
        logits=[2.]+[1.]*(len(ids)-1)
        temp=3000.
        for t in range(256):
            z=[(a-math.log(-math.log(max(rng.random(),1e-300))))/temp for a in logits]
            q=[math.exp(a-max(z)) for a in z]
            p=[a/sum(q) for a in q]
            j=ids[max(range(len(ids)),key=p.__getitem__)]
            sampled.add(j);visits[j]+=1
            if min(costs)!=max(costs):
                mean=math.fsum(pi*ci for pi,ci in zip(p,costs))
                grad=[pi*(ci-mean)/temp for pi,ci in zip(p,costs)]
                scale=max(abs(x) for x in grad)
                if scale:logits=[a-0.1*g/scale for a,g in zip(logits,grad)]
            temp*=.98
    def key(i):
        r=cur if i<0 else moves[i]
        return r[3],r[2],i
    pick=min(sampled,key=key)
    return pick,visits
def run(n):
    d=Path('runs')/n/'dsize';d.mkdir(exist_ok=True)
    rng=random.Random(2027)
    with (d/'search.log').open('w',buffering=1) as log,subprocess.Popen(['v2/or','env','CASE='+n,'VIEW=dsize','openroad','-no_init','-threads','1','-exit','dsize/neighbors.tcl'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True) as tool:
        tests=[]; moves=[]
        for line in tool.stdout:
            log.write(line);z=line.split()
            if line.startswith('ROOT '):cur=('-','-',float(z[1]),tm(z[2],z[3]))
            if line.startswith('TEST '):tests.append(z)
            if line.startswith('MOVE '):moves.append(z[1:3])
            if line.startswith('CHOOSE '):
                options=parse(tests)
                assert [list(x[:2]) for x in options]==moves
                k,visits=solve(cur,options,rng)
                log.write('DECIDE '+str(k)+' '+' '.join(map(str,visits))+'\n')
                if k!=-1:cur=options[k]
                print(k if k!=-1 else 'end',file=tool.stdin,flush=True)
                tests=[];moves=[]
        if tool.wait():raise RuntimeError(n)
    assert 'ANSWER ' in (d/'search.log').read_text()
    text=(d/'edit.tcl').read_bytes()
    for tag in ['guard','slack','hill','routeopt','placeopt','leafopt','pair','ref']:
        p=d.parent/tag
        if not text and tag=='ref' or text and (p/'edit.tcl').is_file() and text==(p/'edit.tcl').read_bytes():
            if (p/'reuse').exists():tag=(p/'reuse').read_text().strip()
            (d/'reuse').write_text(tag+'\n');break
    else:tag='NEW'
    print(n,len(text.splitlines()),tag,flush=True)
if __name__=='__main__':
    for n in sys.argv[1:] or Path('tasklist').read_text().split(): run(n)
