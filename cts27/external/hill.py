"""Run the upstream AIMA hill-climbing implementation against a live OpenROAD oracle."""
from pathlib import Path
import os,random,subprocess,sys
os.chdir(Path(__file__).resolve().parents[1])
from aima.search import Problem,hill_climbing
class Clock(Problem):
    def __init__(self,p,log):
        self.p,self.log=p,log
        self.moves=[]
        self.history=()
        root=self.read_to('ROOT')
        super().__init__(((),float(root[1])))
    def read_to(self,tag):
        for line in self.p.stdout:
            self.log.write(line)
            if line.startswith('MOVE '):
                _,b,c,j=line.split()
                self.moves.append((b,c,float(j)))
            if line.startswith(tag+' '):return line.split()
        raise RuntimeError('OpenROAD ended before '+tag)
    def actions(self,state):
        hist,j=state
        if hist:
            assert self.history==hist[:-1]
            idx=self.moves.index(hist[-1])
            self.log.write(f'PICK {idx}\n')
            print(idx,file=self.p.stdin,flush=True)
            self.history=hist
        self.moves=[]
        if len(hist)<12:
            msg=self.read_to('CHOOSE')
            assert int(msg[1])==len(hist)+1
            if not self.moves:print('end',file=self.p.stdin,flush=True)
        return self.moves
    def result(self,state,action):
        return (state[0]+(action,),action[2])
    def value(self,state):
        return -state[1]
def run(n,seed=2027,view="hill"):
    random.seed(seed)
    d=Path('runs')/n/view
    d.mkdir(exist_ok=True)
    with (d/'search.log').open('w',buffering=1) as log, subprocess.Popen(
        ['v2/or','env','CASE='+n,'VIEW='+view,'openroad','-no_init','-threads','1','-exit','external/neighbors.tcl'],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True) as p:
        clock=Clock(p,log)
        best=hill_climbing(clock)
        ans=clock.read_to('ANSWER')
        assert abs(best[1]-float(ans[1]))<.005 and best[0]==clock.history
        log.write(p.stdout.read())
        if p.wait():raise RuntimeError(n)
    edits=(d/'edit.tcl').read_bytes()
    assert len(edits.splitlines())==len(best[0])
    print(n,len(best[0]),'same as G' if edits==(d.parent/'guard/edit.tcl').read_bytes() else 'different from G',flush=True)
if __name__=='__main__':
    for n in sys.argv[1:] or Path('tasklist').read_text().split():run(n)
