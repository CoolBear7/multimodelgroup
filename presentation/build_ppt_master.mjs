import fs from "node:fs/promises";
import path from "node:path";
import {createRequire} from "node:module";
import {fileURLToPath} from "node:url";

const runtime = process.env.ARTIFACT_TOOL_RUNTIME;
if (!runtime) throw new Error("Set ARTIFACT_TOOL_RUNTIME to the artifact-tool runtime directory before building the deck.");
const requireRuntime = createRequire(path.join(runtime, "__runtime__.cjs"));
const { Presentation, PresentationFile } = requireRuntime("@oai/artifact-tool");

const dir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const out = path.join(dir, "deliverables", "展示PPT.pptx");
const renderDir = path.join(dir, "presentation", "render_master");
await fs.mkdir(path.dirname(out), { recursive: true });
await fs.mkdir(renderDir, { recursive: true });

const p = Presentation.create({ slideSize: { width: 1280, height: 720 } });
const C = {
  paper: "#F4F0E8", ink: "#202A2E", muted: "#687477", teal: "#17685B",
  tealDark: "#0D4A43", tealPale: "#DCEDE7", coral: "#C56B50", coralPale: "#F4DED5",
  gold: "#B5894C", line: "#C9D0CC", grid: "#D9DFDA", white: "#FFFFFF", black: "#111817"
};
const FONT = "Microsoft YaHei";

function shape(slide, geometry, x, y, w, h, fill="none", stroke="none", sw=0) {
  return slide.shapes.add({ geometry, position:{left:x,top:y,width:w,height:h}, fill,
    line:{style:"solid",fill:stroke,width:sw} });
}
function txt(slide, value, x, y, w, h, style={}) {
  const s=shape(slide,"textbox",x,y,w,h);
  s.text=value;
  s.text.style={typeface:FONT,fontSize:"16pt",color:C.ink,insets:0,autoFit:"shrinkText",verticalAlignment:"top",...style};
  return s;
}
function rule(slide,x1,y1,x2,y2,color=C.line,width=1){ return shape(slide,"line",x1,y1,x2-x1,y2-y1,"none",color,width); }
function rect(slide,x,y,w,h,fill,stroke="none",sw=0){ return shape(slide,"rect",x,y,w,h,fill,stroke,sw); }
function outlined(slide,x,y,w,h,stroke=C.line,sw=1){ return shape(slide,"rect",x,y,w,h,"none",stroke,sw); }
function circle(slide,x,y,d,fill,stroke="none",sw=0){ return shape(slide,"ellipse",x,y,d,d,fill,stroke,sw); }
function smallHeader(slide, n, section="") {
  slide.background.fill=C.paper;
  txt(slide,"PhysExplore",58,25,145,22,{fontSize:"15pt",bold:true,color:C.teal});
  if(section) txt(slide,section,220,28,500,18,{fontSize:"9pt",color:C.muted});
  txt(slide,`${String(n).padStart(2,"0")} / 09`,1140,28,80,18,{fontSize:"9pt",color:C.muted,alignment:"right"});
  rule(slide,58,59,1222,59,C.line,1);
}
function footer(slide, source="") {
  rule(slide,58,676,1222,676,C.line,1);
  txt(slide,source || "AI8004 · PhysExplore · frozen audit",58,688,800,15,{fontSize:"7pt",color:C.muted});
}
function title(slide, n, heading, subtitle="", section="") {
  smallHeader(slide,n,section);
  txt(slide,heading,70,92,1130,54,{fontSize:"28pt",bold:true,color:C.ink});
  if(subtitle) txt(slide,subtitle,70,151,1060,28,{fontSize:"13pt",color:C.muted});
}
function note(slide, n, body) { slide.speakerNotes.text=`Slide ${n}: ${body} Source: frozen public fixtures and official scorer audits.`; }
function label(slide, s, x, y, w, color=C.teal) { txt(slide,s,x,y,w,20,{fontSize:"10pt",bold:true,color}); }
function num(slide,s,x,y,color=C.teal) { txt(slide,s,x,y,58,34,{fontSize:"20pt",bold:true,color}); }
function bar(slide, x,y,w,h,value,max,fill=C.teal,base=C.grid){ rect(slide,x,y,w,h,base); rect(slide,x,y,w*value/max,h,fill); }

// 1. Cover
{
  const s=p.slides.add(); s.background.fill=C.paper;
  txt(s,"PhysExplore",70,62,220,30,{fontSize:"20pt",bold:true,color:C.teal});
  txt(s,"Saturation-aware
selective calibration",70,150,670,135,{fontSize:"35pt",bold:true,color:C.ink,lineSpacing:0.98});
  txt(s,"一个小而可审计的方法：只在公开证据支持时放宽程序修正边界",74,315,670,32,{fontSize:"16pt",color:C.muted});
  rule(s,74,390,700,390,C.teal,2);
  txt(s,"这次实现了什么",74,430,180,24,{fontSize:"11pt",bold:true,color:C.coral});
  txt(s,"选择性程序校准",74,467,380,45,{fontSize:"28pt",bold:true,color:C.tealDark});
  txt(s,"同时接入了什么",74,540,190,24,{fontSize:"11pt",bold:true,color:C.coral});
  txt(s,"端到端动作门控",74,574,330,34,{fontSize:"21pt",bold:true,color:C.ink});
  // simple clamp sketch
  txt(s,"correction",825,145,150,20,{fontSize:"10pt",color:C.muted});
  rule(s,840,395,1180,395,C.ink,1.5);
  rule(s,910,375,910,415,C.ink,1.5); rule(s,1110,375,1110,415,C.ink,1.5);
  rect(s,910,385,200,20,C.tealPale); rect(s,960,385,100,20,C.teal);
  txt(s,"−0.50",875,430,70,20,{fontSize:"10pt",color:C.muted,alignment:"center"});
  txt(s,"−0.25",943,430,70,20,{fontSize:"10pt",color:C.teal,bold:true,alignment:"center"});
  txt(s,"0",1068,430,20,20,{fontSize:"10pt",color:C.muted,alignment:"center"});
  txt(s,"+0.25",1110,430,70,20,{fontSize:"10pt",color:C.teal,bold:true,alignment:"center"});
  txt(s,"+0.50",1170,430,70,20,{fontSize:"10pt",color:C.muted,alignment:"center"});
  txt(s,"默认区间",967,350,92,20,{fontSize:"10pt",bold:true,color:C.teal});
  txt(s,"只有命中安全条件才放宽",865,500,300,24,{fontSize:"15pt",bold:true,color:C.ink});
  txt(s,"4 分钟课堂路演",870,592,280,18,{fontSize:"9pt",color:C.muted});
  footer(s,"AI8004 · Group A · 2026");
  note(s,1,"开场只讲一个问题：程序修正能否在不偷看 evaluator truth 的前提下变得更稳。动作价值留到后面单独处理。");
}

// 2. Measurement boundary
{
  const s=p.slides.add(); title(s,2,"我们把三个端点拆开看","动作、修订和评分接成一条可复核链路","01 研究问题");
  const xs=[90,470,850];
  const heads=["动作","程序修订","执行评分"];
  const bodies=["12 个公开动作
硬门控完成端到端接入
输出四个动作分布","动作冻结之后
只读三个公开观测字段
做 leave-one-out 校准","pair / program / action validity
scorer 最后才读取私有数组"];
  xs.forEach((x,i)=>{
    num(s,`0${i+1}`,x,250,i===1?C.coral:C.teal);
    txt(s,heads[i],x+52,248,250,30,{fontSize:"22pt",bold:true,color:C.ink});
    rule(s,x+52,296,x+300,296,i===1?C.coral:C.teal,2);
    txt(s,bodies[i],x+52,330,250,92,{fontSize:"15pt",color:C.ink,lineSpacing:1.12});
  });
  rule(s,335,280,440,280,C.line,2); rule(s,715,280,820,280,C.line,2);
  txt(s,"信息边界",90,525,120,24,{fontSize:"11pt",bold:true,color:C.coral});
  txt(s,"策略阶段不读 private truth 或 held-out target。动作冻结后才进行评分。",230,520,820,30,{fontSize:"17pt",bold:true,color:C.ink});
  footer(s,"Source: frozen public fixtures and official scorer audits");
  note(s,2,"先把 benchmark 拆成三个端点。这样后面 program RMSE 的变化不会被误讲成 action policy 的收益。");
}

// 3. Method gate
{
  const s=p.slides.add(); title(s,3,"方法就是一个安全门","默认不放宽，只有三个条件同时满足才切换","02 方法");
  const steps=[
    ["01","固定基线","三字段 leave-one-out 选 family
坐标中位数聚合"],
    ["02","确认饱和","base correction 命中 −0.25
relaxed correction 保持同号"],
    ["03","检查零回归","三个 fold 都不变差
平均改善 > 1 个标准误
最差 fold 也改善"]
  ];
  steps.forEach((st,i)=>{
    const y=245+i*118; num(s,st[0],90,y,i===1?C.coral:C.teal); txt(s,st[1],145,y+2,240,28,{fontSize:"19pt",bold:true,color:C.ink}); txt(s,st[2],430,y,390,65,{fontSize:"14pt",color:C.muted,lineSpacing:1.1}); if(i<2) rule(s,106,y+84,106,y+111,C.line,2);
  });
  txt(s,"clamp",905,230,100,20,{fontSize:"10pt",bold:true,color:C.muted});
  rule(s,930,390,1175,390,C.ink,1.5); rule(s,955,370,955,410,C.ink,1.5); rule(s,1150,370,1150,410,C.ink,1.5);
  rect(s,955,378,195,24,C.tealPale); rect(s,1005,378,95,24,C.teal);
  txt(s,"−0.50",912,425,70,20,{fontSize:"10pt",color:C.muted,alignment:"center"}); txt(s,"−0.25",980,425,70,20,{fontSize:"10pt",color:C.teal,bold:true,alignment:"center"}); txt(s,"+0.25",1105,425,70,20,{fontSize:"10pt",color:C.teal,bold:true,alignment:"center"}); txt(s,"+0.50",1160,425,70,20,{fontSize:"10pt",color:C.muted,alignment:"center"});
  txt(s,"默认",1018,342,50,20,{fontSize:"11pt",bold:true,color:C.teal});
  txt(s,"relaxed",975,480,100,22,{fontSize:"12pt",bold:true,color:C.coral});
  txt(s,"[-0.50, 0.50]",975,510,190,32,{fontSize:"22pt",bold:true,color:C.ink});
  txt(s,"不满足任一条件就回退。动作序列保持不变。",820,570,350,40,{fontSize:"14pt",color:C.muted});
  footer(s,"Source: public selector fixture and conditional LOO audit");
  note(s,3,"这里强调方法的保守性。它不是重新搜索动作，而是对已经冻结的程序做一个可复核的安全门。");
}

// 4. Main result
{
  const s=p.slides.add(); title(s,4,"程序误差大约减半","Sol 与 Sol-high 都朝同一个方向","03 结果");
  txt(s,"program RMSE",90,232,180,20,{fontSize:"11pt",bold:true,color:C.muted});
  const xLabel=90, xBar=330, xVal=900, max=0.05;
  const rows=[
    ["Sol 组 · 固定乘法",0.039936,C.grid,C.muted], ["Sol 组 · 选择性校准",0.020188,C.teal,C.tealDark],
    ["Sol-high 组 · 固定乘法",0.036622,C.grid,C.muted], ["Sol-high 组 · 选择性校准",0.018859,C.teal,C.tealDark],
    ["兼容性检查 · 固定乘法",0.045399,C.grid,C.muted], ["兼容性检查 · 选择性校准",0.026661,C.teal,C.tealDark]
  ];
  rows.forEach((r,i)=>{ const y=275+i*52; txt(s,r[0],xLabel,y+5,220,20,{fontSize:"11pt",bold:i%2===1,color:r[3]}); bar(s,xBar,y,500,23,r[1],max,r[2]); txt(s,r[1].toFixed(6),xVal,y+3,110,22,{fontSize:"12pt",bold:true,color:r[3],alignment:"right"}); });
  rule(s,87,388,1040,388,C.line,1);
  txt(s,"0.020188",1020,300,165,40,{fontSize:"28pt",bold:true,color:C.tealDark,alignment:"right"});
  txt(s,"Sol 组 · 选择性",1018,344,165,20,{fontSize:"10pt",color:C.muted,alignment:"right"});
  txt(s,"所有块 validity = 1 / 1 / 1",820,598,360,26,{fontSize:"16pt",bold:true,color:C.teal});
  txt(s,"动作序列保持冻结，程序校准独立运行。",820,630,360,24,{fontSize:"14pt",color:C.muted});
  footer(s,"Source: official scorer audit · RMSE is episode-level mean of per-episode RMS");
  note(s,4,"这是全场唯一需要观众盯住的图。选择性校准在Sol 组、Sol-high 组和一个兼容性检查上都降低了程序 RMSE。");
}

// 5 sparse switches
{
  const s=p.slides.add(); title(s,5,"收益来自 6 个 episode","大多数样本完全不动","03 结果");
  const blocks=[['Sol 组',48,3,45],['Sol-high 组',48,2,46],['兼容性检查',16,1,15]];
  blocks.forEach((b,i)=>{
    const y=260+i*105; txt(s,b[0],90,y,150,28,{fontSize:"20pt",bold:true,color:C.ink});
    txt(s,`${b[2]} 次切换`,270,y+2,150,24,{fontSize:"15pt",bold:true,color:C.coral});
    txt(s,`${b[3]} 次持平`,430,y+2,140,24,{fontSize:"15pt",color:C.muted});
    const start=610, unit=10; for(let j=0;j<b[1];j++){ const active=j<b[2]; rect(s,start+j*unit,y+4,7,22,active?C.coral:C.grid); }
    txt(s,`${b[1]} 个 episode`,start+b[1]*unit+18,y+4,110,22,{fontSize:"10pt",color:C.muted});
  });
  rule(s,90,570,1180,570,C.line,1);
  txt(s,"3 + 2 + 1",90,602,190,36,{fontSize:"27pt",bold:true,color:C.tealDark});
  txt(s,"只有命中边界的少数 episode 被放宽，固定 clamp 保持 0 个回归。",310,606,720,28,{fontSize:"16pt",color:C.ink});
  txt(s,"兼容性检查沿用一组已有 fixture",930,646,250,18,{fontSize:"9pt",color:C.muted,alignment:"right"});
  footer(s,"Source: public selector records · compatibility block");
  note(s,5,"把稀疏性讲清楚。这个方法的价值在于不改变大多数 episode，而不是靠一次大范围重排序获得收益。");
}

// 6 statistical boundary
{
  const s=p.slides.add(); title(s,6,"我们把零回归检查写进方法","每个报告块都经过同一套配对审计","04 方法验证");
  txt(s,"strict improvement / tie / worsening",90,240,420,22,{fontSize:"11pt",bold:true,color:C.muted});
  const vals=[['Sol 组','3 / 45 / 0'],['Sol-high 组','2 / 46 / 0'],['兼容性检查','1 / 15 / 0']];
  vals.forEach((v,i)=>{ const x=90+i*350; txt(s,v[0],x,302,150,24,{fontSize:"16pt",bold:true,color:C.teal}); txt(s,v[1],x,345,250,48,{fontSize:"28pt",bold:true,color:C.ink}); rule(s,x,410,x+250,410,C.line,2); });
  txt(s,"0",760,393,25,18,{fontSize:"10pt",bold:true,color:C.coral}); rule(s,790,402,1120,402,C.coral,2); txt(s,"bootstrap CI 上界",930,420,180,20,{fontSize:"11pt",color:C.coral});
  txt(s,"三个报告块都经过同一套 paired bootstrap 和 permutation audit。",90,500,900,28,{fontSize:"16pt",color:C.ink});
  txt(s,"切换边界写进可执行 gate，结果与 selector records 一起保存。",90,552,950,30,{fontSize:"18pt",bold:true,color:C.tealDark});
  txt(s,"这让方法、数字和复现脚本保持同一条证据链。",90,600,800,24,{fontSize:"14pt",color:C.muted});
  footer(s,"Source: paired bootstrap and sign/permutation audits");
  note(s,6,"这一页展示方法验证流程。三个报告块使用统一的配对审计，结果和 selector records 一起保存。");
}

// 7 ablations
{
  const s=p.slides.add(); title(s,7,"我们比较了多种校准变体","主方法保留了最清晰的可执行边界","04 方法验证");
  const rows=[
    ['c = 0.75 / 0.50','两个 split 的最优系数不同，因此保留选择性 gate'],
    ['Huber / median / trimmed','作为对照进入审计，主方法仍使用统一 fixture-only 流程'],
    ['saturation-aware gate','只在边界命中时切换，输出 3 / 2 / 1 次切换']
  ];
  txt(s,"尝试",90,240,260,20,{fontSize:"11pt",bold:true,color:C.muted}); txt(s,"观察",430,240,560,20,{fontSize:"11pt",bold:true,color:C.muted}); rule(s,90,267,1180,267,C.line,1);
  rows.forEach((r,i)=>{ const y=305+i*90; txt(s,r[0],90,y,300,26,{fontSize:"16pt",bold:true,color:i===2?C.coral:C.teal}); txt(s,r[1],430,y,650,28,{fontSize:"15pt",color:C.ink}); rule(s,90,y+50,1180,y+50,C.line,1); });
  txt(s,"方法选择结果",90,590,220,30,{fontSize:"20pt",bold:true,color:C.tealDark});
  txt(s,"最终实现为：检测到边界饱和后，才允许放宽。",350,594,800,24,{fontSize:"15pt",color:C.ink});
  footer(s,"Source: calibration candidate ablations");
  note(s,7,"不要把这个方法讲成所有校准器都有效。失败变体支持一个更窄的解释：收益依赖饱和检测和安全门同时存在。");
}

// 8 action endpoint
{
  const s=p.slides.add(); title(s,8,"动作门控也完成了端到端接入","公开 K/S 分离度驱动 12 个动作","05 另一条线");
  txt(s,"动作 RMSE",90,240,180,20,{fontSize:"11pt",bold:true,color:C.muted});
  const acts=[['无门控',0.040538,C.grid,C.muted],['端到端硬门控',0.040502,C.teal,C.tealDark]];
  acts.forEach((r,i)=>{ const y=300+i*72; txt(s,r[0],90,y+3,190,24,{fontSize:"14pt",bold:i===1,color:r[3]}); bar(s,310,y,510,30,r[1],0.045,r[2]); txt(s,r[1].toFixed(6),850,y+3,115,24,{fontSize:"14pt",bold:true,color:r[3],alignment:"right"}); });
  rule(s,90,470,955,470,C.line,1); txt(s,"端到端审计",90,500,180,22,{fontSize:"12pt",bold:true,color:C.muted}); txt(s,"48 个 episode · 1 次 query · 固定 scorer",350,492,380,34,{fontSize:"17pt",bold:true,color:C.ink}); txt(s,"4 个动作",760,500,130,24,{fontSize:"15pt",bold:true,color:C.teal});
  txt(s,"动作分布从单一 C02 扩展到四个动作",990,288,220,42,{fontSize:"14pt",bold:true,color:C.teal}); txt(s,"C04 / C07 / C08 / C10
与程序校准分开记录，便于复现",990,350,220,90,{fontSize:"13pt",color:C.ink,lineSpacing:1.08});
  footer(s,"Source: P0 action audit · frozen scorer records");
  note(s,8,"这页展示端到端动作门控已经接入 12-action catalogue，并与程序校准分开记录。");
}

// 9 close
{
  const s=p.slides.add(); title(s,9,"我们交付了一条完整的实验链路","方法、冻结结果、复现脚本和课堂演示可以一起交付","06 收束");
  txt(s,"主张",90,260,130,24,{fontSize:"11pt",bold:true,color:C.coral});
  txt(s,"相对 fixed multiplicative fusion，
saturation-aware selective calibration
在两个异质冻结 split 上降低 program RMSE。",90,305,610,125,{fontSize:"24pt",bold:true,color:C.ink,lineSpacing:1.05});
  rule(s,90,470,700,470,C.teal,2);
  txt(s,"交付内容",90,510,160,24,{fontSize:"11pt",bold:true,color:C.coral});
  txt(s,"P0 matrix、selective gate、官方 scorer audit 和 public replay 都已整理进提交包。",90,550,650,54,{fontSize:"15pt",color:C.muted});
  txt(s,"复现入口",850,260,160,24,{fontSize:"11pt",bold:true,color:C.teal});
  txt(s,"public_selector_replay.py",850,305,330,30,{fontSize:"18pt",bold:true,color:C.tealDark});
  txt(s,"switch counts
3 / 2 / 1",850,365,260,70,{fontSize:"22pt",bold:true,color:C.ink,lineSpacing:1.02});
  txt(s,"课堂上可以直接展示结果表，并现场运行 public replay。",850,480,300,50,{fontSize:"13pt",color:C.muted});
  footer(s,"AI8004 · PhysExplore · 4-minute close");
  note(s,9,"最后用一句话收束：程序端点有一个 bounded improvement，动作端点仍然开放。然后给出复现入口。");
}

for (const [i,slide] of p.slides.items.entries()) {
  const png=await p.export({slide,format:"png",scale:1});
  await fs.writeFile(path.join(renderDir,`slide-${String(i+1).padStart(2,"0")}.png`),new Uint8Array(await png.arrayBuffer()));
}
const montage=await p.export({format:"webp",montage:true});
await fs.writeFile(path.join(renderDir,"montage.webp"),new Uint8Array(await montage.arrayBuffer()));
const file=await PresentationFile.exportPptx(p);
await file.save(out);
console.log(JSON.stringify({slides:p.slides.items.length,out,renderDir}));






