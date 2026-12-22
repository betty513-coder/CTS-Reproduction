"""Generate the offline Chinese experiment reader with no external dependencies."""
import json
from analyze import *
def read(name):
    return list(csv.DictReader(open('tables/'+name+'.csv')))
r=read('comparison')
s=read('all_stages')
mot=read('motivation')
data=[]
for n in ['gcd','snitch_serial_divider','fifo_v3','aes_cipher_top','s38584','dynamic_node_top_wrap','salsa20','ibex_core']:
    v=next(x for x in r if x['design']==n)
    v['label']=labels[n]
    v['mo']=next(x for x in mot if x['design']==n)
    v['values']={k:next(x for x in s if x['design']==n and x['method']==m and x['stage']=='drt') for k,m in zip('BLPR',['ref','leafopt','placeopt','routeopt'])}
    data.append(v)
page="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>时钟树局部修复 · ISEDA 2027 实验记录</title>
<style>
*{box-sizing:border-box}body{margin:auto;padding:40px 5% 64px;max-width:1180px;color:#182c3b;background:#f8f8f4;font:16px/1.7 system-ui,"Noto Sans CJK SC",sans-serif;font-variant-numeric:tabular-nums}
h1{font-size:clamp(28px,4vw,43px);letter-spacing:-.04em;margin:6px 0 14px}h2{font-size:22px;margin:36px 0 12px}p{max-width:62em;margin:9px 0}.tag{color:#166762;letter-spacing:.11em;font-size:13px;font-weight:700}a{color:#005b72;text-underline-offset:4px}
.bars{display:flex;flex-wrap:wrap;margin:25px 0 24px;border-block:1px solid #bac6c7;padding:16px 0;gap:24px}.bars div{flex:1 0 185px;color:#4c5c66;font-size:14px}.bars b{display:block;color:#046a61;font-size:31px;line-height:1.35}
.scroll{overflow:auto;background:white;border-block:1px solid #bbc7ca;margin:13px 0}table{width:100%;font-size:14px;border-collapse:collapse;white-space:nowrap}
td,th{padding:8px 11px;text-align:right;border-bottom:1px solid #e4eaeb}th{background:#eff4f3;color:#153e46}
td:first-child,th:first-child{text-align:left;font-weight:600}caption{text-align:left}tr.sel td{background:#eaf5f3}
button,select{font:inherit;border:1px solid #85a7aa;padding:5px 10px;border-radius:4px;cursor:pointer;background:#fff;color:#11485a}
button.pick{border:0;padding:0;text-decoration:underline;text-underline-offset:3px;background:transparent}
.good{color:#006353}.bad{color:#a83d22}.muted,footer{color:#52626a;font-size:14px}.risk{border-left:3px solid #b65c21;padding:5px 17px;background:#fff4e7;margin:16px 0}
.track{position:relative;width:180px;height:12px;background:linear-gradient(to right,transparent 29.7%,#93a4a7 29.7%,#93a4a7 30.3%,transparent 30.3%)}
.track i{position:absolute;top:2px;height:8px;background:#11796f}.track i.minus{background:#b15432}
.links{display:flex;gap:18px;flex-wrap:wrap}footer{border-top:1px solid #bfcaca;padding-top:18px;margin-top:35px}
@media print{body{padding:0}h2{break-after:avoid}.scroll{break-inside:avoid}td,th{padding:5px;font-size:10px}.track{width:75px}button{border:0}}
</style>
<div class="tag">ISEDA 2027　/　CLOCK NETWORK SYNTHESIS　/　NANGATE45</div>
<h1>时钟树局部修复的收益来自哪里？</h1>
<p>在这 8 个设计中，允许调整上层缓冲器比仅调整叶节点更有效。全局布线估计和布局估计各有胜负，尚无证据表明前者普遍更好。</p>
<div class="bars"><div><b>20.41%</b>全路径搜索，使用全局布线估计</div><div><b>20.12%</b>全路径搜索，使用布局估计</div><div><b>8.18%</b>仅改叶节点，使用全局布线估计</div><div><b>8.63%</b>全局布线版经事后筛选的降幅</div></div>
<p class="muted">以上为相对原始 CTS 的逐电路偏斜降幅算术平均值。8 个设计等权，包含未改动和回退样本。32 个逻辑配置对应 24 次不同的物理实现，覆盖 12,140 个时钟接收端。</p>
<div class="links"><a href="paper/manuscript.pdf">匿名英文稿</a><a href="tables/comparison.csv">对比表 CSV</a><a href="tables/all_stages.csv">全阶段指标</a><a href="tables/branches.csv">分支数据</a><a href="README.md">复现说明</a></div>
<h2>详细布线后的上升沿偏斜</h2>
<p>B 保留原始时钟树。L 只能改叶节点，P 和 R 都能改最早和最晚路径上的非根缓冲器。L、R 用全局布线估计，P 用布局估计。偏斜取全树最晚减最早到达时间，单位为 ps。</p>
<label>计算 R 相对 <select id="control"><option value="B">B 原始 CTS</option><option value="P">P 布局引导</option><option value="L">L 仅改叶节点</option></select> 的降幅</label>
<div class="scroll"><table><thead><tr><th>设计</th><th>接收端</th><th>B</th><th>L</th><th>P</th><th>R</th><th>改动数 R</th><th>降幅</th><th style="text-align:left">左侧变差，右侧改善</th></tr></thead><tbody id="main"></tbody></table></div>
<p id="summary"></p>
<h2>查看单个设计</h2>
<label>选择设计 <select id="design"></select></label>
<p id="detail"></p>
<div class="scroll"><table><thead><tr><th>指标</th><th>B</th><th>L</th><th>P</th><th>R</th></tr></thead><tbody id="metrics"></tbody></table></div>
<p id="warning" class="risk"></p>
<p class="muted">最差裕量是实际的最差 slack，正数表示有余量。建立 TNS 单位为 ns。路径对偏斜保留 OpenSTA 报告的符号。时钟功耗为无向量估计，星号标记出现活动率迭代未收敛警告的配置。详细布线零标记不代表时序、电气或代工厂签核通过。</p>
<h2>如何解读结果</h2>
<p><b>布线反馈的独立作用有限。</b> R 比 P 的平均绝对偏斜低约 0.11 ps，但逐设计相对降幅平均为 −0.15%。两种计算方式对不同规模偏斜的权重不同。Salsa20 上 P 优于 R 约 2.34 ps，Ibex 上 R 优于 P 约 1.79 ps。</p>
<p><b>改动位置很重要。</b> R 共替换 38 个缓冲器，其中 24 个位于叶节点之上。Dynamic Node 只改了 5 个上层缓冲器，偏斜从 29.77 ps 降至 23.22 ps。L 在同一个设计上没有找到可接受的单次替换。</p>
<p><b>时序代价需要单独检查。</b> Ibex 的最差建立裕量恶化 28.60 ps，最大电容违规增加 6 项。Salsa20 增加 2 项。把负裕量、TNS 或违规数量变差的设计回退到 B 后，GCD、Ibex、Salsa20 三个设计被回退。这个筛选需要先得到两套布线结果，属于事后分析。</p>
<footer>实测范围限定为 Nangate45 典型角、单布局、单时钟、无硬宏。没有验证跨工艺、跨布局种子、商业签核或显式拥塞预测。论文按局部缓冲器替换与受控对比研究撰写。</footer>
<script>
const data=DATAHERE;
const $=id=>document.getElementById(id),fmt=(v,d=2)=>Number(v).toFixed(d);
const fields=[['最大到达时间 / ps','max_ps'],['上升沿偏斜 / ps','skew',3],['下降沿偏斜 / ps','fall_skew'],['建立路径对偏斜 / ps','setup_pair_signed'],['建立最差裕量 / ps','setup_ws'],['建立 TNS / ns','setup_tns',3],['保持最差裕量 / ps','hold_ws'],['时钟缓冲器','buffers',0],['替换数量','edits',0],['时钟线长 / μm','wire_um'],['时钟功耗 / mW','clock_mw',4],['最大电容违规','max_capacitance_rows',0],['最大转换时间违规','max_slew_rows',0],['布线标记数','drc',0]];
$('design').innerHTML=data.map((r,i)=>'<option value="'+i+'">'+r.label+'</option>').join('');$('design').value='5';
function update(){
 let key=$('control').value,sum=0,chosen=+$('design').value;
 $('main').innerHTML=data.map((r,i)=>{
  let v=100*(1-r.R/r[key]);sum+=v;
  return '<tr class="'+(chosen===i?'sel':'')+'"><td><button class="pick" data-i="'+i+'">'+r.label+'</button></td><td>'+r.sinks+'</td>'+['B','L','P','R'].map(x=>'<td>'+fmt(r[x],3)+'</td>').join('')+'<td>'+r.R_edits+'</td><td class="'+(v<0?'bad':'good')+'">'+fmt(v)+'%</td><td><div class="track"><i class="'+(v<0?'minus':'')+'" style="left:'+(30+Math.min(v,0))+'%;width:'+Math.abs(v)+'%"></i></div></td></tr>'}).join('');
 $('summary').textContent='R 相对 '+key+' 的逐电路降幅平均为 '+fmt(sum/data.length)+'%。点击电路名可以查看各项指标。';
 const r=data[chosen],mo=r.mo;
 $('detail').textContent=r.label+' 的原始偏斜从 CTS 阶段的 '+fmt(mo.cts)+' ps 变为全局布线后的 '+fmt(mo.grt)+' ps，详细布线提取后为 '+fmt(mo.drt)+' ps。';
 $('metrics').innerHTML=fields.map(([title,k,d=2])=>'<tr><td>'+title+'</td>'+['B','L','P','R'].map(x=>'<td>'+fmt(r.values[x][k]/(k=='setup_tns'?1000:1),d)+(k=='clock_mw'&&r.values[x].power_warning=='1'?' *':'')+'</td>').join('')+'</tr>').join('');
 let reasons={setup_ws:'建立最差负裕量',setup_tns:'建立总负裕量',max_capacitance_rows:'电容违规数'};
 $('warning').textContent=r.guard_failed?r.guard_failed.split('|').map(k=>reasons[k]||k).join('、')+'恶化，事后筛选会回退到原始时钟树。':'事后筛选保留 R 的结果。此检查仅判断相对基线的变化。';
}
$('main').onclick=e=>{if(e.target.dataset.i!==undefined){$('design').value=e.target.dataset.i;update()}};
$('control').onchange=update;$('design').onchange=update;update();
</script></html>"""
Path('report.html').write_text(page.replace('DATAHERE',json.dumps(data,ensure_ascii=False)))
