"""Run the original early stopping search with only equal-score priority reversed."""
from pathlib import Path
import subprocess,os
os.chdir(Path(__file__).resolve().parents[1])
script=Path('v2/guard.tcl').read_text()
for prev,new in [
    ('[lsort -real -index 0 $options]','[lsort -real -index 0 [lreverse $options]]'),
    ('if {$view eq "stop"} {break}','if {$view eq "stop_alt"} {break}')]:
    assert script.count(prev)==1
    script=script.replace(prev,new)
Path('external/stop_alt.tcl').write_text(script)
for n in Path('tasklist').read_text().split():
    base=Path('runs')/n
    out=base/'stop_alt'
    out.mkdir(exist_ok=True)
    with (out/'search.log').open('w') as log:
        subprocess.run(['v2/or','env','CASE='+n,'VIEW=stop_alt','openroad','-no_init','-threads','1','-exit','external/stop_alt.tcl'], stdout=log,stderr=subprocess.STDOUT,check=True)
    cmp='hill' if n=='dynamic_node_top_wrap' else 'stop'
    same=(out/'edit.tcl').read_bytes()==(base/cmp/'edit.tcl').read_bytes()
    print(n,cmp,same,flush=True)
    if not same: raise ValueError(f'New solution on {n}, requires separate route')
