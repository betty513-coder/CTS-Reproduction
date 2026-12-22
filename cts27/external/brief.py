"""One-page Chinese reading guide from the independently audited CSVs."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
import os,csv,itertools
os.chdir(Path(__file__).resolve().parent)
def read(file):
    with open(file+'.csv') as f:return list(csv.DictReader(f))
summary={x['policy']:x for x in read('summary')+read('../dsize/summary')}
data={(x['policy'],x['design']):x for x in read('comparison')}
matched={(x['method'],x['tied_cell']):x for x in read('matched_ties')}
cn='/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf'
for name,f in [('CN',cn),('N','/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'),('B','/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf')]:
    fm.registerFont(TTFont(name,f))
c=Canvas('brief.pdf',pagesize=(595,842),invariant=True)
c.setTitle('时钟缓冲器尺寸优化 | 布线后对照实验')
ink='#172D43';mute='#465F73';light='#DCE5EA';teal='#007A70';rust='#A24629';blue='#2E5992'
def txt(x,t,s,size=10,col=ink,bold=False,align='left',limit=None):
    runs=[]
    for ascii_,group in itertools.groupby(str(s),lambda z:ord(z)<128):
        font=('B' if bold else 'N') if ascii_ else 'CN'
        a=''.join(group)
        runs.append((font,a,fm.stringWidth(a,font,size)))
    w=sum(a[2] for a in runs)
    if limit: assert w<=limit,(w,limit,s)
    if align=='right':x-=w
    if align=='mid':x-=w/2
    c.setFillColor(HexColor(col))
    for f,a,width in runs:
        c.setFont(f,size);c.drawString(x,842-t,a);x+=width
def rect(x,t,w,h,col):
    c.setFillColor(HexColor(col));c.rect(x,842-t-h,w,h,fill=1,stroke=0)
def h(t):rect(36,t,523,.65,light)
def sec(y,n,s):
    txt(36,y,n,12,teal,True)
    txt(62,y,s,13,ink,True)
def val(x,k='retained_pct'):return f"{float(x[k]):.2f}%"
def line(y,s):txt(36,y,s,10,mute,limit=523)
rect(36,28,25,3,teal)
txt(36,49,'CTS   /   ISEDA 2027     +     EXPERIMENT NOTES',9,teal,True)
txt(559,49,'Nangate45    /    8 个电路    /    12,140 个时钟引脚',9,mute,True,'right')
txt(36,86,'统一同分规则后，提前停止少做一次重布线',20,ink,True)
line(111,'以 OpenROAD 的原始时钟树为基准，固定拓扑、位置、候选库和 12 次替换上限。每个设计等权。')
line(127,'提前停止让平均偏斜从 20.05 ps 降至 17.97 ps。下表先算每个设计的降幅再平均，回退和未改动均计零。')
sec(164,'01','布线后上升沿偏斜降幅越大越好')
for x,label in [(36,'搜索策略'),(224,'回退前'),(287,'回退后'),(354,'放宽容差'),(417,'候选检查'),(482,'重布线'),(548,'回退')]:
    txt(x,188,label,9,mute,align='left' if x==36 else 'right')
h(196)
for i,(m,label) in enumerate([('S','提前停止'),('G','持续搜索'),('W','裕量优先（适配）'),('A','AIMA 爬山搜索'),('D','DiffCCD 尺寸适配')]):
    d=summary[m];y=212+i*21; col=teal if i==0 else ink
    if not i:rect(36,197,523,21,'#E7F5F1')
    txt(41,y,m,10,col,True);txt(59,y,label,10,col)
    for x,t in zip([224,287,354,417,482,548],[val(d,'raw_pct'),val(d),val(d,'cap_tol_001_pct'),d['checks'],d['reroutes'],d['rollback']]):
        txt(x,y,t,10,col,x==287 or i==0,'right')
    h(y+6)
line(321,'主实验允许已有电容违规加重 0.00001 fF。放宽至 0.01 fF 时，仍禁止新增违规，其他检查保持不变。')
line(337,'每个有修改的设计计一次重布线。候选检查和重布线次数反映工作量，无法直接折算为运行时间。')
sec(376,'02','为什么 AIMA 的主结果和提前停止差了 2.75 个百分点？')
line(398,'只有 Dynamic Node 出现最优分数并列。S 默认选 CLKBUF_X2，A 使用种子 2027 选 BUF_X1。')
line(414,'固定两种方法的并列选择后，最终保留的偏斜降幅一致。下图是各自对 8 个电路的平均结果。')
for i,cell in enumerate(['CLKBUF_X2','BUF_X1']):
    y=449+i*54
    txt(36,y+10,cell,10,ink,True)
    for j,(m,col) in enumerate([('S',teal),('A',blue)]):
        r=matched[m,cell];t=y+j*18;v=float(r['retained_pct'])
        txt(141,t,m,10,col,True);rect(158,t-8,200,8,'#EBEFF3');rect(158,t-8,20*v,8,col)
        txt(399,t,val(r),10,col,True,'right')
        txt(420,t,f"{r['checks']} 次检查    /    {r['reroutes']} 次重布线",9,mute)
line(552,'选择 BUF_X1 后，Dynamic Node 的试验树达到 21.92 ps，但重布线后新增 12 个电容违规引脚，必须回退。')
line(568,'配对后两种算法只在 Ibex 的试验清单上不同。A 的 3 次修改最终回退，S 在首次检查失败时停止。')
sec(608,'03','裕量优先策略的排名对电容容差敏感')
w=summary['W']
line(632,'在 Dynamic Node 上，W 的试验偏斜为 20.95 ps，低于 S 的 23.22 ps。已有 8 个电容违规加重，')
line(648,'最大增量仅为 0.0000881 fF。它触发原规则的回退，但没有触发放宽后的回退。')
rect(36,665,3,34,rust)
txt(49,679,f"允许增量从 0.00001 fF 放宽到 0.01 fF，W 的平均保留降幅从 {val(w)} 变为 {val(w,'cap_tol_001_pct')}。",10,rust,True,limit=506)
txt(49,695,'S 仍为 8.63%。这组数据支持减少无效重布线，不能证明 S 在不同容差下都能取得更低的偏斜。',10,rust,limit=506)
h(725)
line(745,'W 取自 Punia 等人 IJCA 2014 第 3 节的尺寸选择偏好，省略了插入和移动，排序细节由本实验定义。')
line(761,'A 调用 AIMA Python 的通用爬山函数，邻居由 OpenROAD 提供。两者均不能代表完整的外部 CTS 工具。')
line(777,'D 仅适配 ICCAD 2025 DiffCCD 的尺寸选择，固定布局。S 与 D 的降幅相同，S 少一次重布线。')
txt(36,809,'POST-ROUTE VERIFICATION     /     CLOCK BUFFER RESIZING',8,mute,True)
txt(559,809,'01    /    01',8,mute,True,'right')
c.showPage();c.save()
