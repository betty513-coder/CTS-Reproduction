"""Build the offline Chinese results reader, using physical results only."""
import csv,json,os
from pathlib import Path
from statistics import mean
os.chdir(Path(__file__).resolve().parent)
def read(n):
    with open('tables/'+n+'.csv') as f:return list(csv.DictReader(f))
def fmt(x):return f'{float(x):.2f}'
data=sorted(read('comparison'),key=lambda a:int(a['sinks']))
assert len(data)==8
short=['GCD','Divider','FIFO','AES','S38584','Dynamic Node','Salsa20','Ibex']
deltas=read('delta')
sel=read('selected')
for row in deltas:
    chosen=next(q for q in sel if (q['design'],q['method'])==(row['design'],row['method']))
    row['pin_fail']=chosen['reason']
    row['retained_pct']=chosen['gain_pct']
phys=read('physical')
for r,label in zip(data,short):
    n=r['design'];r['label']=label
    r['d']={d['method']:d for d in deltas if d['design']==n}
    r['base']=next(d for d in phys if d['design']==n and d['method']=='ref')
    r['checks']=[d for d in read('checks') if d['design']==n]
    r['prefix']=[d for d in read('prefixes') if d['design']==n]
    assert len(r['d'])==4
page="""<!doctype html>
<html lang="zh-Hans"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>时钟树局部优化 · 约束搜索实验</title>
<style>
:root{--ink:#112f3c;--sub:#4e6270;--paper:#f7f7f2;--rule:#cfdbda;--blue:#165b78;--teal:#076758;--orange:#9c3911}
*{box-sizing:border-box}body{margin:auto;padding:32px 5% 60px;max-width:1200px;font:16px/1.68 system-ui,"Noto Sans CJK SC",sans-serif;color:var(--ink);background:var(--paper);font-variant-numeric:tabular-nums}
h1{font-size:clamp(26px,4.3vw,42px);letter-spacing:-.03em;line-height:1.3;margin:14px 0}h2{font-size:22px;margin:32px 0 4px}p{margin:6px 0 13px;max-width:930px}.top{letter-spacing:.1em;color:var(--teal);font-weight:bold;font-size:13px;border-top:4px solid var(--teal);padding-top:15px}
.sub,small,footer{color:var(--sub);font-size:14px}
a{color:var(--blue);text-underline-offset:3px;margin-right:18px}
.row{display:flex;justify-content:space-between;align-items:end;gap:14px;flex-wrap:wrap}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:20px 0 10px}
button,select{border:1px solid #adbfbe;background:#fff;padding:8px 14px;border-radius:5px;color:var(--ink);cursor:pointer;font:inherit}
button[aria-pressed=true]{background:var(--ink);border-color:var(--ink);color:white}
.summary{background:#fff;display:grid;grid-template-columns:repeat(3,1fr);border-block:1px solid var(--rule)}
.summary div{padding:14px 20px}.summary b{display:block;color:var(--teal);font-size:34px;font-weight:630}.summary span{font-size:14px;color:var(--sub)}
.scroll{overflow-x:auto;margin:12px 0;background:white;border-top:2px solid var(--ink);border-bottom:1px solid var(--rule)}
table{width:100%;border-collapse:collapse;font-size:14px;text-align:right;white-space:nowrap}
td,th{padding:8px 12px;border-bottom:1px solid #e4ebe9}
td:first-child,th:first-child{text-align:left}th{font-size:13px;color:var(--sub);font-weight:640}
tr.sel{background:#e8f1ee}.select{cursor:pointer}.select:hover{background:#edf4f4}.name{background:transparent;border:none;padding:1px;color:var(--blue);font-weight:600;text-decoration:underline;text-underline-offset:3px}
.good{color:var(--teal)}.bad{color:var(--orange)}.active{font-weight:700;background:#f1f6f4}
.note{font-size:15px;margin-top:16px;border-left:3px solid var(--teal);padding:8px 15px;background:white}
.legend{font-size:14px;max-width:1000px}
footer{margin-top:28px;border-top:1px solid var(--rule);padding:16px 0}
@media(max-width:650px){body{padding:17px 4%}nav button{padding:6px 8px;font-size:14px}.summary div{padding:8px}.summary b{font-size:24px}.summary span{font-size:12px}td,th{padding:7px}h2{font-size:19px}}
</style></head><body>
<div class="top">ISEDA 2027　/　时钟树优化　·　第二轮实验</div>
<h1>缩小时钟偏斜，数据路径要付出多少代价？</h1>
<p>在 8 个 Nangate45 设计上，对比四种策略。S 在首个候选违反约束时停止，G 继续尝试下一项，H 额外允许两处修改相互补偿。每个设计共享同一份 CTS 布局，最终结果来自详细布线与 OpenRCX 提取。</p>
<div class="sub"><a href="paper/manuscript.pdf">匿名论文</a><a href="tables/comparison.csv">实验主表</a><a href="tables/delta.csv">时序与违规变化</a><a href="tables/checks.csv">候选决策</a><a href="tables/selected.csv">最终保留方案</a><a href="README.md">复现说明</a></div>
<nav id="tabs"><button data-m="R">R　只优化时钟</button><button data-m="S">S　首个失败即停</button><button data-m="G">G　拒绝后继续</button><button data-m="H">H　增加双点补偿</button></nav>
<div class="summary" id="summary"></div>
<p id="tell" class="note"></p>
<h2>详细布线后，各电路改善了多少？</h2>
<p class="legend">B 为原始时钟树。下表四列偏斜均为上升沿最大与最小到达时间之差，单位为 ps。点击电路名查看时序。降幅为正表示改善。</p>
<div class="scroll"><table><thead><tr><th>电路</th><th>时钟引脚</th><th>B</th><th>R</th><th>S</th><th>G</th><th>H</th><th>选中策略降幅</th><th>替换数</th><th>最终检查</th></tr></thead><tbody id="main"></tbody></table></div>
<p class="sub">逐电路等权平均。最终检查对照 B，要求建立与保持的负裕量、总负裕量和布线标记数不恶化，且逐引脚核对转换时间与电容违规。修改后还须改善偏斜并满足时钟门槛。回退值需要两份最终布线结果，未消除已有的违规。</p>
<div class="row"><h2 id="detail"></h2><select aria-label="选择电路" id="design"></select></div>
<p class="legend">下表均为相对 B 的变化。固定全局布线寄生参数用于搜索，固定详细布线寄生参数用于事后回放，最终结果来自实际物理实现。裕量或 TNS 的正变化表示改善。</p>
<div class="scroll"><table><thead><tr><th>指标</th><th>原始 B</th><th>估计变化</th><th>固定布线回放变化</th><th>重新布线后变化</th></tr></thead><tbody id="metric"></tbody></table></div>
<div class="note" id="risk"></div>
<h2>G 与 H 的候选记录</h2>
<p class="legend">候选按时钟目标从优到劣依次检查。每轮遇到第一项通过就停止。S 在首次拒绝时停止。下表仅列 G 与 H 进入完整约束检查的候选，裕量是搜索阶段的估计值。双点搜索仅在第一轮有候选且全部被拒绝时执行。</p>
<div class="scroll"><table><thead><tr><th>阶段</th><th>缓冲器</th><th>替换为</th><th>建立裕量变化 / ps</th><th>建立 TNS 变化 / ps</th><th>决策</th></tr></thead><tbody id="choices"></tbody></table></div>
<p id="explain" class="sub"></p>
<footer>单时钟、单布局、Nangate45 典型角，无硬宏。复用了完全相同的编辑清单对应的布线结果。所示数据不构成签核，功耗传播存在未收敛案例。双点补偿只在一个设计上找到可接受的组合。</footer>
<script>
const ds=DATAPLACEHOLDER,$=k=>document.getElementById(k),f=(x,k=2)=>Number(x).toFixed(k),sum=a=>a.reduce((x,y)=>x+Number(y),0),avg=a=>sum(a)/a.length;
const names={setup_ws:'最差建立裕量',setup_tns:'建立 TNS',hold_ws:'最差保持裕量',hold_tns:'保持 TNS',max_capacitance:'电容违规',max_slew:'转换时间违规',cap:'电容违规',slew:'转换时间违规',drc:'布线违规'};
const cn=t=>t.split('|').map(s=>names[s]||s).join('、');
let m='S';
$('design').innerHTML=ds.map((a,i)=>'<option value="'+i+'">'+a.label+'</option>').join('');$('design').value='7';
function change(){
 const i=+$('design').value,r=ds[i],v=r.d[m];
 for(let b of $('tabs').children)b.setAttribute('aria-pressed',b.dataset.m===m);
 const all=ds.map(x=>x.d[m]),failed=ds.filter(x=>x.d[m].pin_fail).map(x=>x.label);
 $('summary').innerHTML=[['平均偏斜降幅',f(avg(all.map(x=>x.gain_pct)))+'%'],['事后回退后的平均降幅',f(avg(all.map(x=>x.retained_pct)))+'%'],['缓冲器替换总数',sum(all.map(x=>x.edits))]].map(([t,z])=>'<div><span>'+t+'</span><b>'+z+'</b></div>').join('');
 $('tell').textContent='策略 '+m+' 有 '+all.filter(x=>+x.gain_pct>0).length+' 个设计降低了偏斜。'+(failed.length?'按最终检查需要回退的设计有 '+failed.join('、')+'。':'按最终检查全部保留。')+' 搜索时只使用布线估计，实际布线可能改变信号线和时钟线的寄生参数。';
 $('main').innerHTML=ds.map((a,j)=>{let z=a.d[m];return '<tr class="select '+(i===j?'sel':'')+'" data-i="'+j+'"><td><button class="name">'+a.label+'</button></td><td>'+a.sinks+'</td>'+['B','R','S','G','H'].map(t=>'<td class="'+(m===t?'active':'')+'">'+f(a[t],3)+'</td>').join('')+'<td class="'+(+z.gain_pct<0?'bad':'good')+'">'+f(z.gain_pct)+'%</td><td>'+z.edits+'</td><td>'+(z.pin_fail?'<span class="bad">回退</span>':+z.edits?'保留':'未改动')+'</td></tr>'}).join('');
 $('detail').textContent=r.label+'　/　策略 '+m;
 $('metric').innerHTML=[['skew','上升沿偏斜'],...['setup_ws','setup_tns','hold_ws','hold_tns'].map(k=>[k,names[k]])].map(([k,t])=>{
 let denom=k.endsWith('tns')?1000:1;
 return '<tr><td>'+t+' / '+(denom==1?'ps':'ns')+'</td><td>'+f(r.base[k]/denom,3)+'</td>'+[v['est_'+k+'_delta'],v['replay_'+k+'_delta'],k==='skew'?+v.skew_ps-r.B:v[k+'_delta']].map(x=>'<td class="'+((k==='skew'?1:-1)*x>0.0001?'bad':'')+'">'+f(x/denom,4)+'</td>').join('')+'</tr>'}).join('');
 $('risk').textContent=(v.pin_fail?'最终检查发现'+cn(v.pin_fail)+'恶化。':'通过相对基线的最终检查。')+'最大电容违规引脚新增 '+v.max_capacitance_new+' 个，消除 '+v.max_capacitance_removed+' 个，原违规中有 '+v.max_capacitance_worse+' 个加重。新增建立负裕量端点 '+v.setup_new+' 个，消除 '+v.setup_removed+' 个。';
 const a=r.prefix[0];
 $('choices').innerHTML=r.checks.map(x=>'<tr><td>'+(x.method==='pair'?'双点':'单点')+' · '+x.step+'</td><td>'+x.buf.split(',').join('<br>')+'</td><td>'+x.cell.split(',').join('<br>')+'</td><td>'+f(x.setup_ws-a.setup_ws,3)+'</td><td>'+f(x.setup_tns-a.setup_tns,3)+'</td><td>'+(x.decision==='accept'?'<span class="good">接受</span>':'<span class="bad">拒绝 · '+cn(x.decision)+'</span>')+'</td></tr>').join('')||'<tr><td colspan="6">没有通过时钟条件的候选。</td></tr>';
 $('explain').textContent=r.label==='Salsa20'?'第一处降低偏斜，第二处补偿建立 TNS。两处修改一起评估。':r.label==='GCD'?'另外检查了 12 个双点组合，没有一个通过时钟条件。':'列表展示 G 和 H 的试探，S 在首个拒绝处停止，R 不执行完整约束筛选。';
}
$('tabs').onclick=e=>{if(e.target.dataset.m){m=e.target.dataset.m;change()}};
$('design').onchange=change;$('main').onclick=e=>{const tr=e.target.closest('tr');if(tr){$('design').value=tr.dataset.i;change()}};change();
</script></body></html>"""
Path('report.html').write_text(page.replace('DATAPLACEHOLDER',json.dumps(data,ensure_ascii=False).replace('</','<\\/')))
