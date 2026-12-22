import re, time
from pathlib import Path
print(time.ctime())
print('Design           ref   routeopt   placeopt    leafopt')
for n in Path("tasklist").read_text().split():
    out=[n[:9].ljust(9)]
    for m in ['ref','routeopt','placeopt','leafopt']:
        p=Path('runs')/n/m
        tag='-'
        if (p/'search.log').exists():tag='search'
        if (p/'route.log').exists():
            t=(p/'route.log').read_text()
            phase=re.findall(r'Start (\d+)\w+ optimization',t)
            perc=re.findall(r'Completing (\d+)%',t)
            vio=re.findall(r'Number of violations = (\d+)',t)
            tag=('i'+phase[-1]+'-'+perc[-1]+'%' if perc and phase else 'pin')
            if 'RCX_MS' in t:tag='DRC'+(vio[-1] if vio else '?')
            if 'while executing' in t:tag='err'
            if (p/'drt.log').exists() and 'DONE' in (p/'drt.log').read_text():tag+='+'
        if (p/'reuse').exists():tag='reuse'
        out.append(tag.rjust(10))
    print(*out)
