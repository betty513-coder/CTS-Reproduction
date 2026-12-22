"""Generate publication figures and tables directly from the archived reports."""
import csv, math, os, statistics as stat
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
os.chdir(Path(__file__).resolve().parent)
for k,s in [('N','Regular'),('B','Bold'),('I','Italic')]:
    pdfmetrics.registerFont(TTFont(k,'/usr/share/fonts/truetype/liberation/LiberationSerif-'+s+'.ttf'))
def rows(p):
    with open(p) as f:return list(csv.DictReader(f,delimiter='\t' if p.endswith(('.tsv','.tree')) else ','))
names=['gcd','snitch_serial_divider','fifo_v3','aes_cipher_top','s38584','dynamic_node_top_wrap','salsa20','ibex_core']
labels=['GCD','Divider','FIFO','AES','S38584','Dynamic','Salsa20','Ibex']
pol={a['policy']:a for a in rows('policies.csv')}
trial={(a['design'],a['policy']):a for a in rows('per_design.csv')}
delta={(a['design'],a['method']):a for a in rows('../v2/tables/delta.csv')}
ink='#152F45';blue='#12618B';rust='#B74316';teal='#006E69';slate='#475F70';pale='#CAD7DF';white='#FFFFFF'
def page(fn,h,w=250):
    global c,H
    c=Canvas(fn+'.pdf',pagesize=(w,h),initialFontName='N',invariant=1)
    H=h
    c.setTitle(fn); c.setAuthor('')
def t(x,y,s,sz=9,col=ink,ft='N',a='c'):
    c.setFillColor(HexColor(col));c.setFont(ft,sz)
    {'l':c.drawString,'c':c.drawCentredString,'r':c.drawRightString}[a](x,H-y,str(s))
def line(x,y,u,v,col=slate,w=.65):
    c.setLineWidth(w);c.setStrokeColor(HexColor(col));c.line(x,H-y,u,H-v)
def box(x,y,w,h,fc,sc=None,lw=.65):
    c.setFillColor(HexColor(fc));c.setLineWidth(lw)
    if sc:c.setStrokeColor(HexColor(sc))
    c.rect(x,H-y-h,w,h,fill=1,stroke=int(bool(sc)))
def point(x,y,r,col,edge=None,sq=False):
    c.setFillColor(HexColor(col))
    if edge:c.setStrokeColor(HexColor(edge));c.setLineWidth(.45)
    if sq:c.rect(x-r,H-y-r,2*r,2*r,fill=1,stroke=int(bool(edge)))
    else:c.circle(x,H-y,r,stroke=int(bool(edge)),fill=1)
def arr(coords,col=slate):
    for a,b in zip(coords,coords[1:]):line(*a,*b,col,.85)
    (u,v),(x,y)=coords[-2:]
    ang=math.atan2(v-y,u-x)
    p=c.beginPath();p.moveTo(x,H-y)
    for h in [-.43,.43]:p.lineTo(x+4.9*math.cos(ang+h),H-y-4.9*math.sin(ang+h))
    p.close();c.setFillColor(HexColor(col));c.drawPath(p,stroke=0,fill=1)
def overview():
    page('overview',102)
    for x,s in [(30,'Search'),(116,'Rerouted designs'),(186,'Raw'),(228,'Retained')]:t(x,9,s,9,ink,'B')
    line(0,14,249,14)
    for i,(m,label) in enumerate([('R','Clock only'),('H','Pair'),('G','Continue'),('S','Stop')]):
        a=pol[m];n=int(a['reroutes']);r=int(a['rollback']);y=24+16*i
        assert n-r==4
        t(1,y+3,label+' ('+m+')',9,ink,'B' if m=='S' else 'N','l')
        for j in range(n):
            x=62+12*j; good=j<4
            box(x,y-5,10,10,teal if good else '#FBE7DC',teal if good else rust)
            if not good:
                line(x+2,y-3,x+8,y+3,rust,1);line(x+2,y+3,x+8,y-3,rust,1)
        t(154,y+3,n,9,ink,'B')
        for x,key in [(186,'raw_pct'),(228,'retained_pct')]:
            t(x,y+3,'%.2f%%'%float(a[key]),9,teal if key=='retained_pct' else ink,'B' if m=='S' else 'N')
    line(0,82,249,82)
    box(57,89,8,8,teal);t(70,96,'Kept',8.7,ink,'N','l')
    box(118,89,8,8,'#FBE7DC',rust);line(119.5,90.5,124.5,95.5,rust);line(119.5,95.5,124.5,90.5,rust)
    t(131,96,'Reverted',8.7,ink,'N','l')
    c.save()
def flow():
    page('flow',151)
    t(2,9,'A   Search with fixed parasitics',9,blue,'B','l')
    for x,w,s1,s2 in [(2,66,'Trace paths','Early + late'),(83,76,'Rank trials','Clock score'),(174,74,'Check best','STA + pin limits')]:
        box(x,16,w,28,'#EFF6FA',blue)
        t(x+w/2,27,s1,8.8,ink,'B');t(x+w/2,38,s2,8.4)
    arr([(68,30),(82,30)]);arr([(159,30),(173,30)])
    arr([(188,44),(188,58),(35,58),(35,45)],teal)
    box(58,50,116,14,white);t(116,60,'Commit on pass and repeat',8.7,teal,'B')
    arr([(232,44),(232,76),(197,76)],rust)
    t(193,79,'On failure, keep earlier edits and stop',8.7,rust,'B','r')
    line(0,87,249,87,pale)
    t(2,99,'B   Verify each nonempty edit list',9,teal,'B','l')
    for x,w,s1,s2 in [(2,68,'Reroute','Global + detailed'),(84,75,'Extract RC','Read back SPEF'),(173,75,'Compare','Routed baseline')]:
        box(x,105,w,28,'#E9F5F2',teal)
        t(x+w/2,116,s1,8.8,ink,'B');t(x+w/2,127,s2,8.3)
    arr([(70,119),(83,119)]);arr([(159,119),(172,119)])
    arr([(210,133),(210,145),(190,145)])
    t(185,148,'Accept all edits or restore the baseline',8.7,ink,'B','r')
    c.save()
def aes():
    a='../runs/aes_cipher_top/'
    def pins(m):return {r['pin']:r for r in rows(a+m+'/drt.tsv')}
    B,S=pins('ref'),pins('routeopt')
    assert len(S)==530 and B.keys()==S.keys() and all((B[i]['x'],B[i]['y'])==(S[i]['x'],S[i]['y']) for i in B)
    drivers={r['buf']:r for r in rows(a+'ref/drt.tree')}
    edits=[s.split()[1] for s in open(a+'routeopt/edit.tcl') if s.startswith('replace_cell')]
    assert len(edits)==6 and trial['aes_cipher_top','S']['source']=='routeopt'
    fields=[[float(r[k]) for r in list(B.values())+[drivers[e] for e in edits]] for k in ['x','y']]
    scale=107/max(max(z)-min(z) for z in fields)
    mx,my=[(min(z)+max(z))/2 for z in fields]
    colors=['#304583','#167DB3','#4EB9B3','#E2B355','#C35525','#81244C']
    page('aes',174)
    for j,(meta,title) in enumerate([(B,'(a)  Baseline'),(S,'(b)  Stop')]):
        x0=3+j*131
        def xy(p):return x0+56+(float(p['x'])-mx)*scale,72-(float(p['y'])-my)*scale
        t(x0+56,9,title,9.2,ink,'B')
        box(x0,16,112,112,'#F8FAFB',pale)
        for p in meta.values():
            z=float(p['ps'])
            assert 180<=z<210
            point(*xy(p),1.52,colors[int((z-180)//5)],white)
        if j:
            for e in edits:
                x,y=xy(drivers[e])
                for u,col in [(2.7,white),(2,ink)]:
                    line(x-u,y-u,x+u,y+u,col,2 if u>2 else 1.35);line(x-u,y+u,x+u,y-u,col,2 if u>2 else 1.35)
        z=[float(p['ps']) for p in meta.values()]
        t(x0+56,139,'%.2f to %.2f ps'%(min(z),max(z)),8.7)
    t(1,161,'Arrival (ps)',8.7,ink,'B','l')
    for j in range(7):
        if j<6:box(58+30*j,150,30,10,colors[j])
        t(58+30*j,171,180+5*j,8.3)
    c.save()
def endpoint():
    folder=Path('../runs/salsa20/prefix')
    def read(m):
        return {x.split()[0]:float(x.split()[-2])*1000 for x in open(folder/(m+'.max.end')) if 'VIOLATED' in x}
    a,b=read('ref'),read('pair')
    assert len(a)==281 and a.keys()==b.keys()
    D=sorted(b[i]-a[i] for i in a)
    assert abs(sum(D)-float(delta['salsa20','H']['setup_tns_delta']))<.01
    assert sum(x<-.001 for x in D)==131 and sum(x>.001 for x in D)==150
    print('Salsa20 endpoint loss, gain (ps)',sum(x for x in D if x<0),sum(x for x in D if x>0))
    page('endpoints',133)
    t(1,9,'Change in setup slack after rerouting (ps)',9,ink,'B','l')
    X=lambda i:24+(222*i/280)
    Y=lambda v:62-3.45*v
    for v in [-12,-6,0,6,12]:
        line(23,Y(v),248,Y(v),slate if v==0 else pale,.85 if v==0 else .45)
        t(18,Y(v)+3,str(v).replace('-','−'),8.5,slate,'N','r')
    for i,v in enumerate(D):line(X(i),Y(0),X(i),Y(v),teal if v>0 else rust,.86)
    for i in [1,70,140,210,281]:t(X(i-1),116,i,8.5)
    t(138,130,'Endpoint rank by slack change',9)
    t(65,36,'131 worsened',9,rust,'B');t(189,88,'150 improved',9,teal,'B')
    c.save()

# Typeset all reported values from the same unrounded data used for the plots.
def row(*args):return ' & '.join(map(str,args))+r' \\'
def save(name,body):Path(name+'.tex').write_text('\n'.join(body)+'\n')
def num(x,d=2):return f'{float(x):.{d}f}'
def sign(x,d=2):return '$'+f'{float(x):+.{d}f}'+'$' if float(x) else '0.00'
def emph(x):return r'\textbf{'+str(x)+'}'
def pct(x):return num(x)+r'\%'
def tables():
    st={(r['design'],r['stage']):r for r in rows('../tables/stages.csv') if r['method']=='ref'}
    periods=[.5,4,4,2,2,2,4,2]
    inputs=[];main=[];costs=[]
    kept={r['design']:r for r in rows('retained.csv')}
    methods='BLPRGHWADS'
    for n,l,period in zip(names,labels,periods):
        r=st[n,'drt']
        inputs.append(row(l,r['sinks'],r['buffers'],period,*[num(st[n,s]['skew']) for s in ['cts','grt','drt']]))
        s=trial[n,'S']
        def cell(m):
            a=trial[n,m]
            x=num(a['trial_ps'])
            if m=='B':return x
            if a['decision']=='unchanged':return '---'
            if a['decision']=='rollback':return r'\reverted{'+x+'}'
            return x
        main.append(row(l,*[cell(m) for m in methods],s['edits'],emph(num(s['final_ps'])),num(float(s['base_ps'])-float(s['final_ps']),3),pct(s['retained_pct'])))
        if n in kept:
            h=kept[n]
            costs.append(row(l,sign(h['d_max_ps']),sign(h['d_fall_skew']),num(h['setup_ps']),num(h['hold_ps']),h['cap'],sign(h['d_wire_um'])))
    main+=[r'\midrule',row('Mean',*[num(stat.mean(float(trial[n,m]['trial_ps']) for n in names)) for m in methods],'---',emph(num(stat.mean(float(trial[n,'S']['final_ps']) for n in names))),num(stat.mean(float(trial[n,'S']['base_ps'])-float(trial[n,'S']['final_ps']) for n in names),3),emph(pct(pol['S']['retained_pct'])))]
    save('bench',inputs);save('skew',main);save('cost',costs)
    comp=[]
    for m,l in zip('LPRGHWADS',['Leaves','Placement','Clock only','Continue','Pair','Slack','Hill','Sizing','Stop']):
        a=pol[m]
        count=sum(int(trial[n,m]['edits']) for n in names if trial[n,m]['decision']=='keep')
        if m in 'GS':comp.append(r'\midrule')
        cells=[m+' '+l,a['edits'],count,a['reroutes'],a['rollback'],num(a['raw_pct']),num(a['retained_pct']),num(a['cap_tol_001_pct'])]
        comp.append(row(*([emph(s) for s in cells] if m=='S' else cells)))
    save('summary',comp)
    failure=[]
    for i,m in [(0,'R'),(7,'R'),(7,'G'),(6,'R'),(6,'H')]:
        d=delta[names[i],m]
        assert trial[names[i],m]['decision']=='rollback'
        failure.append(row(labels[i],m,d['edits'],pct(d['gain_pct']),sign(d['setup_ws_delta']),*[sign(d[k+'setup_tns_delta']) for k in ['est_','replay_','rerouting_','']],*[d['max_capacitance_'+k] for k in ('new','removed','worse')]))
    save('rejections',failure)
    assert sum(int(st[n,'drt']['sinks']) for n in names)==12140
    assert sum(int(st[n,'drt']['buffers']) for n in names)==2064
    assert sum(int(trial[n,'S']['edits']) for n in names)==15

def effort():
    s={a['design']:a for a in rows('../v2/tables/stop_first.csv')}
    g={a['design']:a for a in rows('../v2/tables/search.csv') if a['method']=='guard'}
    replay=rows('../v2/tables/prefixes.csv')
    data=[]
    for n in names:
        states=[a for a in replay if a['method']=='routeopt' and a['design']==n]
        data.append([len(states),sum(a['decision']!='pass' for a in states),int(s[n]['checked']),int(g[n]['checks']),float(s[n]['search_cpu']),float(g[n]['search_cpu'])])
    data.append([sum(z) for z in zip(*data)])
    assert data[-1][:4]==[38,17,18,28]
    summary=[]
    for label,metrics in zip(labels+['Total'],data):
        if label=='Total':summary.append(r'\midrule')
        summary.append(row(label,*metrics[:4],*[num(z) for z in metrics[4:]]))
    save('effort',summary)

# Original four-sink schematic and prefix trace.
grey=slate;red=rust
def begin(name,w,h):
    global c
    c=Canvas(name+'.pdf',pagesize=(w,h),initialFontName='N',invariant=1)
    c.setAuthor('');c.setTitle(name)
def tx(x,y,s,sz=9,color=ink,font='N',a='c'):
    c.setFillColor(HexColor(color));c.setFont(font,sz)
    {'l':c.drawString,'c':c.drawCentredString,'r':c.drawRightString}[a](x,y,str(s))
def pathline(x,y,u,v,col=grey,w=.7):
    c.setLineWidth(w);c.setStrokeColor(HexColor(col));c.line(x,y,u,v)
def dot(x,y,col=blue,shape=0,r=2.6):
    c.setFillColor(HexColor(col))
    if shape:c.rect(x-r,y-r,2*r,2*r,fill=1,stroke=0)
    else:c.circle(x,y,r,stroke=0,fill=1)
def prefix():
    begin('trajectory',250,142)
    with open('../runs/salsa20/prefix/checks.tsv') as f:r=list(csv.DictReader(f,delimiter='\t'))
    g=[(a['step'],float(a['setup_tns'])-float(r[0]['setup_tns'])) for a in r]
    X=lambda k:28+21*k
    Y=lambda z:54+z*.44
    tx(1,131,'Change in estimated setup TNS (ps)',9,ink,'B','l')
    for j in (-50,0,50,100,150):
        pathline(24,Y(j),245,Y(j),grey if j==0 else pale,.8 if j==0 else .45)
        tx(20,Y(j)-2.7,j,8.5,grey,'N','r')
    for method,color,shape in [('routeopt',blue,0),('pair',red,1)]:
        px=X(0);py=Y(0)
        for p,v in g:
            if not p.startswith(method+'.'):continue
            k=int(p.split('.')[1]);x=X(k);y=Y(v)
            pathline(px,py,x,y,color,1.25);dot(x,y,color,shape,2.2)
            px,py=x,y
    dot(X(0),Y(0),ink)
    for j in range(11):tx(X(j),18,j,8.5)
    tx(134,4,'Number of substitutions in the prefix',9)
    tx(93,78,'Pair (H)',8.5,red,'B')
    pathline(87,74,71,66,red,.65)
    tx(194,91,'Clock only (R)',8.5,blue,'B')
    pathline(197,100,204,110,blue,.65)
    c.save()
def schematic():
    begin('paths',250,124)
    tx(48,114,'Candidate paths',9.5,ink,'B')
    tx(177,114,'Rising arrivals (ps)',9.5,ink,'B')
    for i,h in enumerate(['Base','Leaf','Parent']):tx(134+43*i,98,h,9,[ink,red,blue][i],'B')
    for y in (94,26):pathline(107,y,242,y,pale)
    pathline(4,61,15,61);pathline(15,37,15,77)
    for y in (37,77):
        pathline(15,y,52,y,blue if y==77 else grey)
        pathline(52,y-8,52,y+8,blue if y==77 else grey)
        dot(34,y,blue if y==77 else grey,0,4)
    tx(34,86,'A',9,blue,'B');tx(34,45,'B',9,grey,'B')
    for i,vals in enumerate([[100,110,110],[101,101,111],[120,120,120],[121,121,121]]):
        y=[85,69,45,29][i]
        pathline(52,y,84,y,blue if i<2 else grey)
        dot(68,y,red if not i else grey,0,3.5)
        tx(88,y-2.6,'Q'+str(i+1),8.8,ink,'N','l')
        for j,v in enumerate(vals):
            tx(134+43*j,y-2.6,v,9,[ink,red,blue][j] if vals[0]!=v else ink,'B' if vals[0]!=v else 'N')
    tx(1,6,'Skew',9.3,ink,'B','l')
    for j,v in enumerate([21,20,11]):tx(134+43*j,6,v,9.4,[ink,red,blue][j],'B')
    c.save()

if __name__=="__main__":
    tables()
    effort()
    overview()
    schematic()
    flow()
    aes()
    prefix()
    endpoint()

