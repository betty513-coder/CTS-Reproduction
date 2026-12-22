"""Only Dynamic Node ties for best feasible score. Re-evaluate the second branch."""
from hill import run
from pathlib import Path
name='dynamic_node_top_wrap'
run(name,seed=1,view='hill_alt')
d=Path('runs')/name
assert (d/'hill_alt/edit.tcl').read_bytes()==(d/'guard/edit.tcl').read_bytes()
