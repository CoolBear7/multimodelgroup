import fs from "node:fs/promises";
import path from "node:path";
import {createRequire} from "node:module";
import {fileURLToPath} from "node:url";

const runtime = process.env.ARTIFACT_TOOL_RUNTIME;
if (!runtime) throw new Error("Set ARTIFACT_TOOL_RUNTIME to the artifact-tool runtime before building the deck.");
const requireRuntime = createRequire(path.join(runtime, "__runtime__.cjs"));
const { Presentation, PresentationFile } = requireRuntime("@oai/artifact-tool");

const dir = path.dirname(fileURLToPath(import.meta.url));
const out = path.join(dir, "saturation_aware_9slides_master.pptx");
const renderDir = path.join(dir, "render_master");
await fs.mkdir(renderDir, { recursive: true });

const p = Presentation.create({ slideSize: { width: 1280, height: 720 } });
const C = {
  paper: "#FFFFFF", ink: "#404040", muted: "#666666", teal: "#004098",
  tealDark: "#003264", tealPale: "#E8F0FA", coral: "#C55A11", coralPale: "#F7E7DC",
  gold: "#BD9F68", line: "#D9D9D9", grid: "#E8E8E8", white: "#FFFFFF", black: "#000000",
  navy: "#003264", blue: "#004098", paleBlue: "#F2F6FB"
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
  rect(slide,0,0,1280,88,C.navy);
  rect(slide,0,84,1280,6,C.gold);
  txt(slide,"PhysExplore",58,20,180,24,{fontSize:"15pt",bold:true,color:C.white});
  if(section) txt(slide,section,260,25,500,18,{fontSize:"9pt",color:"#D9E6F4"});
  txt(slide,`${String(n).padStart(2,"0")} / 09`,1140,24,80,18,{fontSize:"9pt",color:C.white,alignment:"right"});
}
function footer(slide, source="") {
  rule(slide,58,676,1222,676,C.gold,1);
  txt(slide,source || "PhysExplore · frozen audit",58,688,800,15,{fontSize:"7pt",color:C.muted});
}
function title(slide, n, heading, subtitle="", section="") {
  smallHeader(slide,n,section);
  txt(slide,heading,70,112,1130,48,{fontSize:"27pt",bold:true,color:C.navy});
  if(subtitle) txt(slide,subtitle,70,166,1060,26,{fontSize:"13pt",color:C.muted});
}
function note(slide, n, body) { slide.speakerNotes.text=`Slide ${n}: ${body} Source: frozen public fixtures and official scorer audits.`; }
function label(slide, s, x, y, w, color=C.teal) { txt(slide,s,x,y,w,20,{fontSize:"10pt",bold:true,color}); }
function num(slide,s,x,y,color=C.teal) { txt(slide,s,x,y,58,34,{fontSize:"20pt",bold:true,color}); }
function bar(slide, x,y,w,h,value,max,fill=C.teal,base=C.grid){ rect(slide,x,y,w,h,base); rect(slide,x,y,w*value/max,h,fill); }

// 1. Cover
{
  const s=p.slides.add(); s.background.fill=C.navy;
  rect(s,0,0,1280,14,C.gold);
  txt(s,"PhysExplore",70,58,220,30,{fontSize:"20pt",bold:true,color:C.white});
  txt(s,"让科学模型先测量，\n再改写可执行程序",70,155,670,135,{fontSize:"35pt",bold:true,color:C.white,lineSpacing:0.98});
  txt(s,"多模态输入 → 一次测量 → 程序校准",74,320,670,32,{fontSize:"16pt",color:"#D9E6F4"});
  rule(s,74,395,700,395,C.gold,3);
  txt(s,"研究问题",74,440,180,24,{fontSize:"11pt",bold:true,color:C.gold});
  txt(s,"模型什么时候应该相信一次测量，\n什么时候应该保持保守？",74,477,560,68,{fontSize:"25pt",bold:true,color:C.white,lineSpacing:1.02});
  txt(s,"公开观测 → 选一次动作 → 改写程序 → 检查结果",74,585,620,28,{fontSize:"15pt",color:"#D9E6F4"});
  // Template-inspired example episode schematic
  rect(s,820,130,160,148,"#F5F6F8",C.gold,1);
  txt(s,"公开观测",838,143,120,18,{fontSize:"10pt",bold:true,color:C.navy});
  const heat=[C.blue,"#D9E6F4",C.gold,"#F7E7DC",C.blue,"#D9E6F4",C.gold,"#F7E7DC"];
  for(let r=0;r<5;r++) for(let c=0;c<8;c++) rect(s,838+c*15,174+r*13,13,11,heat[(r*3+c)%heat.length]);
  txt(s,"observations.png",838,250,120,14,{fontSize:"7pt",color:C.muted});
  rule(s,990,204,1028,204,C.gold,3);
  txt(s,"一次 query",990,218,70,14,{fontSize:"7pt",color:C.gold});
  circle(s,1020,166,72,C.gold);
  txt(s,"C02",1035,190,42,22,{fontSize:"15pt",bold:true,color:C.navy,alignment:"center"});
  rect(s,1110,130,115,148,C.white,C.gold,1);
  txt(s,"plate.py",1124,143,80,18,{fontSize:"10pt",bold:true,color:C.navy});
  txt(s,"k = ...\nflux = ...\nrun()",1124,178,80,60,{fontSize:"10pt",color:C.navy,lineSpacing:1.1});
  txt(s,"可执行程序",1118,250,90,18,{fontSize:"8pt",color:C.gold});
  rect(s,820,325,405,84,C.blue,C.gold,1);
  txt(s,"saturation-aware gate",842,341,260,22,{fontSize:"15pt",bold:true,color:C.white});
  txt(s,"默认 clamp → 证据充分才放宽",842,375,300,18,{fontSize:"11pt",color:"#D9E6F4"});
  txt(s,"program RMSE ↓",1035,375,160,18,{fontSize:"10pt",bold:true,color:C.gold,alignment:"right"});
  txt(s,"4 分钟研究汇报",865,610,280,20,{fontSize:"10pt",color:"#D9E6F4"});
  txt(s,"4 分钟研究汇报",865,610,280,20,{fontSize:"10pt",color:"#D9E6F4"});
  txt(s,"01 / 09",1140,670,80,18,{fontSize:"9pt",color:C.white,alignment:"right"});
  note(s,1,"开场只讲一个问题：程序修正能否在不偷看 evaluator truth 的前提下变得更稳。动作价值留到后面单独处理。");
}

// 2. Measurement boundary
{
  const s=p.slides.add(); title(s,2,"我们到底在做什么？","一条实验记录从输入到输出只有四步","01 研究对象");
  const steps=[
    ["01","看任务","文本、图像和初始程序","先理解要解决什么"],
    ["02","做测量","从候选动作里选一次","只问一次"],
    ["03","改程序","把测量结果写回程序","得到能运行的结果"],
    ["04","看结果","检查程序有没有变好","动作和程序分开比较"]
  ];
  steps.forEach((st,i)=>{
    const x=58+i*300;
    rect(s,x,255,250,205,i===1?C.paleBlue:"#F7F7F7",i===1?C.gold:C.line,1);
    rect(s,x,255,250,48,i===1?C.gold:C.navy);
    txt(s,st[0],x+18,267,40,24,{fontSize:"15pt",bold:true,color:C.white});
    txt(s,st[1],x+70,265,150,26,{fontSize:"18pt",bold:true,color:C.white});
    txt(s,st[2],x+20,332,210,48,{fontSize:"15pt",bold:true,color:C.navy,lineSpacing:1.08});
    txt(s,st[3],x+20,405,210,22,{fontSize:"11pt",color:C.muted});
    if(i<3){ rule(s,x+250,357,x+286,357,C.gold,2); circle(s,x+280,349,16,C.gold); }
  });
  rect(s,58,520,1164,70,C.navy);
  txt(s,"我们研究的不是一段孤立的文字，而是一条从观测到可执行程序的完整链路。",82,540,1110,30,{fontSize:"17pt",bold:true,color:C.white});
  footer(s,"Source: one-query thermal simulator and frozen public records");
  note(s,2,"先用一个 episode 讲清楚对象。模型看公开观测，选一次动作，把结果写回 plate.py，最后才评估程序和动作。");
}

// 3. Method gate
{
  const s=p.slides.add(); title(s,3,"为什么不能直接把修正放大？","修正太小会留下偏差，修正太大会带来过冲","02 方法");
  const steps=[
    ["01","修正太小","程序仍然偏离目标\n边界把变化卡住了"],
    ["02","修正太大","有些记录会被过度修改\n结果反而变差"],
    ["03","所以加安全门","只有公开证据一致时\n才允许放宽边界"]
  ];
  steps.forEach((st,i)=>{
    const y=245+i*118; num(s,st[0],90,y,i===1?C.coral:C.teal); txt(s,st[1],145,y+2,240,28,{fontSize:"19pt",bold:true,color:C.ink}); txt(s,st[2],430,y,390,65,{fontSize:"14pt",color:C.muted,lineSpacing:1.1}); if(i<2) rule(s,106,y+84,106,y+111,C.line,2);
  });
  txt(s,"修正幅度",905,230,120,20,{fontSize:"10pt",bold:true,color:C.muted});
  rule(s,930,390,1175,390,C.ink,1.5); rule(s,955,370,955,410,C.ink,1.5); rule(s,1150,370,1150,410,C.ink,1.5);
  rect(s,955,378,195,24,C.tealPale); rect(s,1005,378,95,24,C.teal);
  txt(s,"−0.50",912,425,70,20,{fontSize:"10pt",color:C.muted,alignment:"center"}); txt(s,"−0.25",980,425,70,20,{fontSize:"10pt",color:C.teal,bold:true,alignment:"center"}); txt(s,"+0.25",1105,425,70,20,{fontSize:"10pt",color:C.teal,bold:true,alignment:"center"}); txt(s,"+0.50",1160,425,70,20,{fontSize:"10pt",color:C.muted,alignment:"center"});
  txt(s,"保守",1018,342,50,20,{fontSize:"11pt",bold:true,color:C.teal});
  txt(s,"放宽",975,480,100,22,{fontSize:"12pt",bold:true,color:C.coral});
  txt(s,"更大修正范围",975,510,190,32,{fontSize:"20pt",bold:true,color:C.ink});
  txt(s,"不满足条件就回退，动作选择保持不变。",820,570,350,40,{fontSize:"14pt",color:C.muted});
  footer(s,"Source: public observations and safety checks");
  note(s,3,"这里强调方法的保守性。它不是重新搜索动作，而是对已经冻结的程序做一个可复核的安全门。");
}

// 4. Main result
{
  const s=p.slides.add(); title(s,4,"这道安全门怎么做决定？","它只问三个很朴素的问题","03 方法");
  const qs=[
    ["01","有没有撞到修正边界？","没有撞到，就不需要放宽。"],
    ["02","公开观测是否都支持同一个方向？","意见不一致，就保持原方案。"],
    ["03","候选方案是否在每次检查里都更好？","只要有一次变差，就回退。"]
  ];
  qs.forEach((q,i)=>{
    const x=75+i*385;
    rect(s,x,260,330,210,i===1?C.paleBlue:"#F7F7F7",i===1?C.gold:C.line,1);
    circle(s,x+24,284,46,i===1?C.gold:C.navy);
    txt(s,q[0],x+34,296,28,18,{fontSize:"11pt",bold:true,color:C.white,alignment:"center"});
    txt(s,q[1],x+88,282,215,54,{fontSize:"16pt",bold:true,color:C.navy,lineSpacing:1.06});
    rule(s,x+24,350,x+306,350,C.line,1);
    txt(s,q[2],x+24,380,280,48,{fontSize:"13pt",color:C.ink,lineSpacing:1.08});
  });
  rect(s,75,535,1110,62,C.navy);
  txt(s,"三个问题都回答“是”，才打开安全门。否则继续使用默认程序。",101,554,1060,26,{fontSize:"17pt",bold:true,color:C.white});
  footer(s,"Source: public-only gate logic and repeated-observation checks");
  note(s,4,"把技术规则翻译成三个问题。观众只需要记住，安全门要求证据一致，而且任何一次检查变差都会回退。");
}

// 5 sparse switches
{
  const s=p.slides.add(); title(s,5,"它只改变少数真正需要改变的记录","大多数记录保持原程序，收益集中在边界命中的案例","04 结果");
  rect(s,78,245,470,250,C.paleBlue,C.teal,1);
  txt(s,"6 / 112",112,280,300,70,{fontSize:"42pt",bold:true,color:C.tealDark});
  txt(s,"条记录真的打开了安全门",116,365,330,28,{fontSize:"18pt",bold:true,color:C.navy});
  txt(s,"其余记录继续使用默认修正。",116,415,330,24,{fontSize:"15pt",color:C.muted});
  rect(s,610,245,570,250,"#F7F7F7",C.gold,1);
  txt(s,"为什么这很重要？",650,280,360,30,{fontSize:"20pt",bold:true,color:C.navy});
  txt(s,"我们没有把所有程序都强行改一遍。\n方法只处理它能识别出的边界问题。",650,340,450,62,{fontSize:"18pt",color:C.ink,lineSpacing:1.15});
  txt(s,"Sol 组 3/48 · Sol-high 组 2/48 · 兼容性检查 1/16",650,440,470,24,{fontSize:"11pt",color:C.coral});
  rect(s,78,545,1102,58,C.navy);
  txt(s,"结果方向一致：程序更准，动作序列没有被重选。",104,563,1040,26,{fontSize:"17pt",bold:true,color:C.white});
  footer(s,"Source: fixed source records and selective-gate decisions");
  note(s,5,"先讲稀疏性，再讲数字。安全门只在 112 条固定记录中的 6 条上打开，所以它不是一个大范围重写器。");
}

// 6 statistical boundary
{
  const s=p.slides.add(); title(s,6,"我们没有把动作选择和程序修订混在一起","先固定动作，再只比较程序怎么改","05 控制变量");
  rect(s,72,245,1135,92,"#F7F7F7",C.line,1);
  txt(s,"同一个任务和同一次测量",100,276,250,28,{fontSize:"17pt",bold:true,color:C.navy});
  rule(s,390,291,500,291,C.gold,3); txt(s,"固定动作",415,258,100,20,{fontSize:"10pt",bold:true,color:C.gold});
  rect(s,530,260,190,62,C.paleBlue,C.teal,1); txt(s,"默认程序",570,280,110,24,{fontSize:"16pt",bold:true,color:C.navy});
  rule(s,730,291,840,291,C.gold,3);
  rect(s,870,260,250,62,C.gold,C.gold,1); txt(s,"选择性修订程序",910,280,190,24,{fontSize:"16pt",bold:true,color:C.white});
  rect(s,72,390,520,160,C.navy);
  txt(s,"动作端点",108,420,150,24,{fontSize:"15pt",bold:true,color:C.gold});
  txt(s,"模型选了什么测量？",108,460,370,34,{fontSize:"23pt",bold:true,color:C.white});
  txt(s,"本实验把它冻结下来。",108,510,330,24,{fontSize:"15pt",color:"#D9E6F4"});
  rect(s,640,390,567,160,C.paleBlue,C.gold,1);
  txt(s,"程序端点",676,420,150,24,{fontSize:"15pt",bold:true,color:C.coral});
  txt(s,"测量结果怎样写回程序？",676,460,450,34,{fontSize:"23pt",bold:true,color:C.navy});
  txt(s,"安全门只在这里做选择。",676,510,360,24,{fontSize:"15pt",color:C.muted});
  txt(s,"这样我们能把“动作有没有变”和“程序有没有变好”分开回答。",90,610,1050,26,{fontSize:"17pt",bold:true,color:C.navy});
  footer(s,"Source: frozen action records and post-measurement program audit");
  note(s,6,"这页解决观众最容易混淆的点。动作选择被冻结，方法只负责判断程序修订是否值得采用。");
}

// 7 ablations
{
  const s=p.slides.add(); title(s,7,"结果怎么样？","三组报告都朝同一个方向变化","06 结果");
  txt(s,"程序更准",86,270,270,42,{fontSize:"31pt",bold:true,color:C.navy});
  txt(s,"相对固定的乘法修正，选择性 gate 让程序误差大约减半。",86,330,480,52,{fontSize:"18pt",color:C.ink,lineSpacing:1.1});
  rect(s,650,245,510,110,C.gold);
  txt(s,"三组都下降",690,270,300,34,{fontSize:"26pt",bold:true,color:C.white});
  txt(s,"Sol · Sol-high · 兼容性检查",690,320,360,22,{fontSize:"13pt",color:C.white});
  rect(s,86,450,320,100,C.paleBlue,C.teal,1);
  txt(s,"动作序列",116,475,120,24,{fontSize:"15pt",bold:true,color:C.teal});
  txt(s,"保持不变",116,512,180,26,{fontSize:"21pt",bold:true,color:C.navy});
  rect(s,450,450,320,100,"#F7F7F7",C.gold,1);
  txt(s,"安全门",480,475,120,24,{fontSize:"15pt",bold:true,color:C.coral});
  txt(s,"只打开 6 次",480,512,190,26,{fontSize:"21pt",bold:true,color:C.navy});
  rect(s,814,450,346,100,"#F7F7F7",C.line,1);
  txt(s,"有效性",844,475,120,24,{fontSize:"15pt",bold:true,color:C.teal});
  txt(s,"没有被破坏",844,512,220,26,{fontSize:"21pt",bold:true,color:C.navy});
  txt(s,"详细 RMSE 和审计数字放在论文与附录里，展示先讲清楚方法改变了什么。",86,610,1030,24,{fontSize:"14pt",color:C.muted});
  footer(s,"Source: three fixed reports and official audit records");
  note(s,7,"这一页只讲结论方向，不让数字遮住故事。三组都改善，动作不变，安全门只在少数记录上打开。");
}

// 8 action endpoint
{
  const s=p.slides.add(); title(s,8,"最后把方法接回完整链路","动作选择和程序修订各有一道安全门","07 端到端");
  const flow=[
    ["公开观测","文本 + 图像",C.navy],
    ["动作门","选一次测量",C.gold],
    ["测量结果","写回程序",C.navy],
    ["程序门","只在证据充分时放宽",C.gold],
    ["可执行程序","得到最终结果",C.navy]
  ];
  flow.forEach((f,i)=>{
    const x=55+i*245;
    rect(s,x,285,205,112,i%2===1?C.gold:C.paleBlue,i%2===1?C.gold:C.teal,1);
    txt(s,f[0],x+18,310,170,26,{fontSize:"17pt",bold:true,color:i%2===1?C.white:C.navy});
    txt(s,f[1],x+18,350,170,30,{fontSize:"12pt",color:i%2===1?C.white:C.ink,lineSpacing:1.05});
    if(i<4){ rule(s,x+205,341,x+238,341,C.gold,3); circle(s,x+232,333,16,C.gold); }
  });
  rect(s,92,470,1090,86,C.navy);
  txt(s,"这样一来，模型不是“直接猜答案”，而是先看、再测、再写、再检查。",124,492,1030,28,{fontSize:"18pt",bold:true,color:C.white});
  txt(s,"这就是我们要验证的多模态科学代理闭环。",124,528,900,22,{fontSize:"14pt",color:"#D9E6F4"});
  footer(s,"Source: end-to-end action audit and program calibration gate");
  note(s,8,"用一条链路收束前面的所有内容。动作门负责选测量，程序门负责改程序，两者都在同一个多模态闭环里。");
}

// 9 close
{
  const s=p.slides.add(); title(s,9,"最后带走三句话","我们把一个技术问题讲成了一条完整实验链路","08 收束");
  const takeaways=[
    ["01","研究对象很具体","模型看公开观测，做一次测量，再写回可执行程序。"],
    ["02","方法很保守","只在证据一致的少数边界案例上放宽修正。"],
    ["03","结论有边界","动作固定时，程序质量提升。动作价值仍然单独评估。"]
  ];
  takeaways.forEach((t,i)=>{
    const x=72+i*382;
    rect(s,x,260,330,190,i===1?C.gold:C.navy);
    txt(s,t[0],x+24,286,60,24,{fontSize:"14pt",bold:true,color:i===1?C.navy:C.gold});
    txt(s,t[1],x+24,330,270,32,{fontSize:"21pt",bold:true,color:C.white});
    txt(s,t[2],x+24,385,275,48,{fontSize:"13pt",color:i===1?C.navy:"#D9E6F4",lineSpacing:1.08});
  });
  rect(s,72,505,1098,70,C.paleBlue,C.teal,1);
  txt(s,"拿到仓库后运行 public_selector_replay.py，就能复现这条选择链和切换次数。",102,527,1030,26,{fontSize:"16pt",bold:true,color:C.navy});
  footer(s,"PhysExplore · public replay and audited fixed records");
  note(s,9,"最后不要再堆数字。用三句话说明对象、方法和结论边界，再给出 public replay 作为复现入口。");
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







