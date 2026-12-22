"""Data-driven vector illustrations for the manuscript (system Python 3)."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import csv,os
os.chdir(Path(__file__).resolve().parent)
for k,s in [('N','Regular'),('B','Bold'),('I','Italic')]:
    pdfmetrics.registerFont(TTFont(k,'/usr/share/fonts/truetype/liberation/LiberationSerif-'+s+'.ttf'))
ink='#142637';blue='#005276';red='#AF3707';teal='#007065';grey='#546371';pale='#D5DFE4'
def begin(name,w,h):
    global c
    c=Canvas('paper/'+name+'.pdf',pagesize=(w,h),initialFontName='N',invariant=1)
    c.setAuthor('');c.setTitle(name)
def tx(x,y,s,sz=9,color=ink,font='N',a='c'):
    c.setFillColor(HexColor(color));c.setFont(font,sz)
    {'l':c.drawString,'c':c.drawCentredString,'r':c.drawRightString}[a](x,y,str(s))
def line(x,y,u,v,col=grey,w=.7):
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
        line(24,Y(j),245,Y(j),grey if j==0 else pale,.8 if j==0 else .45)
        tx(20,Y(j)-2.7,j,8.5,grey,'N','r')
    for method,color,shape in [('routeopt',blue,0),('pair',red,1)]:
        px=X(0);py=Y(0)
        for p,v in g:
            if not p.startswith(method+'.'):continue
            k=int(p.split('.')[1]);x=X(k);y=Y(v)
            line(px,py,x,y,color,1.25);dot(x,y,color,shape,2.2)
            px,py=x,y
    dot(X(0),Y(0),ink)
    for j in range(11):tx(X(j),18,j,8.5)
    tx(134,4,'Number of substitutions in the prefix',9)
    tx(93,78,'Two-cell trial',8.5,red,'B')
    line(87,74,71,66,red,.65)
    tx(194,91,'Skew-only search',8.5,blue,'B')
    line(197,100,204,110,blue,.65)
    c.save()
def schematic():
    begin('paths',250,124)
    tx(48,114,'Candidate paths',9.5,ink,'B')
    tx(177,114,'Rising arrivals (ps)',9.5,ink,'B')
    for i,h in enumerate(['Base','Leaf','Parent']):tx(134+43*i,98,h,9,[ink,red,blue][i],'B')
    for y in (94,26):line(107,y,242,y,pale)
    line(4,61,15,61);line(15,37,15,77)
    for y in (37,77):
        line(15,y,52,y,blue if y==77 else grey)
        line(52,y-8,52,y+8,blue if y==77 else grey)
        dot(34,y,blue if y==77 else grey,0,4)
    tx(34,86,'A',9,blue,'B');tx(34,45,'B',9,grey,'B')
    for i,vals in enumerate([[100,110,110],[101,101,111],[120,120,120],[121,121,121]]):
        y=[85,69,45,29][i]
        line(52,y,84,y,blue if i<2 else grey)
        dot(68,y,red if not i else grey,0,3.5)
        tx(88,y-2.6,'Q'+str(i+1),8.8,ink,'N','l')
        for j,v in enumerate(vals):
            tx(134+43*j,y-2.6,v,9,[ink,red,blue][j] if vals[0]!=v else ink,'B' if vals[0]!=v else 'N')
    tx(1,6,'Skew',9.3,ink,'B','l')
    for j,v in enumerate([21,20,11]):tx(134+43*j,6,v,9.4,[ink,red,blue][j],'B')
    c.save()
def impact():
    begin('impact',250,126)
    with open('tables/delta.csv') as f:rows=list(csv.DictReader(f))
    tx(0,115,'Change in worst setup slack (ps)',9.5,ink,'B','l')
    X=lambda x:71+(x+30)*4.15
    for i in (-30,-20,-10,0,10):
        line(X(i),32,X(i),108,grey if i==0 else pale)
        tx(X(i),20,i,8.5)
    for i,(n,m) in enumerate([('ibex_core','R'),('ibex_core','G'),('salsa20','R'),('salsa20','H')]):
        z=next(z for z in rows if z['design']==n and z['method']==m)
        x=X(float(z['replay_setup_ws_delta'])); y=X(float(z['setup_ws_delta']))
        assert 56<min(x,y)<=max(x,y)<249,(x,y)
        h=101-20*i
        tx(0,h-3,('Ibex' if i<2 else 'Salsa20')+'  '+m,9,ink,'N','l')
        line(x,h+1.6,y,h-1.6,grey)
        dot(x,h+1.6,red,1,2.1);dot(y,h-1.6,blue,0,2.6)
    dot(42,6,red,1,2.1);tx(48,3,'Fixed SPEF',8.6,ink,'N','l')
    dot(138,6,blue);tx(144,3,'Rerouted',8.6,ink,'N','l')
    c.save()
if __name__=='__main__':
    schematic();prefix()
    if len(list(csv.DictReader(open('tables/delta.csv'))))==32:impact()
