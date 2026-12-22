"""Render the anonymous manuscript and emit standalone IEEEtran source."""
import csv,sys,statistics as st,math,re,os
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.pdfbase import pdfmetrics as fonts
from reportlab.pdfbase.ttfonts import TTFont
from xml.sax.saxutils import escape
os.chdir(str(Path(__file__).resolve().parent))
sys.path.insert(0,'..')
for f,s in [('Reg','Regular'),('Bold','Bold'),('It','Italic'),('BI','BoldItalic')]:
    fonts.registerFont(TTFont(f,'/usr/share/fonts/truetype/liberation/LiberationSerif-'+s+'.ttf'))
fonts.registerFontFamily('Reg',normal='Reg',bold='Bold',italic='It',boldItalic='BI')
def load(n):return list(csv.DictReader(open('../tables/'+n+'.csv')))
preview='--preview' in sys.argv
if preview:
    os.chdir('..')
    sys.path.insert(0,os.getcwd())
    from extend import generate
    rows=generate(True)
    os.chdir('paper')
else:rows=load('comparison')
D={r['design']:r for r in rows}
names=['gcd','snitch_serial_divider','fifo_v3','aes_cipher_top','s38584','dynamic_node_top_wrap','salsa20','ibex_core']
label=dict(zip(names,['GCD','Divider','FIFO','AES','S38584','Dynamic','Salsa20','Ibex']))
M={r['design']:r for r in load('motivation')}
A={(r['design'],r['method']):r for r in load('stages') if r['stage']=='drt'}
C={(r['design'],r['method']):r for r in load('cost')}
RR={(r['design'],r['method']):r for r in load('replay')}
def val(n,k):return float(D[n][k])
def avg(k):return st.mean(val(n,k) for n in names)
def av(k):return '%.2f'%avg(k)
def fmt(x,d=2):return ('%.*f'%(d,float(x))).replace('-0.'+'0'*d,'0.'+'0'*d)
def delta(n,k):return float(A[n,'routeopt'][k])-float(A[n,'ref'][k])
def lab(c,x,y,t,font='Reg',size=8,align='left',color='#101820'):
    c.setFillColor(colors.HexColor(color));c.setFont(font,size)
    {'left':c.drawString,'center':c.drawCentredString,'right':c.drawRightString}[align](x,y,str(t))
def line(c,x,y,u,v,color='#202935',lw=.5):
    c.setStrokeColor(colors.HexColor(color));c.setLineWidth(lw);c.line(x,y,u,v)
def dot(c,x,y,r,col,style):
    c.setFillColor(colors.HexColor(col));c.setStrokeColor(colors.HexColor(col));c.setLineWidth(1)
    if style==0:c.circle(x,y,r,fill=1,stroke=0)
    elif style==1:c.rect(x-r,y-r,2*r,2*r,stroke=1,fill=0)
    else:
        line(c,x-r,y-r,x+r,y+r,col,1.3);line(c,x-r,y+r,x+r,y-r,col,1.3)
def plot1(c,y):
    c.saveState();c.translate(0,y)
    for tick in [0,1,2,3,4]:
        x=53+tick*47
        line(c,x,19,x,128,'#c5cacf',.35);lab(c,x,9,tick,'Reg',8,'center')
    for i,n in enumerate(names):
        h=121-14*i
        lab(c,48,h-3,label[n],'Reg',8.6,'right')
        xp,xg=[53+47*float(M[n][v+'_mae']) for v in ['cts','grt']]
        line(c,xp,h,xg,h,'#7f8b97',1.1)
        dot(c,xp,h,2.5,'#ac4c18',1);dot(c,xg,h,2.1,'#005b80',0)
    lab(c,1,137,'Centered MAE (ps)','Bold',8.6)
    dot(c,103,140,2.5,'#ac4c18',1);lab(c,110,137,'Placement','Reg',8.2)
    dot(c,167,140,2.1,'#005b80',0);lab(c,174,137,'Global route','Reg',8.2)
    c.restoreState()
def plot2(c,y):
    c.saveState();c.translate(0,y)
    for tick in [-3,-2,-1,0,1,2,3]:
        x=146+tick*31
        line(c,x,19,x,126,'#aeb8c0' if tick else '#263546',.45 if tick else .85)
        lab(c,x,8,tick,'Reg',8,'center')
    for i,n in enumerate(names):
        h=120-14*i
        lab(c,45,h-2.8,label[n],'Reg',8.6,'right')
        a=float(RR[n,'placeopt']['skew'])-float(RR[n,'routeopt']['skew'])
        b=val(n,'P')-val(n,'R')
        x1,x2=146+31*a,146+31*b
        line(c,x1,h+1.6,x2,h-1.6,'#77838f',.8)
        dot(c,x1,h+1.6,2.3,'#ac4c18',1);dot(c,x2,h-1.6,2.1,'#005b80',0)
    lab(c,0,136,'P minus R (ps)','Bold',8.6)
    dot(c,82,139,2.3,'#ac4c18',1);lab(c,89,136,'Fixed SPEF','Reg',8.2)
    dot(c,155,139,2.1,'#005b80',0);lab(c,162,136,'Full reroute','Reg',8.2)
    c.restoreState()
def spatial(c,y):
    # Overplot more extreme errors last. Color bins encode signed centered error.
    c.saveState();c.translate(0,y)
    n='ibex_core'
    xy={q['pin']:(int(q['x'])/2000,int(q['y'])/2000) for q in csv.DictReader(open('../runs/'+n+'/ref/cts.tsv'),delimiter='\t')}
    err=[q for q in load('sinks') if q['design']==n]
    assert len(err)==len(xy)==3748
    xmax=max(max(x) for x in xy.values())+3
    colrs=['#114969','#4087aa','#9cbecf','#d0d7d9','#f5bc8c','#d27938','#962a0c']
    for x0,v,t in [(3,'err_cts','Placement'),(132,'err_grt','Global route')]:
        lab(c,x0+56,136,t,'Bold',8.6,'center')
        c.setStrokeColor(colors.HexColor('#9daeb6'));c.setLineWidth(.4)
        c.rect(x0,20,112,112)
        for r in sorted(err,key=lambda u:abs(float(u[v]))):
            x,h=xy[r['sink']]
            j=sum(float(r[v])>=b for b in [-6,-3,-1,1,3,6])
            c.setFillColor(colors.HexColor(colrs[j]))
            c.rect(x0+112*x/xmax-.61,20+112*h/xmax-.61,1.22,1.22,stroke=0,fill=1)
    for i,r in enumerate(colrs):
        c.setFillColor(colors.HexColor(r));c.rect(58+i*19,9,19,6,stroke=0,fill=1)
    for i,z in enumerate([-6,-3,-1,1,3,6]):lab(c,77+i*19,0,z,'Reg',7,'center')
    lab(c,2,6,'Error (ps)','Reg',8)
    c.restoreState()
title='Routing Feedback and Internal Buffer Selection for Post-CTS Skew Reduction'
refs=[
'W. Li et al., “iCTS: Iterative and Hierarchical Clock Tree Synthesis With Skew-Latency-Load Tree,” IEEE Trans. Comput.-Aided Design Integr. Circuits Syst., vol. 44, no. 10, 2025. doi: 10.1109/TCAD.2025.3549355.',
'K. Wang and M. Marek-Sadowska, “Buffer sizing for clock power minimization subject to general skew constraints,” in Proc. DAC, 2004.',
'J. Lu and B. Taskin, “Post-CTS clock skew scheduling with limited delay buffering,” in Proc. MWSCAS, 2009. doi: 10.1109/MWSCAS.2009.5236113.',
'P. Punia et al., “Minimizing Skew and Delay with Buffer Resizing and Relocation during Clock Tree Synthesis,” Int. J. Comput. Appl., vol. 95, no. 23, 2014. doi: 10.5120/16737-7023.',
'V. A. Chhabria, W. Jiang, A. B. Kahng, and S. S. Sapatnekar, “A Machine Learning Approach to Improving Timing Consistency between Global Route and Detailed Route,” ACM Trans. Des. Autom. Electron. Syst., vol. 29, no. 1, art. 18, 2023. doi: 10.1145/3626959.',
'T. Ajayi et al., “Toward an Open-Source Digital Flow: First Learnings from the OpenROAD Project,” in Proc. DAC, 2019. doi: 10.1145/3316781.3326334.',
'A. B. Kahng, L. Wang, and B. Xu, “TritonRoute: The Open-Source Detailed Router,” IEEE Trans. Comput.-Aided Design Integr. Circuits Syst., vol. 40, no. 3, pp. 547–559, 2021. doi: 10.1109/TCAD.2020.3003234.',
'The OpenROAD Project, “Clock Tree Synthesis,” “Parasitics Estimation,” and “Parasitics Extraction,” OpenROAD documentation. https://openroad.readthedocs.io/en/latest/']
cols=[[] for _ in range(10)]
def col(idx):
    global box
    box=cols[idx]
def put(t,*args):box.append((t,args))
def p(x):put('p',x)
def h(x):put('h',x)
def sub(x):put('sub',x)
def eq(x,latex,i):put('eq',x,latex,i)
def fig(i,text):put('fig',i,text)
def table(i,title,headers,body,coords):put('table',i,title,headers,body,coords)
col(0)
put('abstract','A clock tree can improve after a routing-aware repair for two different reasons. The optimizer may select better buffers, or its new delay estimates may identify better paths. We isolate these effects with a bounded search that changes one buffer at a time on the earliest and latest clock paths. Each trial uses static timing analysis with fixed interconnect parasitics. We then reroute the design and extract parasitics again. Across eight Nangate45 designs with 12,140 clock sinks, global routing guides a search that reduces rising-edge skew by 20.41% on average relative to unmodified trees. The same search using placement estimates achieves 20.12%. With the same routing estimates, leaf-only search achieves an 8.18% reduction. Five internal substitutions on Dynamic Node reduce skew from 29.77 to 23.22 ps where leaf-only search stalls. A retrospective screen against timing and electrical regressions retains an 8.63% mean reduction. The strongest evidence favors access to internal drivers.')
put('keywords','Clock tree synthesis, clock skew, parasitic estimation, physical design, static timing analysis.')
h('I. Introduction')
p('Consider a group of registers that receive their clock early because they share a fast branch. Slowing the driver of one register may simply expose its neighbor as the new earliest endpoint. A change above their common branching point can move both arrivals. The relevant decision is how far up the tree to search and which delay estimate to trust when ranking those changes.')
p('A comparison between an existing clock tree and a refined one confounds the availability of additional optimization steps with the value of routing feedback. A fair test must give a placement-based optimizer the same moves and the same opportunity to recompute timing. It must also account for the fact that changing a buffer can change pin access and subsequent routing.')
p('We study a restricted engineering change order (ECO) after clock tree synthesis (CTS). The topology, sink assignments and cell origins are fixed. An edit can replace a non-inverting clock buffer with a compatible non-inverting standard cell. The search visits leaf and internal buffers on two paths and requires no training data.')
p('The experiment has two controls. One changes the source of estimated parasitics while holding the search rule fixed. The other changes which levels of the tree may be edited while retaining the same global routing estimate. A separate replay on extracted baseline wires shows when the ranking of two edit lists depends on rerouting.')
p('We count a decision as useful only after checking what persists through final routing. The distinction matters most when a large relative improvement corresponds to less than one picosecond.')
col(1)
p('We ask three questions. How accurately does global routing predict relative arrival times? How much skew reduction survives a full reroute? How much of that reduction requires access to internal buffers? We report both a fixed-interconnect diagnostic and the final routed result for each design.')
h('II. Prior Work and Motivation')
p('Hierarchical CTS jointly considers clustering, tree construction, routing and buffering [1]. Earlier work formulated buffer sizing under skew constraints [2], scheduled post-CTS delay using limited buffering [3], and studied resizing and relocation [4]. The search here starts from an existing tree and deliberately limits its degrees of freedom so that the effects of information and edit location can be measured separately.')
p('Chhabria et al. studied the gap between global and detailed routing for timing optimization [5]. For skew, a common delay shift cancels. We therefore compare the shape of the clock arrival distribution after removing its mean. Let a and d be vectors of rising clock-pin arrivals from an estimate and from detailed routing, respectively. With μ denoting the mean, we use')
eq('E(a,d) = meanᵢ |(aᵢ − ā) − (dᵢ − d̄)|.',r'E(a,d)=N^{-1}\sum_i |(a_i-\mu_a)-(d_i-\mu_d)|.',1)
fig(1,'Mean absolute error after centering sink arrivals on each unmodified tree. Lower values indicate more accurate relative timing.')
p('Global routing lowers this error on five designs. Across designs, the mean is 1.49 ps for global routing and 1.48 ps for placement. On Ibex, global routing cuts the mean arrival bias from 8.98 to 0.83 ps in magnitude, yet the centered error remains 3.47 ps. The average bias alone would overstate how accurately a skew optimizer can identify the tails.')
p('The mismatch is most consequential when it changes the identity of an extremal sink. We recompute both extrema after each accepted edit.')
col(2)
h('III. Fixed-Parasitic Path Search')
sub('A. Objective and admissible moves')
p('Let S be the maximum minus minimum rising-edge clock arrival over all sequential clock pins of one clock, F the corresponding falling-edge range, and T the maximum rising arrival. Times are in ps. For the current tree we minimize the score')
eq('J = S + 0.2 F + 0.1 T.',r'J=S+0.2F+0.1T.',2)
p('The last two terms favor falling-edge balance and shorter insertion delay. The coefficients and limits below are engineering choices held fixed across designs. They do not encode a statistical process model.')
p('We trace the pins attaining the minimum and maximum rise arrival back to the source. The candidate set is the union of buffers on both paths, excluding the root and previously committed cells. We retain shared ancestors below the root because slew changes can propagate differently through unequal loads.')
p('Each initial clock driver is CLKBUF_X3. We try CLKBUF_X2, CLKBUF_X1, BUF_X2 and BUF_X1 in that order. All have compatible A and Z pins and fit within the original footprint. We check placement after the search. The two general-purpose buffers provide non-inverting alternatives with different delay and input capacitance. Their use limits the scope of the result to flows that permit them on clocks.')
sub('B. Timing evaluation and rollback')
p('We export the estimated network as a Standard Parasitic Exchange Format (SPEF) file and retain the clock nets. In a fresh process we load the common CTS database and read that SPEF once. Static timing analysis (STA) updates cell and downstream arc delays for each trial, including load changes seen by sibling paths. Wire parasitics are fixed during the search.')
p('For a trial with metrics marked by a prime, the acceptance conditions are')
eq('S′ < S,     F′ ≤ F₀ + 1,     T′ ≤ T₀ + 0.5.',r"S'<S,\quad F'\leq F_0+1,\quad T'\leq T_0+0.5.",3)
p('Subscript zero denotes the initial tree in the same estimation view. Among admissible trials we choose the smallest score. Lexical buffer order and fixed cell order resolve ties. A round ends without a commit if the best score decreases by less than 0.05 ps.')
p('An edit can help a sink indirectly. For example, reducing the input capacitance of a leaf buffer may speed up its parent. Even an unedited sibling then sees a different input arrival. Measuring only the changed output would miss this effect. We evaluate both clock edges across all sinks before choosing the next candidate.')
col(3)
put('algo',[
'Read the fixed RC network and record S, F and T.',
'Repeat for at most 12 successful rounds.',
'  Find the earliest and latest rising-edge sinks.',
'  Trace both paths and collect eligible drivers.',
'  For each driver, try all four substitutions.',
'  Measure the whole tree and restore the driver.',
'  Check the original score after the trial sweep.',
'  Stop if no admissible trial clears the threshold.',
'  Commit the best substitution and lock that driver.',
'  Check that the committed score matches the trial.',
'Return the ordered substitution list.'])
p('After each sweep we require the restored score to match the previous score within 0.005 ps. We apply the same tolerance when replaying the selected trial. Both checks address state drift during repeated cell replacement. They cannot bound the error caused by rerouting.')
p('If each path contains at most H eligible drivers, a round tests at most 8H substitutions. Tracing all sink paths initially costs O(NH) for N sinks. The time per trial depends on the affected timing graph and on the whole-tree latency report. Strict decrease and the 12-edit limit guarantee termination. The procedure can stop at a local minimum when two simultaneous substitutions would be required.')
sub('C. Why check the whole tree?')
p('An exploratory S38584 run illustrates the risk of independent leaf decisions. We estimated a replacement shift by subtracting the leaf input arrival from the output-side sink arrivals in a uniform substitution experiment. We then targeted the largest normalized deviations from the initial midrange across placement and global routing. With 42 simultaneous edits, global-route skew rose from 18.34 to 25.89 ps. This pilot used a larger budget and informed the design of the sequential search. We exclude it from the matched comparisons.')
h('IV. Experimental Protocol')
sub('A. Controlled comparisons')
p('We use four configurations. B retains the original CTS solution. P applies the path search using placement parasitics. L uses global routing parasitics but admits only the driver closest to each extremal sink. R uses global routing parasitics and the full path search. B versus R measures the combined effect. P versus R isolates the choice of parasitics. L versus R isolates access to internal buffers under global routing.')
p('Each configuration starts from one legalized post-CTS database per design with common constraints. Only the unmodified tree supplies estimation data. Each distinct edit list is applied to a fresh copy of the common database before global routing, detailed routing, RC extraction and timing analysis. Identical lists reuse the same physical result, including empty lists. The 32 configurations require 24 distinct routing and extraction runs. We retain all configurations in the paired comparison.')
col(4)
sub('B. Designs and physical flow')
p('We used OpenROAD 26Q4-2853-g93e80ffb10 and the Nangate45 typical Liberty library [6]–[8]. GCD, AES, Dynamic Node and Ibex are the mapped GPL test designs distributed with OpenROAD 26Q1. We synthesized ISCAS’89 S38584, the PULP common_cells FIFO, the Snitch serial divider and the Secworks Salsa20 top with Yosys 0.68+post (a5af9d690). Undefined logic values were resolved to zero before tie-cell mapping. This study uses the designs as physical benchmarks.')
p('We set the core utilization target to 35%, placement density to 0.50 and aspect ratio to one. We used a power grid on metals 1, 4 and 7, with the small-design grid for GCD. Signal routing used metals 2–10 and clock routing metals 4–10. Placement parasitics used metal 5 for clocks. We enabled sink clustering and clock-net repair in OpenROAD CTS, legalized the result and ran hold repair before saving the shared checkpoint.')
p('Table I gives the single-clock periods. Input and output delays are 20% of the period. These are experimental constraints. We kept them fixed even where the baseline missed setup timing. The routing stage used a 50-iteration global congestion limit and single-threaded detailed routing. We applied no data-path repair after cloning the checkpoint.')
table('I','Designs and unmodified rise skew (ps)', ['Design','Sinks','Clk (ns)','CTS','GR','DR'],
    [[label[n],str(D[n]['sinks']),str(period)]+[fmt(M[n][k]) for k in ('cts','grt','drt')] for n,period in zip(names,[0.5,4,4,2,2,2,4,2])],[1,83,124,163,202,245])
p('CTS and GR use estimated parasitics from placement and global routing. DR uses the detailed geometry, OpenRCX extraction rules for Nangate45 and SPEF readback. All analyses use propagated clocks. We separately retain the signed setup-pair skew reported by OpenSTA because two extrema need not be connected by a timed data path.')
p('We matched register clock pins by instance and terminal across checkpoints. We also checked the driver and load nets, fanout and locations against B. These checks cover all 12,140 sinks. Repeating both P and R independently reproduced the same ordered substitutions on every design.')
p('The smallest design has 34 sinks and the largest has 3,748. GCD, Divider and FIFO together account for only 512 sinks but contribute three of eight terms to the design average. We retain small and unchanged trees to characterize the limits of a discrete cell library.')
col(5)
fig(2,'Ibex sink locations colored by centered prediction error, estimate minus DR. The two maps use identical positions and thresholds. The most extreme errors are drawn last.')
sub('C. What wire length explains')
p('A two-terminal Manhattan distance is ambiguous for a multi-sink net. For a diagnostic we construct a rectilinear minimum spanning tree on the driver and load pin positions, including dummy loads. We subtract its length from the detailed wire length. This signed residual can be negative because a routed tree may share Steiner segments. It cannot be interpreted as a nonnegative detour penalty.')
p('For each buffer with a parent, we take the difference between their output arrivals. This includes parent-to-child wire delay and the child cell arc. We compare the change in that interval between CTS and DR against the length residual on the child’s output net. The latter affects its capacitive load. We exclude the root and use within-design correlations to avoid treating different designs as one distribution.')
p('On the seven designs with at least 30 leaf groups, the Pearson correlations for leaf drivers range from −0.05 to 0.21. The four-leaf GCD example is too small for a useful correlation estimate. This weak association suggests that a length residual alone is a poor proxy for branch delay. The experiment cannot separate layer assignment, coupling, via resistance and pin-access effects.')
sub('D. Paired measurement and replay')
p('For each design we compute the relative reduction of variant Y from baseline X using the final extracted skews:')
eq('g(X,Y) = 100 (1 − Sᵧ / Sₓ).',r'g(X,Y)=100\,(1-S_Y/S_X).',4)
p('Our headline statistic is the arithmetic mean of these values over the eight designs. We also report the median, absolute changes, and the effect of removing the smallest design. A circuit is the unit of comparison. Sinks on a shared path are dependent observations.')
p('To examine rerouting sensitivity, we replay each substitution list on the baseline detailed-route database and read its original SPEF. This diagnostic freezes wires while changing cells. It does not establish physical legality of the modified routing. The main results use fresh routing and extraction. No detailed-route delays enter candidate selection.')
col(6)
h('V. Results')
sub('A. Post-route skew')
table('II','Detailed-route rise skew (ps) and reduction', ['Design','B','L','P','R','B to R'],
  [[label[n]]+[fmt(val(n,x)) for x in ('B','L','P','R')]+[fmt(val(n,'R_vs_B'),1)+'%'] for n in names]+[['Mean']+[av(x) for x in ('B','L','P','R')]+[av('R_vs_B')+'%']],[1,85,122,159,196,245])
p('B is the unmodified tree. L restricts the global-routing search to leaves. P and R search full paths using placement and global-routing estimates, respectively. The mean in the last column averages design-level percentages.')
p('R reduces the range on seven designs and leaves FIFO unchanged. The mean gain is 20.41% and the median is 19.78%. GCD contributes 51.65% on a 1.51 ps baseline, an absolute gain of only 0.78 ps. Removing GCD lowers the mean to 15.95%. AES gives the largest absolute reduction, 8.98 ps. No configuration adds a clock buffer.')
p('The improvement also appears on timing-connected pairs. Across the eight designs, the mean magnitude of the reported setup-pair skew drops by 4.54 ps from B to R. The direction of the worst pair can change. On Dynamic Node the signed report moves from −29.74 to +23.16 ps. A signed average would obscure this change.')
sub('B. Effect of internal edits')
p('R modifies 38 of 2,064 clock buffers. Of these substitutions, 24 occur above the leaf level. The mean improvement over B is '+av('L_vs_B')+'% for L, compared with 20.41% for R. R improves on L by 12.39% on average in direct paired comparisons. On AES the added freedom saves 8.96 ps. An internal change can shift many arrivals together.')
p('On Dynamic Node the first accepted change replaces a CLKBUF_X3 driving six loads with a CLKBUF_X2. It reduces estimated skew from 29.96 to 26.47 ps. Four more internal edits bring the estimate to 23.01 ps. The final extracted value is 23.22 ps. L finds no qualifying substitution on this tree.')
p('The opposite case occurs on GCD. Either search changes the same single terminal driver, and no higher-level edit is needed. FIFO provides a second boundary case. Although its baseline range is larger than GCD’s, none of the tested moves meets the acceptance rule.')
col(7)
sub('C. Does better routing information explain the gain?')
p('P reduces the per-design skew by 20.12% on average relative to B. Comparing R directly with P gives a mean g(P,R) of −0.15%. In absolute units, R has 0.11 ps less skew on average. The two summaries weight the same differences differently. Neither supports a consistent advantage for the global-routing view.')
fig(3,'Difference between placement-guided and route-guided skew. Positive values favor R. Vertical offsets separate the two measurements. The frozen replay and reroute disagree on Ibex.')
p('The two searches select identical lists for GCD, Divider and FIFO. AES differs by 0.0034 ps after routing. We place no engineering significance on that small difference. R improves upon P by 0.91 ps on S38584, 0.51 ps on Dynamic Node and 1.79 ps on Ibex, while P wins by 2.34 ps on Salsa20.')
p('Ibex illustrates the limits of fixed-wire reasoning. With baseline detailed parasitics, P yields 42.92 ps and R yields 43.14 ps. Rerouting produces 43.03 and 41.24 ps, reversing their order. The re-extracted result for R differs from its own search estimate of 31.35 ps by 9.88 ps. The ECO improves the tree but the global model substantially understates its final range.')
p('Salsa20 shows why the estimated score should not select a winner across views without a physical check. After a fresh global route the R and P estimates are 14.20 and 17.66 ps. Detailed routing reverses their order. Even in the frozen replay P has lower skew. The error therefore cannot be attributed solely to the act of rerouting.')
sub('D. Search effort')
p('P commits 44 substitutions across all designs, compared with 38 for R. Both have the same budget. The cap is reached by R on Ibex and by P on Salsa20. Thus the reported difference includes the consequences of early stopping and of the path selected at each iteration. A comparison with an identical number of committed edits would answer a different question.')
p('Only four R edits use a general-purpose buffer. The other 34 keep a dedicated CLKBUF master. The resulting driver count stays fixed even when the electrical load changes.')
col(8)
h('VI. Physical Cost and Timing')
table('III','Changes from B to R after extraction', ['Design','Edits','Max (ps)','WS (ps)','Cap','CPU (s)'],
 [[label[n],str(D[n]['R_edits']),fmt(delta(n,'max_ps')),fmt(delta(n,'setup_ws')),str(int(delta(n,'max_capacitance_rows'))),fmt(C[n,'routeopt']['total_cpu'])] for n in names],[1,83,129,174,200,245])
p('Max denotes the change in maximum rise arrival. WS is the change in worst setup slack, with positive values indicating improvement. Cap is the change in the number of reported maximum-capacitance violations. CPU is the R preprocessing and search cost, measured separately from routing the edited design.')
sub('A. Electrical and timing checks')
p('All eight R results have nonnegative worst hold slack and zero detailed-router markers. Maximum rising arrival never increases. Clock wire length changes by less than 0.25% in magnitude. The original and refined trees have identical buffer counts, sink connections, fanout and clock-cell origins. These checks alone cannot establish timing closure.')
p('Four original designs miss setup timing. Ibex suffers the largest regression. Worst setup slack falls from −1087.93 to −1116.53 ps and setup total negative slack changes from −686.06 to −742.27 ns. Hold slack drops from 75.57 to 61.33 ps. Capacitance violations increase from 51 to 57 on Ibex and from 21 to 23 on Salsa20. Neither increase is on a CTS buffer output. No maximum-slew violations are reported for B or R after extraction.')
p('As a retrospective sensitivity check we revert to B if the count of route markers, slew or capacitance violations increases, or if negative worst slack or total negative slack worsens for setup or hold. This rejects Ibex, Salsa20 and GCD. GCD’s setup total negative slack worsens by 3.18 ps despite an improvement in worst slack. Counting rejected edits as zero gain gives an 8.63% mean reduction. This screen needs both physical results and does not correct pre-existing violations.')
p('The screen counts electrical violations without weighting their magnitudes. It would accept a change that worsens a single capacitance excess while removing another. A production check should compare the affected pins and individual path slacks. We include per-stage reports so that this distinction can be examined.')
col(9)
sub('B. Runtime and power')
p('We repeated the two full-path searches from the common checkpoint, regenerating the parasitics and checking every edit list for equality. R uses 0.63–21.47 CPU seconds per design, including one preliminary global route, SPEF export, filtering and STA search. The median is 4.59 s. These are user plus system times on a two-vCPU Linux guest. They exclude CTS, final rerouting, extraction and any rollback comparison. Shared-machine wall times are unsuitable for a whole-flow speedup claim.')
p('The default activity propagation in the vectorless power report failed to converge for five of the eight R designs. We retain the clock-group estimates for inspection and draw no power-saving conclusion.')
h('VII. Scope and Conclusion')
p('The study covers one typical library corner, one placement per design and no hard macros. It does not address on-chip variation, signoff DRC, useful skew scheduling or independently optimized CTS engines. The data support a paired engineering comparison on this suite. They cannot establish general superiority over other synthesis methods.')
p('The strongest result is that a small set of internal substitutions can reduce extracted skew even when leaf changes stall. Global routing improves the decision on some designs but its average advantage over a matched placement search is negligible. Timing and electrical failures on individual circuits make a case for including data-path slack and load limits directly in future trial acceptance.')
put('refs',refs)
# PDF proof. Typeset the same text separately as a conference LaTeX source.
W,H=612,792
cw=249
def paragraph(t,y,size=10,ld=11.8,f='Reg',align=4,indent=10,after=1.7,x=0,width=cw,hanging=0,raw=False):
    style=ParagraphStyle('body',fontName=f,fontSize=size,leading=ld,alignment=align,firstLineIndent=indent,leftIndent=hanging,
        splitLongWords=1,spaceAfter=0,spaceBefore=0,allowWidows=1,allowOrphans=1)
    q=Paragraph(t if raw else escape(t),style)
    h=q.wrap(width,900)[1]
    if draw:q.drawOn(cv,x,y-h)
    return y-h-after
def render(idx,ld,space):
    global draw
    y=0
    for kind,args in cols[idx]:
        a=args[0]
        if kind=='p': y=paragraph(a,y,ld=ld,after=space)
        elif kind=='abstract':
            y=paragraph('<i>Abstract—</i>'+escape(a),y,size=9.15,ld=10.65,f='Bold',after=5,raw=True)
        elif kind=='keywords':
            y=paragraph('<i>Index Terms—</i>'+escape(a),y,size=9.15,ld=10.65,f='Bold',after=4,raw=True)
        elif kind=='h':y=paragraph(a.upper(),y-5,10.4,12.5,'Reg',1,0,5)
        elif kind=='sub':y=paragraph(a,y-3,10.1,12.5,'It',0,0,4)
        elif kind=='eq':
            if draw:
                ix=args[2]
                t=['','E(a, d) = mean<sub>i</sub> |(a<sub>i</sub> − μ<sub>a</sub>) − (d<sub>i</sub> − μ<sub>d</sub>)|.',
                     'J = S + 0.2 F + 0.1 T.',
                     'S′ &lt; S,   F′ ≤ F<sub>0</sub> + 1,   T′ ≤ T<sub>0</sub> + 0.5.'][ix] if ix<4 else 'g(X, Y) = 100 (1 − S<sub>Y</sub> / S<sub>X</sub>).'
                paragraph(t,y-5,size=10.5,ld=13,f='It',align=1,indent=0,raw=True,width=236)
                lab(cv,246,y-15,'(%d)'%ix,'Reg',10,'right')
            y-=25
        elif kind=='fig':
            if draw:[plot1,spatial,plot2][a-1](cv,y-151)
            y=paragraph('Fig. %d.  '%a+args[1],y-154,8.4,9.7,'Reg',4,0,7)
        elif kind=='table':
            i,cap,heads,data,xs=args
            y=paragraph('TABLE '+i,y-3,9.15,10.8,'Reg',1,0,2)
            y=paragraph(cap.upper(),y,8.7,10.5,'Reg',1,0,4)
            for j,row in enumerate([heads]+data):
                if draw and (j<=1 or row[0]=='Mean'):line(cv,0,y,248,y,'#222222',.65 if not j else .38)
                y-=9.4
                font='Bold' if not j or row[0]=='Mean' else 'Reg'
                for k,(x,t) in enumerate(zip(xs,row)):
                    if draw:
                        if k and x-fonts.stringWidth(t,font,8.8)<end+2:print('TABLE COLLISION',i,t,row)
                        lab(cv,x,y,t,font,8.8,'right' if k else 'left')
                    end=x if k else x+fonts.stringWidth(t,font,8.8)
                y-=3.1
            if draw:line(cv,0,y,248,y)
            y-=8
        elif kind=='algo':
            if draw:
                line(cv,0,y-1,249,y-1)
                lab(cv,2,y-13,'Algorithm 1.  Bounded path search','Bold',9.5)
                line(cv,0,y-18,249,y-18,lw=.35)
            y-=21
            for i,s in enumerate(a):
                if draw:
                    lab(cv,12,y-9,str(i+1),'Reg',8.2,'right')
                    lab(cv,19+(8 if s.startswith(' ') else 0),y-9,s.strip(),'Reg',9.3)
                y-=11.7
            if draw:line(cv,0,y-2,249,y-2)
            y-=9
        elif kind=='refs':
            y=paragraph('REFERENCES',y-4,10,12,'Reg',1,0,3)
            for i,s in enumerate(a):
                y=paragraph('[%d]   '%(i+1)+s,y,8.25,9.1,'Reg',4,-13.6,1.8,hanging=13.6)
    return -y
def pdf():
    global cv,draw
    cv=canvas.Canvas('preview.pdf' if preview else 'manuscript.pdf',pagesize=(W,H))
    cv.setTitle(title);cv.setAuthor('');cv.setCreator('');cv.setSubject('Clock network synthesis')
    for idx in range(10):
        if idx==0:
            lab(cv,306,720,'Routing Feedback and Internal Buffer Selection','Reg',23.6,'center')
            lab(cv,306,693,'for Post-CTS Skew Reduction','Reg',23.6,'center')
        start=665 if idx<2 else 741
        target=start-56
        draw=False
        h0=render(idx,11.65,1.7)
        values=[(11.65+q*.05,1.7+q*.065) for q in range(-15,21)]
        ld,space=min(values,key=lambda x:abs(render(idx,*x)-target))
        draw=True
        cv.saveState()
        cv.translate(49.5+idx%2*264,start)
        height=render(idx,ld,space)
        cv.restoreState()
        print(idx,'natural',round(h0),'target',target,'bottom',round(start-height),round(ld,2))
        if idx%2:cv.showPage()
    cv.save()
    for i,fn in enumerate([plot1,spatial,plot2]):
        c=canvas.Canvas('figure%d.pdf'%(i+1),pagesize=(249,149));c.setAuthor('');c.setTitle('Clock timing comparison')
        fn(c,0);c.showPage();c.save()
pdf()
def tex(t):
    swaps={'_':r'\_', '%':r'\%', '&':r'\&', '#':r'\#', 'μ':r'$\mu$', '−':r'$-$',
           '’':"'",'‘':"`",'“':"``",'”':"''",'–':'--','—':'---','≤':r'$\leq$', '×':r'$\times$'}
    return ''.join(swaps.get(ch,ch) for ch in t)
def latex():
    output=[r'''\documentclass[conference]{IEEEtran}
\usepackage{amsmath,graphicx,booktabs,url}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{microtype}
\title{'''+tex(title)+r'''}
\author{}
\begin{document}
\maketitle
\sloppy''']
    for col0 in cols:
        for kind,args in col0:
            t=args[0]
            if kind=='p':output.append(tex(t)+'\n')
            elif kind=='abstract':output.append(r'\begin{abstract}'+tex(t)+r'\end{abstract}')
            elif kind=='keywords':output.append(r'\begin{IEEEkeywords}'+tex(t)+r'\end{IEEEkeywords}')
            elif kind in ('h','sub'):
                output.append(('\\section{' if kind=='h' else '\\subsection{')+tex(t.split('. ',1)[1])+'}')
            elif kind=='eq':
                output.append(r'\begin{equation}'+args[1]+r'\end{equation}')
            elif kind=='fig':
                output.append(r'\begin{figure}[!ht]\centering\includegraphics[width=\linewidth]{figure%d.pdf}\caption{%s}\end{figure}'%(t,tex(args[1])))
            elif kind=='table':
                i,cap,head,data,_=args
                output.append(r'\begin{table}[!ht]\caption{%s}\centering\small\setlength{\tabcolsep}{2pt}\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}l%s}\toprule'%(tex(cap),'r'*(len(head)-1)))
                for j,row in enumerate([head]+data):
                    output.append(' & '.join(tex(z) for z in row)+r' \\')
                    if not j:output.append(r'\midrule')
                output.append(r'\bottomrule\end{tabular*}\end{table}')
            elif kind=='algo':
                output.append(r'\par\smallskip\noindent\begin{minipage}{\linewidth}\small\hrule\smallskip\textbf{Algorithm 1. Bounded path search}\par\smallskip\hrule\smallskip')
                for i,s in enumerate(t,1):
                    output.append(r'\noindent\makebox[1.4em][r]{%d}\quad '%i+(r'\quad ' if s.startswith(' ') else '')+tex(s.strip())+r'\par')
                output.append(r'\smallskip\hrule\end{minipage}\par\smallskip')
            elif kind=='refs':
                output.append(r'\begin{thebibliography}{99}')
                for i,s in enumerate(t,1):
                    output.append(r'\bibitem{r%d}'%i+tex(s).replace('https://openroad.readthedocs.io/en/latest/',r'\url{https://openroad.readthedocs.io/en/latest/}'))
                output.append(r'\end{thebibliography}')
    output.append(r'\end{document}')
    Path('manuscript.tex').write_text('\n'.join(output)+'\n')
if not preview:latex()
