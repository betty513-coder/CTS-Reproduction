"""Write tables for the measured suite into the article source."""
from pathlib import Path
import csv,statistics
def rows(f):
    return list(csv.DictReader(open(f)))
def table(header,fmt,content):
    return (r'\begin{table}[!t]\centering\caption{'+header+r'}\small\setlength{\tabcolsep}{1.75pt}\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}'+fmt+r'}\toprule'+'\n'+
            '\n'.join(' & '.join(r)+r' \\' if isinstance(r,list) else r for r in content)+'\n'+r'\bottomrule\end{tabular*}\end{table}')
def fmt(x):return f'{float(x):.2f}'
def sign(x):return f'{float(x):+.2f}' if abs(float(x))>=.005 else '0.00'
def create():
    old={x['design']:x for x in rows('tables/comparison.csv')}
    stop={x['design']:x for x in rows('v2/tables/stop_first.csv')}
    new=sorted(rows('v2/tables/comparison.csv'),key=lambda r:int(r['sinks']))
    delta=rows('v2/tables/delta.csv')
    labels=['GCD','Divider','FIFO','AES','S38584','Dynamic','Salsa20','Ibex']
    assert len(new)==8
    body=[['Design',*'BLPRSGH'],r'\midrule']
    data=[]
    for name,r in zip(labels,new):
        row=old[r['design']].copy()
        assert float(row['B'])==float(r['B']) and float(row['R'])==float(r['R'])
        row.update(r)
        row['S']=stop[r['design']]['skew_ps']
        data.append(row)
        body.append([name]+[fmt(row[k]) for k in 'BLPRSGH'])
    body.extend([r'\midrule',['Mean']+[fmt(statistics.mean(float(r[k]) for r in data)) for k in 'BLPRSGH']])
    t1=table('Extracted rising-edge skew by search policy (ps)','lrrrrrrr',body)
    body=[['Design','Policy','Edits','WS','TNS','New','Worse'],r'\midrule']
    for name,m in [('GCD','R'),('Ibex','R'),('Ibex','G'),('Salsa20','R'),('Salsa20','H')]:
        r=next(x for x in delta if x['design']==new[labels.index(name)]['design'] and x['method']==m)
        body.append([name,m,r['edits'],sign(r['setup_ws_delta']),sign(r['setup_tns_delta']),r['max_capacitance_new'],r['max_capacitance_worse']])
    t2=table('Setup and capacitance changes on affected designs','llrrrrr',body)
    note='WS and TNS are changes in worst setup slack and total negative slack relative to B, both in ps. New counts added maximum-capacitance violations. Worse counts initially violating pins whose reported excess grows.'
    return t1,t2+'\n'+note
if __name__=='__main__':
    t1,t2=create()
    text=Path('v2/paper/study.tex').read_text()
    Path('v2/paper/manuscript.tex').write_text(text.replace('%%TABLE%%',t1).replace('%%TIMINGS%%',t2))
