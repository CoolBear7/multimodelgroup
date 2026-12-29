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
  txt(s,"公开观测示意",838,250,120,14,{fontSize:"7pt",color:C.muted});
  rule(s,990,204,1028,204,C.gold,3);
  txt(s,"一次 query",990,218,70,14,{fontSize:"7pt",color:C.gold});
  circle(s,1020,166,72,C.gold);
  txt(s,"C02",1035,190,42,22,{fontSize:"15pt",bold:true,color:C.navy,alignment:"center"});
  rect(s,1110,130,115,148,C.white,C.gold,1);
  txt(s,"可执行程序",1124,143,80,18,{fontSize:"10pt",bold:true,color:C.navy});
  txt(s,"k = ...\nflux = ...\nrun()",1124,178,80,60,{fontSize:"10pt",color:C.navy,lineSpacing:1.1});
  txt(s,"写回结果",1118,250,90,18,{fontSize:"8pt",color:C.gold});
  rect(s,820,325,405,84,C.blue,C.gold,1);
  txt(s,"有证据才放宽",842,341,260,22,{fontSize:"15pt",bold:true,color:C.white});
  txt(s,"默认修正 → 证据充分才放宽",842,375,300,18,{fontSize:"11pt",color:"#D9E6F4"});
  txt(s,"程序误差下降",1035,375,160,18,{fontSize:"10pt",bold:true,color:C.gold,alignment:"right"});
  txt(s,"4 分钟研究汇报",865,610,280,20,{fontSize:"10pt",color:"#D9E6F4"});
  txt(s,"01 / 09",1140,670,80,18,{fontSize:"9pt",color:C.white,alignment:"right"});
  note(s,1,"开场只讲一个问题：程序修正能否在不偷看 evaluator truth 的前提下变得更稳。动作价值留到后面单独处理。");
}

// 2. Measurement boundary
{
  const s=p.slides.add(); title(s,2,"先看一张真实观测，再决定测什么","同一条记录里，图像、测量和程序是连在一起的","01 研究对象");
  const obs=path.join(dir,"observations_example.png");
  const obsBytes=await fs.readFile(obs);
  rect(s,70,232,520,330,"#F7F7F7",C.line,1);
  s.images.add({blob:obsBytes,contentType:"image/png",alt:"公开观测示意图",fit:"contain",position:{left:86,top:248,width:488,height:278}});
  txt(s,"公开观测示意 · 两张残差图",88,535,320,20,{fontSize:"10pt",color:C.muted});
  rule(s,640,245,640,565,C.gold,2);
  const flow=[
    ["看见","文本 + 图像告诉模型哪里可能有问题"],
    ["测一次","从候选动作里选 C02，拿到一条测量"],
    ["写回","把测量结果写进可执行程序"],
    ["检查","看程序误差是否真的下降"]
  ];
  flow.forEach((f,i)=>{
    const y=246+i*82;
    circle(s,685,y+4,38,i===1?C.gold:C.navy);
    txt(s,String(i+1),696,y+13,16,18,{fontSize:"11pt",bold:true,color:C.white,alignment:"center"});
    txt(s,f[0],750,y,110,28,{fontSize:"18pt",bold:true,color:C.navy});
    txt(s,f[1],850,y+3,320,40,{fontSize:"13pt",color:C.ink,lineSpacing:1.05});
    if(i<3) rule(s,704,y+42,704,y+78,C.line,2);
  });
  txt(s,"这就是一次实验记录。我们改的是程序，测量动作先固定。",70,610,1110,26,{fontSize:"17pt",bold:true,color:C.navy});
  footer(s,"Source: public observation fixture · one-query episode");
  note(s,2,"直接展示一张真实公开观测图。讲模型看见两张残差图，选择 C02 测量，再把结果写回可执行程序。动作在后续比较中保持固定。");
}

// 3. Method gate
{
  const s=p.slides.add(); title(s,3,"修正要卡在什么位置？","太保守没有收益，太激进会过冲","02 方法");
  txt(s,"同一个测量结果，可以写回两种程序。",72,225,520,28,{fontSize:"17pt",bold:true,color:C.navy});
  rect(s,72,290,500,205,"#F7F7F7",C.line,1);
  txt(s,"修正太小",108,322,220,34,{fontSize:"25pt",bold:true,color:C.teal});
  rule(s,110,412,500,412,C.line,3);
  circle(s,138,384,56,C.tealPale,C.teal,2);
  txt(s,"偏差",150,403,34,18,{fontSize:"12pt",bold:true,color:C.teal});
  txt(s,"边界把变化卡住\n程序仍然偏离目标",108,445,360,46,{fontSize:"15pt",color:C.ink,lineSpacing:1.08});
  txt(s,"→",588,365,80,42,{fontSize:"32pt",bold:true,color:C.gold,alignment:"center"});
  rect(s,708,290,500,205,C.coralPale,C.coral,1);
  txt(s,"修正太大",744,322,220,34,{fontSize:"25pt",bold:true,color:C.coral});
  rule(s,746,412,1136,412,C.coral,3);
  circle(s,774,384,56,"#FFFFFF",C.coral,2);
  txt(s,"过冲",786,403,34,18,{fontSize:"12pt",bold:true,color:C.coral});
  txt(s,"有些记录被改过头\n结果反而变差",744,445,360,46,{fontSize:"15pt",color:C.ink,lineSpacing:1.08});
  rect(s,235,548,810,56,C.navy);
  txt(s,"所以我们先保持默认边界，只有三类证据同时通过才放宽。",270,566,740,24,{fontSize:"16pt",bold:true,color:C.white});
  footer(s,"Source: bounded program revision on public records");
  note(s,3,"把抽象的幅度参数换成两种直观后果。安全门的作用是避免过小无效，也避免过大过冲。数值细节放在论文和附录。");
}

// 4. Main result
{
  const s=p.slides.add(); title(s,4,"安全门只做一个决定","这条记录，值得放宽吗？","03 方法");
  txt(s,"从左往右，任一步失败就停在原程序。",72,225,520,28,{fontSize:"17pt",bold:true,color:C.navy});
  const qs=[
    ["撞到边界？","没有撞到，就没有放宽理由。"],
    ["方向一致？","公开观测意见不一致，就保守处理。"],
    ["每次都变好？","只要一次变差，就回退。"]
  ];
  qs.forEach((q,i)=>{
    const x=92+i*365;
    circle(s,x,310,72,i===1?C.gold:C.navy);
    txt(s,String(i+1),x+22,330,28,22,{fontSize:"16pt",bold:true,color:C.white,alignment:"center"});
    txt(s,q[0],x-4,405,180,32,{fontSize:"21pt",bold:true,color:C.navy});
    txt(s,q[1],x-4,455,255,48,{fontSize:"14pt",color:C.ink,lineSpacing:1.08});
    if(i<2){ rule(s,x+86,346,x+320,346,C.gold,3); txt(s,"是",x+185,320,36,20,{fontSize:"11pt",bold:true,color:C.gold,alignment:"center"}); }
  });
  rule(s,1020,346,1155,346,C.navy,3);
  txt(s,"打开",1080,320,70,20,{fontSize:"13pt",bold:true,color:C.navy,alignment:"center"});
  txt(s,"答案必须是三个“是”。否则，原程序继续运行。",72,585,1110,28,{fontSize:"17pt",bold:true,color:C.navy});
  footer(s,"Source: public-only gate logic and repeated-observation checks");
  note(s,4,"用一条决策路径替代三张卡片。三个条件按顺序检查，任一步不满足，就不扩大修正范围。");
}

// 5 sparse switches
{
  const s=p.slides.add(); title(s,5,"真正切换的记录很少","方法把改动集中在边界案例，大多数记录原样通过","04 结果");
  txt(s,"6",86,254,190,110,{fontSize:"70pt",bold:true,color:C.tealDark});
  txt(s,"/ 112 条报告行",250,306,290,38,{fontSize:"24pt",bold:true,color:C.navy});
  txt(s,"三项条件同时满足，安全门才打开。",88,390,500,28,{fontSize:"16pt",color:C.ink});
  txt(s,"打开位置",650,245,180,22,{fontSize:"11pt",bold:true,color:C.muted});
  const groups=[{name:"Sol",count:3,total:48,color:C.teal},{name:"Sol-high",count:2,total:48,color:C.gold},{name:"兼容性",count:1,total:16,color:C.coral}];
  let y=300;
  groups.forEach(g=>{
    txt(s,g.name,650,y-4,130,22,{fontSize:"14pt",bold:true,color:C.navy});
    for(let i=0;i<g.total;i++) circle(s,790+i*8,y,5,i<g.count?g.color:C.grid);
    txt(s,`${g.count} / ${g.total}`,1190,y-4,70,20,{fontSize:"11pt",bold:true,color:g.color,alignment:"right"});
    y+=72;
  });
  rule(s,650,505,1190,505,C.line,1);
  txt(s,"少数切换，避免把所有程序一起重写。",650,535,500,28,{fontSize:"17pt",bold:true,color:C.navy});
  txt(s,"结果方向一致：程序更准，测量动作没有被重选。",88,585,1090,28,{fontSize:"17pt",bold:true,color:C.navy});
  footer(s,"Source: fixed source records and selective-gate decisions");
  note(s,5,"用 6/112 做视觉锚点，再用三条事件分布说明它来自哪些组。强调稀疏切换，而不是把所有记录都改一遍。");
}

// 6 statistical boundary
{
  const s=p.slides.add(); title(s,6,"控制变量很简单","测量动作固定，只比较程序写回方式","05 控制变量");
  txt(s,"同一任务",78,255,150,30,{fontSize:"19pt",bold:true,color:C.navy});
  txt(s,"同一次测量",78,330,190,30,{fontSize:"19pt",bold:true,color:C.navy});
  rule(s,270,275,350,275,C.gold,3); rule(s,270,350,350,350,C.gold,3);
  circle(s,382,252,46,C.gold); txt(s,"固定",391,267,28,18,{fontSize:"11pt",bold:true,color:C.navy,alignment:"center"});
  circle(s,382,327,46,C.gold); txt(s,"固定",391,342,28,18,{fontSize:"11pt",bold:true,color:C.navy,alignment:"center"});
  rule(s,450,275,610,275,C.line,2); rule(s,450,350,610,350,C.line,2);
  rect(s,650,220,520,112,C.paleBlue,C.teal,1);
  txt(s,"默认程序",686,244,150,24,{fontSize:"16pt",bold:true,color:C.navy});
  txt(s,"测量结果按原规则写回",686,282,300,25,{fontSize:"14pt",color:C.ink});
  rect(s,650,385,520,112,C.coralPale,C.coral,1);
  txt(s,"选择性修订程序",686,409,220,24,{fontSize:"16pt",bold:true,color:C.coral});
  txt(s,"只有通过安全门才扩大修正",686,447,330,25,{fontSize:"14pt",color:C.ink});
  txt(s,"这样，程序变好可以归因于写回方法，而不是换了动作。",78,570,1060,32,{fontSize:"18pt",bold:true,color:C.navy});
  footer(s,"Source: frozen action records and post-measurement program audit");
  note(s,6,"把动作和程序分成两条线。动作固定，程序有两种写回方式，因此可以回答方法本身有没有帮助。");
}

// 7 ablations
{
  const s=p.slides.add(); title(s,7,"结果指向同一个方向","三组固定记录都出现程序误差下降","06 结果");
  txt(s,"程序误差下降",78,250,620,64,{fontSize:"42pt",bold:true,color:C.navy});
  txt(s,"动作序列不变，安全门只打开 6 次。",82,337,560,32,{fontSize:"19pt",color:C.ink});
  rule(s,82,407,1175,407,C.gold,2);
  const facts=[
    ["Sol","下降","3 / 48 打开"],
    ["Sol-high","下降","2 / 48 打开"],
    ["兼容性检查","下降","1 / 16 打开"]
  ];
  facts.forEach((f,i)=>{
    const x=90+i*370;
    txt(s,f[0],x,450,240,22,{fontSize:"14pt",bold:true,color:C.muted});
    txt(s,f[1],x,484,220,30,{fontSize:"25pt",bold:true,color:i===1?C.coral:C.teal});
    txt(s,f[2],x,530,220,22,{fontSize:"13pt",color:C.ink});
  });
  txt(s,"详细误差和审计数字放在论文与附录，展示先把因果关系讲清楚。",82,610,1080,24,{fontSize:"14pt",color:C.muted});
  footer(s,"Source: three fixed reports and official audit records");
  note(s,7,"把三组结果放成一条事实带。观众先看到共同方向，再在论文中查看具体 RMSE 和审计数字。");
}

// 8 action endpoint
{
  const s=p.slides.add(); title(s,8,"把它放回多模态科学代理","观测先产生证据，证据再决定程序是否放宽","07 端到端");
  const flow=[
    ["观测","文本 + 图像",C.navy],
    ["测量","选择 C02",C.gold],
    ["写回","得到程序",C.navy],
    ["检查","通过三项条件？",C.gold],
    ["运行","输出结果",C.navy]
  ];
  flow.forEach((f,i)=>{
    const x=70+i*235;
    circle(s,x+55,290,96,f[2]);
    txt(s,f[0],x+72,318,62,24,{fontSize:"18pt",bold:true,color:i%2===1?C.navy:C.white,alignment:"center"});
    txt(s,f[1],x+18,415,170,25,{fontSize:"14pt",bold:true,color:C.navy,alignment:"center"});
    if(i<4){ rule(s,x+151,338,x+220,338,C.gold,3); txt(s,"→",x+171,314,40,28,{fontSize:"23pt",bold:true,color:C.gold,alignment:"center"}); }
  });
  txt(s,"模型看见两张图，选一次测量，把结果写回程序，再决定是否放宽。",90,535,1100,32,{fontSize:"19pt",bold:true,color:C.navy,alignment:"center"});
  txt(s,"每一步都留下可复核的中间结果。",90,585,1100,24,{fontSize:"15pt",color:C.muted,alignment:"center"});
  footer(s,"Source: end-to-end action audit and program calibration gate");
  note(s,8,"这一页才把方法接回多模态出发点。图像不是装饰，它决定模型去哪里测量，测量又决定程序怎么写回。");
}

// 9 close
{
  const s=p.slides.add(); title(s,9,"我们实际做成了什么？","一个可复核的、带安全边界的多模态程序修订方法","08 收束");
  txt(s,"模型看公开观测，选一次测量，\n再把结果写回程序。",82,255,760,76,{fontSize:"30pt",bold:true,color:C.navy,lineSpacing:1.04});
  txt(s,"C02 只是示例，实际动作按冻结记录变化。",82,350,760,24,{fontSize:"14pt",color:C.muted});
  rule(s,82,390,900,390,C.gold,3);
  txt(s,"在 112 条报告行里，只有 6 条通过安全门。\n三组结果的程序误差都下降，动作序列保持原样。",82,430,800,74,{fontSize:"20pt",color:C.ink,lineSpacing:1.12});
  rect(s,910,250,285,220,C.navy);
  txt(s,"公开复现入口",944,288,220,26,{fontSize:"16pt",bold:true,color:C.gold,alignment:"center"});
  txt(s,"public_selector_\nreplay.py",944,340,220,58,{fontSize:"19pt",bold:true,color:C.white,alignment:"center",lineSpacing:1.0});
  txt(s,"固定记录 · 可重跑",944,425,220,22,{fontSize:"12pt",color:"#D9E6F4",alignment:"center"});
  txt(s,"固定记录、切换次数和复现脚本都随包提供。",82,590,1080,28,{fontSize:"18pt",bold:true,color:C.navy});
  footer(s,"PhysExplore · public replay and audited fixed records");
  note(s,9,"收束只说做成的东西和可复核入口。具体例子、控制变量和结果方向都已经在前面出现，不再用模板化三卡片总结。");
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












