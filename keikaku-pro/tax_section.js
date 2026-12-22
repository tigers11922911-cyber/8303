// ---- 試算：どこに・いつ・いくら払うか（会社の税金・社会保険・役員の手取り）----
// 計算は「税金＆手取りシミュレーター」と同じ式（社会保険の等級表・令和8年分の所得税・住民税・法人税等）。
// 売上は、この年度の年間見込み報酬（請求済み＋予定。受入試算の増収を含む）を使う。計画相談支援の報酬は消費税が非課税。
const TX_OFFICES={
  '常陸大宮市':{zeimusho:'太田税務署',zeimushoAddr:'常陸太田市金井町3662',kenzei:'常陸太田県税事務所',kenzeiAddr:'常陸太田市山下町4119',nenkin:'水戸北年金事務所',nenkinAddr:'水戸市大町2-3-32',yakusho:'常陸大宮市役所',yakushoAddr:'常陸大宮市中富町3135-6',cityRate:6.0,cityKinto:50000,src:'常陸大宮市税条例（法人税割6.0%）・市の案内（均等割 資本金等1千万円以下・従業者50人以下 5万円）'},
  '那珂市':{zeimusho:'太田税務署',zeimushoAddr:'常陸太田市金井町3662',kenzei:'常陸太田県税事務所',kenzeiAddr:'常陸太田市山下町4119',nenkin:'水戸北年金事務所',nenkinAddr:'水戸市大町2-3-32',yakusho:'那珂市役所',yakushoAddr:'那珂市福田1819-5',cityRate:8.4,cityKinto:60000,src:'那珂市の案内（法人税割8.4%、令和元年10月1日以後に開始する事業年度から）・総務省 令和6年度 税率一覧表（均等割 資本金等1千万円以下・従業者50人以下 6万円）'},
  '水戸市':{zeimusho:'水戸税務署',zeimushoAddr:'水戸市北見町1-17',kenzei:'水戸県税事務所',kenzeiAddr:'水戸市柵町1-3-1',nenkin:'水戸北年金事務所または水戸南年金事務所（町名で決まります）',nenkinAddr:'',yakusho:'水戸市役所',yakushoAddr:'水戸市中央1-4-1',cityRate:8.4,cityKinto:60000,src:'水戸市の案内（法人税割8.4%、令和元年10月1日以後に開始する事業年度から。均等割6万円は資本金等1千万円以下・従業者50人以下）'}
};
const TX_DEF={corpType:'llc',city:'常陸大宮市',homeCity:'常陸大宮市',fyEnd:3,sal:0,age40:true,expM:0,tripM:0,shatakuM:0,shatakuPM:0,otherY:0,tokurei:false,office:null,homeOffice:null};
// 社会保険の料率（協会けんぽ茨城支部・○月分から）
const TX_RATES=[[2025*12+3,{rKenpo:9.67,rKaigo:1.59,rShien:0,rNenkin:18.30,rKyoshutsu:0.36}],[2026*12+3,{rKenpo:9.52,rKaigo:1.62}],[2026*12+4,{rShien:0.23}]];
const TX_GRADES=[[63000,58000],[73000,68000],[83000,78000],[93000,88000],[101000,98000],[107000,104000],[114000,110000],[122000,118000],[130000,126000],[138000,134000],[146000,142000],[155000,150000],[165000,160000],[175000,170000],[185000,180000],[195000,190000],[210000,200000],[230000,220000],[250000,240000],[270000,260000],[290000,280000],[310000,300000],[330000,320000],[350000,340000],[370000,360000],[395000,380000],[425000,410000],[455000,440000],[485000,470000],[515000,500000],[545000,530000],[575000,560000],[605000,590000],[635000,620000],[665000,650000],[695000,680000],[730000,710000],[770000,750000],[810000,790000],[855000,830000],[905000,880000],[955000,930000],[1005000,980000],[1055000,1030000],[1115000,1090000],[1175000,1150000],[1235000,1210000],[1295000,1270000],[1355000,1330000],[Infinity,1390000]];
const txF100=v=>Math.floor(v/100)*100,txF1000=v=>Math.floor(v/1000)*1000,txFl=v=>Math.floor(v+1e-6),txRI=v=>{const f=txFl(v);return v-f>0.5+1e-6?f+1:f};   // 50銭以下は切り捨て、50銭を超えたら切り上げ（小数の誤差で1円ずれないように、ごく小さな余裕をもたせる）
function txCfg(){const t=Object.assign({},TX_DEF,S.settings.tax||{});
  t.office=Object.assign({},TX_OFFICES[t.city]||{zeimusho:'',zeimushoAddr:'',kenzei:'',kenzeiAddr:'',nenkin:'',nenkinAddr:'',yakusho:t.city&&t.city!=='その他'?t.city+'役所':'',cityRate:6.0,cityKinto:50000,src:'標準の税率（市町村の条例で確かめてください）'},t.office||{});
  const ho=TX_OFFICES[t.homeCity]||{};t.homeOffice=Object.assign({zeimusho:ho.zeimusho||'',yakusho:ho.yakusho||(t.homeCity&&t.homeCity!=='その他'?t.homeCity+'役所':'')},t.homeOffice||{});
  return t}
function txRatesAt(n){const r={};TX_RATES.forEach(([from,v],k)=>{if(k===0||from<=n)Object.assign(r,v)});return r}
function txSI(sal,r,age40){if(sal<=0)return null;const ks=TX_GRADES.find(g=>sal<g[0])[1],ns=Math.max(88000,Math.min(650000,ks));
  const hf=ks*(r.rKenpo+(age40?r.rKaigo:0)+r.rShien)/100,nf=ns*r.rNenkin/100,ky=txFl(ns*r.rKyoshutsu/100);
  const personal=txRI(hf/2)+txRI(nf/2),total=txFl(hf)+txFl(nf)+ky;return{ks,ns,hf:txFl(hf),nf:txFl(nf),ky,personal,company:total-personal,total}}
function txSalDed(s,mn){let d;if(s<=1800000)d=s*0.4-100000;else if(s<=3600000)d=s*0.3+80000;else if(s<=6600000)d=s*0.2+440000;else if(s<=8500000)d=s*0.1+1100000;else d=1950000;return Math.min(s,Math.max(mn||740000,Math.floor(d)))}
function txBasic(i){return i<=4890000?1040000:i<=6550000?670000:i<=23500000?620000:i<=24000000?480000:i<=24500000?320000:i<=25000000?160000:0}
const txITB=t=>[[1950000,.05,0],[3300000,.10,97500],[6950000,.20,427500],[9000000,.23,636000],[18000000,.33,1536000],[40000000,.40,2796000],[Infinity,.45,4796000]].find(b=>t<=b[0]);
function txIncomeTax(x){const t=txF1000(Math.max(0,x)),B=txITB(t);return txF100(Math.max(0,Math.round(t*B[1])-B[2])*1021/1000)}
const txAdj=t=>Math.min(50000,Math.max(0,t))*0.05;   // 調整控除（基礎控除だけの単身：人的控除の差5万円×5%＝2,500円、課税所得が5万円未満ならその5%）
// 住民税がまったくかからない所得の上限（扶養なし・合計所得）。市の条例で決まる（常陸大宮市・那珂市38万円、水戸市42万円）。ほかの市町村は、茨城県内に多い38万円で計算する
const TX_JLIM={'常陸大宮市':380000,'那珂市':380000,'水戸市':420000},txJLim=t=>TX_JLIM[t.homeCity]||380000;
const txJMin=fy=>+fy>=2027?740000:650000;   // 住民税の給与所得控除の最低額：令和8年度分は65万円、令和9年度分から74万円
// 所得が上限を超えて45万円以下なら、均等割6,000円だけ。所得割は市民税6%・県民税4%（調整控除は3%・2%）を別々に100円未満切り捨て
function txResident(inc,si,lim){if(inc<=lim)return 0;if(inc<=450000)return 6000;const t=txF1000(Math.max(0,inc-430000-si)),a=txAdj(t);return txF100(Math.max(0,t*6/100-a*3/5))+txF100(Math.max(0,t*4/100-a*2/5))+6000}
function txPersonal(y,si,t,fy){if(y<=0)return{shotoku:0,jumin:0};const inc=y-txSalDed(y),incJ=y-txSalDed(y,txJMin(fy));return{shotoku:txIncomeTax(inc-txBasic(inc)-si),jumin:txResident(incJ,si,txJLim(t))}}
function txCorp(p,T){const kp=22000,kc=T.cityKinto;
  if(p<=0)return{houjin:0,national:0,pref:kp,city:kc,total:kp+kc,red:true};
  p=txF1000(p);const houjin=txF100(Math.min(p,8000000)*0.15+Math.max(0,p-8000000)*0.232),hb=txF1000(houjin);
  const chiho=txF100(hb*0.103),jigyo=txF100(Math.min(p,4000000)*0.035+Math.max(0,Math.min(p,8000000)-4000000)*0.053+Math.max(0,p-8000000)*0.07);
  const toku=txF100(jigyo*0.37),prefWari=txF100(hb*0.01),cityWari=txF100(hb*T.cityRate/100);
  const national=houjin+chiho,pref=jigyo+toku+prefWari+kp,city=cityWari+kc;return{houjin,chiho,jigyo,toku,prefWari,cityWari,national,pref,city,total:national+pref+city}}
// 年度（4月〜3月）の12か月で計算
var txSimAdd=0,txSimPeople=0;   // 受入試算（何月にあと何人）で増える年間報酬と人数
function txCalc(R,add){if(add==null)add=txSimAdd;add=Math.max(0,Math.round(+add||0));const t=txCfg(),fy=+S.settings.fy,sal=Math.max(0,Math.round(+t.sal||0));
  const months=Array.from({length:12},(_,i)=>{const q=fy*12+3+i,y=Math.floor(q/12),m=q%12+1,n=y*12+m;return{n,y,m,si:txSI(sal,txRatesAt(n),!!t.age40)}});   // n＝年×12＋月（料率表と同じ数え方）
  const siC=months.reduce((a,x)=>a+(x.si?x.si.company:0),0),siP=months.reduce((a,x)=>a+(x.si?x.si.personal:0),0);
  const base=Math.round(R.total),other=Math.round(+t.otherY||0),rev=base+add+other,exp=Math.round(+t.expM||0)*12,salY=sal*12,trip=Math.round(+t.tripM||0)*12,rentY=Math.round(+t.shatakuM||0)*12,shatakuP=Math.min(rentY,Math.round(+t.shatakuPM||0)*12),shataku=rentY-shatakuP;
  const profit=rev-salY-siC-exp-trip-shataku,ct=txCorp(profit,t.office),pt=txPersonal(salY,siP,t,fy);
  const net=salY-siP-pt.shotoku-pt.jumin-shatakuP;
  return{t,fy,sal,months,siC,siP,rev,base,add,other,exp,trip,shataku,rentY,shatakuP,cost:exp+trip+shataku+salY+siC,salY,profit,ct,pt,net}}
// 実人数（者・児）と年間のモニタリング・計画作成の件数（現在と受入試算後）
function txCounts(R){const act=S.clients.filter(c=>c.status!=='終了'),a=act.filter(c=>c.kind!=='児').length,ch=act.length-a;
  const mon=R.cols.reduce((x,c)=>x+(c.m||0),0),plan=R.cols.reduce((x,c)=>x+(c.u||0)+(c.n||0),0);
  let aA=0,aC=0,aM=0,aP=0;const g=[];
  if(typeof sim!=='undefined'&&sim){SIM_FQS.forEach(fq=>['a','c'].forEach(kd=>((sim.months[fq]||{})[kd]||[]).forEach((n,i0)=>{if(n>0)g.push({fq,kd,n,i0})})));if(sim.m1>0)g.push({fq:1,kd:'a',n:sim.m1,i0:0})}
  g.forEach(x=>{if(x.kd==='a')aA+=x.n;else aC+=x.n;for(let i=0;i<12;i++)if(((i-x.i0)%x.fq+x.fq)%x.fq===0){if(i===x.i0)aP+=x.n;else aM+=x.n}});
  return{cur:{a,c:ch,mon,plan},sim:{a:a+aA,c:ch+aC,mon:mon+aM,plan:plan+aP}}}
// 試算の上の欄に出す「収支」（受入試算をしているときは現在と計画）
function txHeroPanel(R,add,people){const c0=txCalc(R,0),c=add>0?txCalc(R,add):c0,t=c.t,k=txCounts(R);
  const a0=c0.profit-c0.ct.total,a1=c.profit-c.ct.total,out0=c0.cost+c0.ct.total,out1=c.cost+c.ct.total;
  const n=v=>Math.round(Math.abs(v)).toLocaleString('ja-JP'),Y=v=>(v<0?'▲':'')+n(v)+'円',D=(v,u)=>v?(v>0?'+':'▲')+n(v)+u:'0'+u;
  const row=(cls,ic,l,v0,dv,v1,u,s0,s1,tip)=>`<tr class="${cls}"${tip?` title="${tip}"`:''}><td><i>${ic}</i>${l}</td><td class="num${v0<0?' neg':''}">${u==='円'?Y(v0):n(v0)+u}${s0?`<small>${s0}</small>`:''}</td><td class="num dv${dv>0?' up':dv<0?' dn':''}">${D(dv,u)}</td><td class="num tc${v1<0?' neg':''}">${u==='円'?Y(v1):n(v1)+u}${s1?`<small>${s1}</small>`:''}</td></tr>`;
  const pc=v=>v.a+v.c,cc=v=>v.mon+v.plan;
  const pl=`<div class="ahPLbox"><div class="ahTxH"><span>💰 収支（年間・見込み）</span><button type="button" data-txjump="1">くわしく ›</button></div><table class="ahPL"><thead><tr><th></th><th>現在</th><th>計画</th><th>合計</th></tr></thead><tbody>
    ${row('p','👥','人数',pc(k.cur),pc(k.sim)-pc(k.cur),pc(k.sim),'人',`者${k.cur.a}・児${k.cur.c}`,`者${k.sim.a}・児${k.sim.c}`,'実人数（終了した人を除く）')}
    ${row('k','🗂️','件数',cc(k.cur),cc(k.sim)-cc(k.cur),cc(k.sim),'件',`モニ${k.cur.mon}・計画${k.cur.plan}`,`モニ${k.sim.mon}・計画${k.sim.plan}`,'年間のモニタリング件数と計画作成（更新・新規）件数')}
    ${row('i','💴','収入',c0.rev,c.rev-c0.rev,c.rev,'円','','','年間見込み報酬（受入試算の増収を含む）')}
    ${row('o','💼','支出',out0,out1-out0,out1,'円','','','経費・出張旅費・社宅・役員報酬・会社の社会保険・法人税等')}
    ${row('d','🧮','差引',a0,a1-a0,a1,'円','','','税金を払ったあとの利益（収入−支出）')}</tbody></table>
    ${!+t.sal&&!+t.expM?'<p class="ahTxN">※ 経費・役員報酬が未入力です（「✏️ 月の金額を入れる」に入力）</p>':''}</div>`;
  const q=`<div class="ahQ"><div class="ahTxH"><span>✏️ 月の金額を入れる</span></div>${[['sal','役員報酬（額面）'],['shatakuM','社宅の家賃'],['shatakuPM','社宅の個人負担分'],['expM','経費'],['tripM','出張旅費']].map(([k,l])=>`<label class="ahQr"><span>${l}</span><span class="ahQi"><input data-tx="${k}" inputmode="numeric" autocomplete="off" value="${+t[k]?Math.round(+t[k]).toLocaleString('ja-JP'):''}" placeholder="0"><i>円</i></span></label>`).join('')}
    ${+t.shatakuPM>+t.shatakuM?'<p class="ahQw">⚠ 個人負担分が家賃より多い（家賃と同じ額で計算）</p>':+t.shatakuM&&(+t.shatakuPM||0)<+t.shatakuM/2?'<p class="ahQw">⚠ 個人負担分が家賃の半分未満です。小規模な住宅（木造132㎡以下・マンション99㎡以下）でないと、不足分が給与として課税されます</p>':''}
    ${c.sal>0||c.trip?`<div class="ahQa"><small>👛 本人（役員）の口座へ振込（給与＋出張旅費）</small><b class="num">月 ${txY((c.net+c.trip)/12)}</b><small>年 ${txY(c.net+c.trip)}</small><div class="ahQb"><span>給与の手取り</span><b class="num">月 ${txY(c.net/12)}</b><span>出張旅費（非課税）</span><b class="num">月 ${txY(c.trip/12)}</b></div><small>給与の手取りは、額面から社会保険料・所得税・住民税${c.shatakuP?'・社宅の個人負担分':''}を引いた残り（月は平均）</small></div>`:'<p class="ahQn">役員報酬を入れると、本人の口座への振込額が出ます</p>'}</div>`;
  return pl+q}
// 上の色つきの欄に出す「会社の利益（税引後・見込み）」
function txHeroItem(R,add,people){const c0=txCalc(R,0),a0=c0.profit-c0.ct.total,t=c0.t;
  const f=v=>`<b class="num${v<0?' neg':''}">${v<0?'▲':''}${txY(Math.abs(v))}</b>`;
  let v=add>0?(()=>{const c1=txCalc(R,add),a1=c1.profit-c1.ct.total;return`<span class="hcVals">現在 ${f(a0)} → 計画 <b class="hcPlan num">${a1<0?'▲':''}${txY(Math.abs(a1))}</b><small>（${a1-a0>=0?'+':'▲'}${txY(Math.abs(a1-a0))}）</small></span>`})():`<span class="hcVals">${f(a0)}<small>（月平均 ${a0<0?'▲':''}${txY(Math.abs(a0/12))}）</small></span>`;
  return`<div class="hcItem txHc" data-txjump="1" role="button" tabindex="0" title="税金・社会保険の欄へ移動"><span class="hcLbl">🏢 会社の利益（税引後・見込み）</span>${v}${!+t.sal&&!+t.expM?'<small>※経費・役員報酬が未入力</small>':''}</div>`}
const txY=v=>'¥'+Math.round(v).toLocaleString('ja-JP');
const txLast=(y,m)=>new Date(y,m,0).getDate();
let txLastR=null;
function renderTax(R){if(R)txLastR=R;const box=$('#txBox');if(!box||!txLastR)return;
  if(!box.dataset.ready){box.innerHTML=txFormHTML();box.dataset.ready='1'}
  const res=$('#txRes');if(res)res.innerHTML=txResultHTML(txCalc(txLastR))}
function txFormHTML(){const t=txCfg(),o=t.office,cities=['常陸大宮市','那珂市','水戸市','その他'];
  const opt=(v,l,cur)=>`<option value="${esc(v)}"${String(v)===String(cur)?' selected':''}>${esc(l)}</option>`;
  const num=(k,l,v,note)=>`<label>${l}<input data-tx="${k}" inputmode="numeric" autocomplete="off" value="${v?Math.round(v).toLocaleString('ja-JP'):''}" placeholder="0">${note?`<small>${note}</small>`:''}</label>`;
  const txt=(k,l,v)=>`<label>${l}<input data-txo="${k}" autocomplete="off" value="${esc(v||'')}"></label>`;
  return`<details class="txSet"${t.sal?'':' open'}><summary>⚙️ 会社の情報（ここを入れると下の金額が計算されます）</summary>
  <div class="txGrid">
    <label>会社の種類<select data-tx="corpType">${opt('llc','合同会社',t.corpType)}${opt('kk','株式会社',t.corpType)}</select></label>
    <label>事業所の所在地<select data-tx="city">${cities.map(c=>opt(c,c==='その他'?'その他（下の欄に入力）':c,t.city)).join('')}</select></label>
    <label>役員の住所の市町村<select data-tx="homeCity">${cities.map(c=>opt(c,c==='その他'?'その他（下の欄に入力）':c,t.homeCity)).join('')}</select></label>
    <label>決算月<select data-tx="fyEnd">${Array.from({length:12},(_,i)=>opt(i+1,(i+1)+'月',t.fyEnd)).join('')}</select></label>
    ${num('sal','役員の基本給（月・額面）',t.sal,'0円なら社会保険はなし（国保・国民年金）')}
    ${num('expM','経費（月）',t.expM,'職員の給与・事務所の家賃・車両費・通信費など（役員報酬・会社の社会保険・出張旅費・社宅は除く）')}
    ${num('tripM','出張旅費（月）',t.tripM,'旅費規程による交通費・宿泊費・日当。会社の経費になり、本人には所得税・社会保険がかかりません')}
    ${num('shatakuM','社宅の家賃（月・全額）',t.shatakuM,'会社が借りて大家さんに払う家賃の全額')}
    ${num('shatakuPM','社宅の個人負担分（月）',t.shatakuPM,'給与から天引きして本人が払う分。家賃の半分以上なら、給与として課税されない目安です')}
    ${num('otherY','給付費以外の収入（年）',t.otherY,'売上は、この年度の年間見込み報酬（受入試算の分を含む）を使います')}
    <label class="txChk"><input type="checkbox" data-tx="age40"${t.age40?' checked':''}> 役員は40〜64歳（介護保険料がかかる）</label>
    <label class="txChk"><input type="checkbox" data-tx="tokurei"${t.tokurei?' checked':''}> 源泉所得税・住民税の納期の特例（年2回にまとめて払う）</label>
  </div>
  <details class="txSet2"><summary>支払先の名前・住所・市の税率を直す</summary>
  <div class="txGrid">
    ${txt('zeimusho','税務署',o.zeimusho)}${txt('zeimushoAddr','税務署の住所',o.zeimushoAddr)}
    ${txt('kenzei','県税事務所',o.kenzei)}${txt('kenzeiAddr','県税事務所の住所',o.kenzeiAddr)}
    ${txt('nenkin','年金事務所',o.nenkin)}${txt('nenkinAddr','年金事務所の住所',o.nenkinAddr)}
    ${txt('yakusho','事業所の市町村役所',o.yakusho)}${txt('yakushoAddr','市町村役所の住所',o.yakushoAddr)}
    <label>法人市民税 法人税割（%）<input data-txo="cityRate" inputmode="decimal" autocomplete="off" value="${esc(o.cityRate)}"></label>
    <label>法人市民税 均等割（円・年）<input data-txo="cityKinto" inputmode="numeric" autocomplete="off" value="${esc(o.cityKinto)}"></label>
    <label>役員の住所の役所<input data-txh="yakusho" autocomplete="off" value="${esc(t.homeOffice.yakusho)}"></label>
    <label>役員の住所の税務署<input data-txh="zeimusho" autocomplete="off" value="${esc(t.homeOffice.zeimusho)}"></label>
  </div><p class="note">市の税率のもと：${esc(o.src||'手で入れた値')}。県は法人県民税 法人税割1.0%・均等割2万円＋森林湖沼環境税2千円（資本金等1千万円以下）。</p>
  <button type="button" class="btn sm" data-txreset="1">所在地の標準に戻す</button></details></details>
  <div id="txRes"></div>`}
// 「会社が払う／個人が払う」の各行に出す計算式
function txFormulas(c){const t=c.t,o=t.office,Y=v=>Math.round(v).toLocaleString('ja-JP'),F={};
  const last=c.months[11],si=last.si;
  if(si){const r=txRatesAt(last.n),hr=+(r.rKenpo+(t.age40?r.rKaigo:0)+r.rShien).toFixed(2),eq=si.ks===si.ns;
    const base=eq?`${Y(si.ks)}×(${hr}%＋${r.rNenkin}%)÷2`:`${Y(si.ks)}×${hr}%÷2＋${Y(si.ns)}×${r.rNenkin}%÷2`;
    F.siC=`${base}＋${Y(si.ns)}×${r.rKyoshutsu}%＝月${Y(si.company)}(3月分)`;
    F.siP=`${base}＝月${Y(si.personal)}(3月分)`}
  F.kokunen='月17,920 × 12か月';
  const ct=c.ct,p=txF1000(Math.max(0,c.profit)),hb=txF1000(ct.houjin||0);
  if(ct.red){F.nat='赤字なので 0円';F.pref='赤字なので 均等割22,000だけ';F.city=`赤字なので 均等割${Y(o.cityKinto)}だけ`}
  else{F.nat=`利益${Y(p)}×${p>8000000?'15%/23.2%':'15%'}＝${Y(ct.houjin)} ＋ 法人税${Y(hb)}×10.3%＝${Y(ct.chiho)}`;
    F.pref=`利益${Y(p)}×${p>4000000?'3.5〜7%':'3.5%'}＝${Y(ct.jigyo)} ＋ その37%＝${Y(ct.toku)} ＋ 法人税×1%＋22,000`;
    F.city=`法人税${Y(hb)}×${o.cityRate}%＝${Y(ct.cityWari)} ＋ 均等割${Y(o.cityKinto)}`}
  const y=c.salY;
  if(y>0){const sd=txSalDed(y),inc=y-sd,bs=txBasic(inc),tx=txF1000(Math.max(0,inc-bs-c.siP)),B=txITB(tx);
    F.shotoku=tx>0?`(${Y(y)}−控除${Y(sd+bs)}−社保${Y(c.siP)})＝${Y(tx)}${B[2]?`→(×${Math.round(B[1]*1000)/10}%−${Y(B[2])})`:`×${Math.round(B[1]*1000)/10}%`}×1.021`:`(${Y(y)}−控除${Y(sd+bs)}−社保${Y(c.siP)})が0以下なので 0円`;
    const incJ=y-txSalDed(y,txJMin(c.fy)),jl=txJLim(t),rt=txF1000(Math.max(0,incJ-430000-c.siP));
    F.jumin=incJ<=jl?`給与所得${Y(incJ)}が${jl/10000}万円以下なので 0円`:incJ<=450000?`給与所得${Y(incJ)}が45万円以下なので 均等割6,000円だけ`:`(${Y(incJ)}−43万−社保${Y(c.siP)})＝${Y(rt)}×10%−${Y(txAdj(rt))}＋均等割6,000`}
  else{F.shotoku='役員報酬0円なので 0円';F.jumin='役員報酬0円なので 0円'}
  return F}
// 計算式は1行に収まるように文字を少し縮める。スマホで9.5px（PC・タブレットは8.5px）でも収まらないときは、読める大きさのまま2行に折り返す
function txFit1(e){if(!e.clientWidth)return;e.classList.remove('wrap');e.style.fontSize='';const lo=innerWidth>640?8.5:9.5;let f=11;while(e.scrollWidth>e.clientWidth+1&&f>lo){f-=.5;e.style.fontSize=f+'px'}if(e.scrollWidth>e.clientWidth+1){e.classList.add('wrap');e.style.fontSize='11px'}}
{const ro=new ResizeObserver(es=>es.forEach(x=>txFit1(x.target)));new MutationObserver(m=>m.forEach(x=>x.addedNodes.forEach(n=>{if(n.nodeType!==1)return;if(n.matches('.txF'))ro.observe(n);n.querySelectorAll('.txF').forEach(e=>ro.observe(e))}))).observe(document.documentElement,{childList:true,subtree:true})}
// 計算のしかた（すべての計算式と端数処理を1つの表で見せる）
let txCalcOpen=false;
document.addEventListener('toggle',e=>{const d=e.target;if(d&&d.classList&&d.classList.contains('txCalcD'))txCalcOpen=d.open},true);
function txCalcTable(c){const t=c.t,o=t.office,ct=c.ct,Y=v=>Math.round(v).toLocaleString('ja-JP'),p=txF1000(Math.max(0,c.profit)),hb=txF1000(ct.houjin||0);
  const r=(k,f,a,cls)=>`<tr${cls?` class="${cls}"`:''}><th>${k}</th><td>${f}</td><td class="num">${a}</td></tr>`,h=x=>`<tr class="hd"><th colspan="3">${x}</th></tr>`;
  const cost=[['経費',c.exp],['出張旅費',c.trip],['社宅（家賃−個人負担）',c.shataku],['役員報酬',c.salY],['会社の社会保険',c.siC]].filter(x=>x[1]).map(x=>`${x[0]} ${Y(x[1])}`).join(' ＋ ');
  let b=h('🏢 会社の税金（1年間）');
  b+=r('税金を払う前の利益',`収入 ${Y(c.rev)} − 支出（${cost||'0'}）`,(c.profit<0?'▲':'')+txY(Math.abs(c.profit)));
  if(ct.red)b+=r('法人税・地方法人税・事業税','赤字（利益0円以下）なのでかかりません',txY(0));
  else{const jf=p<=4000000?`${Y(p)}×3.5%`:p<=8000000?`400万×3.5% ＋ ${Y(p-4000000)}×5.3%`:`400万×3.5% ＋ 400万×5.3% ＋ ${Y(p-8000000)}×7.0%`;
    b+=r('課税所得','利益の1,000円未満を切り捨て',txY(p));
    b+=r('法人税',p>8000000?`800万×15% ＋ ${Y(p-8000000)}×23.2%`:`${Y(p)}×15%（中小法人の年800万円までの税率）`,txY(ct.houjin));
    b+=r('地方法人税',`法人税 ${Y(hb)}（1,000円未満切り捨て）×10.3%`,txY(ct.chiho));
    b+=r('法人事業税',jf,txY(ct.jigyo));
    b+=r('特別法人事業税',`法人事業税 ${Y(ct.jigyo)}×37%`,txY(ct.toku));
    b+=r('法人県民税（法人税割）',`法人税 ${Y(hb)}×1.0%`,txY(ct.prefWari));
    b+=r(`法人市民税（法人税割）`,`法人税 ${Y(hb)}×${o.cityRate}%（${esc(o.yakusho||'市役所')}）`,txY(ct.cityWari))}
  b+=r('法人県民税（均等割）','資本金1,000万円以下：2万円＋森林湖沼環境税（1割）',txY(22000));
  b+=r('法人市民税（均等割）',`資本金1,000万円以下・従業者50人以下（${esc(o.yakusho||'市役所')}）`,txY(o.cityKinto));
  b+=r('会社の税金の合計','法人税等・県税・市税（100円未満はそれぞれ切り捨て）',txY(ct.total),'sum');
  const si=c.months[11].si;
  if(si){const rt=txRatesAt(c.months[11].n),hr=+(rt.rKenpo+(t.age40?rt.rKaigo:0)+rt.rShien).toFixed(2);
    b+=h('🏥 社会保険（1か月・3月分）');
    b+=r('標準報酬月額',`役員報酬 ${Y(c.sal)} → 健康保険 ${Y(si.ks)}／厚生年金 ${Y(si.ns)}`,'');
    b+=r('健康保険（＋介護・子ども子育て支援金）',`${Y(si.ks)}×${hr}%（健康保険${rt.rKenpo}%${t.age40?`＋介護${rt.rKaigo}%`:''}${rt.rShien?`＋支援金${rt.rShien}%`:''}）`,txY(si.hf));
    b+=r('厚生年金保険',`${Y(si.ns)}×${rt.rNenkin}%`,txY(si.nf));
    b+=r('子ども・子育て拠出金（会社だけ）',`${Y(si.ns)}×${rt.rKyoshutsu}%`,txY(si.ky));
    b+=r('本人負担（給与から天引き）',`健康保険と厚生年金をそれぞれ半分（50銭以下は切り捨て、50銭をこえたら切り上げ）`,txY(si.personal));
    b+=r('会社負担','合計 − 本人負担',txY(si.company));
    b+=r('1年間の合計',`会社 ${Y(c.siC)}／本人 ${Y(c.siP)}（年度の途中で料率が変わる月はその料率）`,txY(c.siC+c.siP),'sum')}
  else{b+=h('🏥 社会保険');b+=r('国民年金（本人）','月17,920円 × 12か月（令和8年度）',txY(17920*12));b+=r('国民健康保険（本人）','住所の市町村で決まります（ここでは計算していません）','—')}
  b+=h('👤 役員本人の所得税・住民税（1年間）');
  const y=c.salY;
  if(y>0){const sd=txSalDed(y),inc=y-sd,bs=txBasic(inc),tx=txF1000(Math.max(0,inc-bs-c.siP)),B=txITB(tx),rate=Math.round(B[1]*1000)/10;
    const mj=txJMin(c.fy),jl=txJLim(t),sdJ=txSalDed(y,mj),incJ=y-sdJ,tj=txF1000(Math.max(0,incJ-430000-c.siP)),adj=txAdj(tj);
    b+=r('給与収入',`${Y(c.sal)} × 12か月`,txY(y));
    b+=r('給与所得（所得税）',`${Y(y)} − 給与所得控除 ${Y(sd)}（最低74万円・令和8年分）`,txY(inc));
    b+=r('課税所得（所得税）',`${Y(inc)} − 基礎控除 ${Y(bs)} − 社会保険料 ${Y(c.siP)}（1,000円未満切り捨て）`,txY(tx));
    b+=r('所得税＋復興特別所得税',tx>0?`（${Y(tx)}×${rate}%${B[2]?` − ${Y(B[2])}`:''}）×102.1%（100円未満切り捨て）`:'課税所得が0円なのでかかりません',txY(c.pt.shotoku));
    b+=r('給与所得（住民税）',`${Y(y)} − 給与所得控除 ${Y(sdJ)}（最低${mj/10000}万円・${mj>700000?'令和9年度分から':'令和8年度分'}）`,txY(incJ));
    b+=r('住民税',incJ<=jl?`給与所得が${jl/10000}万円以下なのでかかりません（${esc(t.homeCity)}・扶養なしの場合）`:incJ<=450000?`給与所得が${jl/10000}万円を超えて45万円以下なので、均等割6,000円だけかかります`:`（${Y(incJ)} − 基礎控除43万 − 社会保険料 ${Y(c.siP)}）＝${Y(tj)} × 10%（市6%・県4%を別々に100円未満切り捨て） − 調整控除 ${Y(adj)} ＋ 均等割6,000（森林環境税・森林湖沼環境税を含む）`,txY(c.pt.jumin))}
  else b+=r('所得税・住民税','役員報酬が0円なのでかかりません',txY(0));
  if(y>0||c.trip){b+=h('👛 本人（役員）の口座へ振込（1年間）');
    b+=r('給与の手取り',`${Y(y)} − 社会保険 ${Y(c.siP)} − 所得税 ${Y(c.pt.shotoku)} − 住民税 ${Y(c.pt.jumin)}${c.shatakuP?` − 社宅の個人負担 ${Y(c.shatakuP)}`:''}`,txY(c.net));
    if(c.trip)b+=r('出張旅費（非課税）',`${Y(c.trip/12)} × 12か月（旅費規程にもとづく実費・日当）`,txY(c.trip));
    b+=r('口座振込の合計','給与の手取り ＋ 出張旅費',txY(c.net+c.trip),'sum')}
  return`<details class="txCalcD"${txCalcOpen?' open':''}><summary>🧮 計算のしかた（すべての計算式・端数処理）</summary><div class="txCalcW"><table class="txCalcT"><thead><tr><th>項目</th><th>計算式</th><th>金額</th></tr></thead><tbody>${b}</tbody></table></div>
    <p class="note">住民税は前の年の所得で決まります。ここでは前の年も同じ役員報酬だったとして計算しています。住民税がかからない所得の上限（扶養なし）は市町村で違い、常陸大宮市・那珂市は38万円、水戸市は42万円です（ほかの市町村は38万円で計算）。上限を超えても45万円以下なら、均等割6,000円だけがかかります。扶養している家族がいると、税金はこれより少なくなります。</p></details>`}
function txResultHTML(c){const t=c.t,o=t.office,ho=t.homeOffice,si=c.sal>0,tk=!!t.tokurei,fe=+t.fyEnd||3,dueM=(fe+1)%12+1;
  const lastSI=c.months[11].si,avgP=c.siP/12,avgC=c.siC/12;
  const dueText=`${dueM}月末`,due=`決算月（${fe}月）の2か月後の${dueM}月末`;
  const nk=String(o.nenkin||'年金事務所').replace(/または.*$/,'');
  const kokunen=si?0:17920*12;
  const comp=[si&&{l:nk,s:'社会保険・会社分（毎月末）',a:c.siC,p:'月',k:'siC'},{l:o.zeimusho||'税務署',s:`法人税など（${dueText}）`,a:c.ct.national,p:'年',k:'nat'},{l:o.kenzei||'県税事務所',s:`事業税・県民税（${dueText}）`,a:c.ct.pref,p:'年',k:'pref'},{l:o.yakusho||'市役所',s:`法人市民税（${dueText}）`,a:c.ct.city,p:'年',k:'city'}].filter(Boolean);
  const per=(si?[{l:nk,s:'社会保険・本人分（給与から天引き・毎月末）',a:c.siP,p:'月',k:'siP'}]:[{l:'日本年金機構',s:'国民年金（毎月）',a:kokunen,p:'月',k:'kokunen'}]).concat([
    {l:o.zeimusho||'税務署',s:tk?'所得税・天引き（7月10日・1月20日）':'所得税・天引き（毎月10日）',a:c.pt.shotoku,p:tk?'年2':'月',k:'shotoku'},
    {l:ho.yakusho||'市役所',s:tk?'住民税・天引き（12月10日・6月10日）':'住民税・天引き（毎月10日）',a:c.pt.jumin,p:tk?'年2':'月',k:'jumin'}]);
  {const F=txFormulas(c);comp.forEach(g=>{g.f=F[g.k]});per.forEach(g=>{g.f=F[g.k]})}
  const sum=l=>l.reduce((a,g)=>a+g.a,0),cT=sum(comp),pT=sum(per);
  const col=(ic,ti,l,tt)=>`<div class="txCol"><p class="txColT">${ic} ${ti}</p><p class="txBig num">${txY(tt)}</p><p class="txSub num">月平均 ${txY(tt/12)}</p>${l.map(g=>`<div class="txLine"><span class="txPay p${g.p==='月'?'m':g.p==='年'?'y':'y2'}">${g.p}</span><b>${esc(g.l)}</b><b class="num">${txY(g.a)}</b><small>${esc(g.s)}</small>${g.f?`<small class="txF" title="${g.f}">計算：${g.f.replace(/[＝＋−]/g,'<wbr>$&')}</small>`:''}</div>`).join('')}</div>`;
  const item=(name,who,when,mo,yr,note)=>`<div class="txItem"><small>${name}</small><p><b>${who}</b>が <u>${when}</u>払う</p><p class="txAmt num">${mo!=null?`月 ${txY(mo)} <span>（年 ${txY(yr)}）</span>`:`年 ${txY(yr)}`}</p>${note?`<small>${note}</small>`:''}</div>`;
  const none=x=>`<div class="txItem none">${x}</div>`;
  const two=(a,b)=>`<div class="txTwo"><div><p class="txWho c">🏢 会社分</p>${a}</div><div><p class="txWho p">👤 個人分</p>${b}</div></div>`;
  const card=(ic,color,ti,place,addr,body)=>`<section class="txCard" style="--tc:${color}"><div class="txCardH"><span class="txIc">${ic}</span><div><small>${ti}</small><b>${esc(place)}</b>${addr?`<small class="addr">〒${esc(addr)}</small>`:''}</div></div><div class="txCardB">${body}</div></section>`;
  let cards='';
  cards+=si?card('🏥','#e11d48','社会保険（健康保険・厚生年金）',o.nenkin||'年金事務所',o.nenkinAddr,two(item('社会保険料（会社負担）','会社','毎月末に',avgC,c.siC,'会社の口座から引き落とし'+(lastSI&&c.months[0].si&&lastSI.company!==c.months[0].si.company?'（月は平均。料率が年度の途中で変わります）':'')),item('社会保険料（本人負担）','会社','毎月末に',avgP,c.siP,`給与から天引きして、会社分と一緒に引き落とし（標準報酬月額 ${txY(lastSI?lastSI.ks:0)}）`)))
    :card('🏥','#e11d48','社会保険','加入なし（役員報酬0円）','',two(none('役員報酬0円のため、会社が払う社会保険はありません'),item('国民年金','あなた','毎月 翌月末までに',kokunen/12,kokunen,'国民健康保険は住所の市町村の納期に払います（金額は市町村で確かめてください）')));
  cards+=card('🏛️','#d97706','国の税金',o.zeimusho||'税務署（所在地の税務署）',o.zeimushoAddr,two(item('法人税＋地方法人税','会社',`${dueM}月末までに`,null,c.ct.national,c.ct.red?'赤字なので法人税はかかりません':'')+(c.ct.houjin>200000?'<p class="txWarn">⚠️ 法人税が年20万円を超えるので、翌年度から中間申告が必要です。</p>':''),item('源泉所得税（役員の所得税）','会社',tk?'7月10日と1月20日までに':'毎月10日までに',tk?null:c.pt.shotoku/12,c.pt.shotoku,'給与から天引きして、会社が納めます')));
  cards+=card('🏢','#7c3aed','県の税金',o.kenzei||'県税事務所',o.kenzeiAddr,two(item('法人事業税＋特別法人事業税＋法人県民税','会社',`${dueM}月末までに`,null,c.ct.pref,c.ct.red?'赤字でも県民税の均等割 ¥22,000（森林湖沼環境税を含む）はかかります':''),none('個人分はありません（個人の県民税は住民税に含まれ、市役所へ払います）')));
  cards+=card('🏤','#0d9488','市の税金',t.city===t.homeCity?(o.yakusho||'市役所'):`${o.yakusho||'市役所'}（会社分）／${ho.yakusho||'市役所'}（個人分）`,o.yakushoAddr||'',two(item(`法人市民税（→ ${esc(o.yakusho||'市役所')}）`,'会社',`${dueM}月末までに`,null,c.ct.city,c.ct.red?`赤字でも均等割 ${txY(o.cityKinto)} はかかります`:''),item(`個人住民税（→ ${esc(ho.yakusho||'市役所')}）`,'会社',tk?'12月10日と6月10日までに':'毎月10日までに',tk?null:c.pt.jumin/12,c.pt.jumin,'給与から天引きして、会社が納めます。前の年の所得で決まります')));
  const acct=si?card('👛','#2563eb','本人へ払うお金','本人（役員）の口座','',item('役員報酬（口座振込額）','会社','毎月の給料日に',c.net/12,c.net,'社会保険料・所得税・住民税を天引きした残り（月は平均）'+(c.shatakuP?`。社宅の個人負担分 年 ${txY(c.shatakuP)} も天引きします`:'')+(c.trip?`。このほか出張旅費 年 ${txY(c.trip)} を非課税で受け取ります`:''))):'';
  const row=(k,v)=>`<div class="txRow"><span>${k}</span><b>${v}</b></div>`;
  const after=c.profit-c.ct.total,neg=v=>v<0?'▲'+txY(-v):txY(v);
  const pl=(k,v,cls)=>`<div class="txPLr${cls?' '+cls:''}"><span>${k}</span><b class="num">${v}</b></div>`;
  return`<div class="txTop"><section class="txPL"><p class="txPLh">🏢 ${esc(fyl(c.fy))}の会社の利益（見込み・税金を払ったあと）${c.add?'<span class="txPLbadge">受入試算を反映中</span>':''}</p>
    <p class="txPLbig num${after<0?' neg':''}">${neg(after)}<small>月平均 ${neg(after/12)}</small></p>
    <div class="txPLt">${pl('【収入】','','hd')}${pl('年間見込み報酬（いまの利用者）',txY(c.base))}${c.add?pl(`受入試算の増収（あと${txSimPeople}人）`,txY(c.add),'sim'):''}${c.other?pl('給付費以外の収入',txY(c.other)):''}${pl('収入合計',txY(c.rev),'sum')}${pl('【支出】','','hd')}${pl('経費',txY(c.exp))}${c.trip?pl('出張旅費（本人に非課税で支給）',txY(c.trip)):''}${c.shataku?pl(`社宅（家賃 ${txY(c.rentY)} − 個人負担分 ${txY(c.shatakuP)}）`,txY(c.shataku)):''}${pl('役員報酬（基本給）',txY(c.salY))}${pl('会社の社会保険',txY(c.siC))}${pl('支出合計',txY(c.cost),'sum')}${pl('収支差額（税金を払う前の利益）',neg(c.profit),'sum')}${pl(`法人税・県税・市税（${dueText}に払う）`,txY(c.ct.total))}${pl('税金を払ったあとの利益',neg(after),after<0?'fin neg':'fin')}</div>
    <p class="txPLn">${c.profit<0?'赤字でも県民税・市民税の均等割はかかります。':`利益にかかる税金の割合は ${c.profit>0?(c.ct.total/c.profit*100).toFixed(1):'0'}%（均等割を含む）。`}${after<0?'この金額だけ会社のお金が減る目安です（運転資金に気をつけてください）。':'これが会社に残るお金（内部留保）の目安です。'}売上は、この年度（4月〜3月）の請求済みの月とこれからの予定を合わせた年間見込み報酬です${c.add?'。上の「何月にあと何人受入れできる？」で足した人の分も入っています':''}。</p></section>
  <section class="txHero"><div class="txHeroH"><span>1年間に払うお金（税金＋社会保険）</span><span>合計 <b class="num">${txY(cT+pT)}</b>（月平均 <b class="num">${txY((cT+pT)/12)}</b>）</span></div>
    <div class="txTwo">${col('🏢','会社が払う',comp,cT)}${col('👤','個人が払う',per,pT)}</div></section></div>
  <div class="txCards">${cards}</div>
  ${txCalcTable(c)}
  <section class="txCard" style="--tc:#d97706"><div class="txCardH"><span class="txIc">📝</span><div><small>役員本人</small><b>個人（役員）の税の申告</b></div></div><div class="txCardB">
    <div class="txOk"><b>✅ 基本は申告不要</b><p>役員報酬だけなら、会社が12月の給与で<b>年末調整</b>をして所得税を精算します。住民税も会社が${esc(ho.yakusho||'住所の市町村')}へ給与支払報告書（1月31日まで）を出すので、自分での手続きはありません。</p></div>
    <div class="txNg"><b>📝 確定申告が必要なとき</b><ul><li>給与以外の所得（副業・不動産など）が年20万円を超える</li><li>医療費控除を受ける</li><li>ふるさと納税を6か所以上にした（ワンストップ特例を使わない）</li><li>自分の会社にお金を貸して利息を受け取る、または家・土地・車などを会社に貸して賃料を受け取る（同族会社の役員は20万円以下でも申告が必要）</li></ul>
    <div class="txRows">${row('どこへ',`${esc(ho.zeimusho||'住所地の税務署')}（住所地の税務署）／e-Taxも可`)}${row('いつ','翌年2月16日〜3月15日')}${row('追加の税金を払う期限','3月15日（振替納税なら4月下旬）')}${row('住民税',`申告内容が${esc(ho.yakusho||'住所の市町村')}へ自動で届きます`)}</div></div></div></section>
  <p class="note">金額は目安です。売上はこの年度（4月〜3月）の売上見込みで、決算月が3月以外のときも同じ12か月で計算しています。計画相談支援・障害児相談支援の報酬は消費税が非課税です。法人税等は令和元年10月1日以後に開始した事業年度の税率（中小法人・資本金1億円以下）で、前期の事業税・繰越欠損金・中間申告は入れていません。所得税は令和8年分（基礎控除・給与所得控除の最低保障74万円）、住民税は令和8年度分（給与所得控除の最低保障65万円〔令和9年度分から74万円〕・基礎控除43万円・調整控除）、社会保険は協会けんぽ茨城支部の料率です。職員の給与にかかる社会保険・源泉所得税・住民税は入っていません。支払先は国税庁・茨城県・市町村・日本年金機構の管轄にもとづきます。最終確認は税理士にしてください。</p>`}
// 設定を変えたら、上の色つきの欄（会社の利益）と税金の欄の両方を描き直す
function txRefresh(){if(typeof lastR!=="undefined"&&lastR&&typeof renderAdviceTop==="function")renderAdviceTop(lastR);else renderTax()}
function txSet(k,v){const t=Object.assign({},S.settings.tax||{});t[k]=v;S.settings.tax=t;save();
  setTimeout(()=>{const a=document.activeElement,ak=a&&a.closest&&a.closest('.ahQ')&&a.dataset.tx;txRefresh();
  if(typeof v==='number')document.querySelectorAll(`#txBox [data-tx="${k}"]`).forEach(i=>{i.value=v?v.toLocaleString('ja-JP'):''});
  if(ak){const n=document.querySelector(`.ahQ [data-tx="${ak}"]`);if(n){n.focus();n.select&&n.select()}}},0)}
document.addEventListener('change',e=>{const el=e.target;if(!el.closest||!el.closest('#txBox,#advHeroTx'))return;
  if(el.dataset.tx){const k=el.dataset.tx;let v=el.type==='checkbox'?el.checked:el.value;if(k==='fyEnd')v=+v;if(['sal','expM','tripM','shatakuM','shatakuPM','otherY'].includes(k)){v=Math.max(0,Math.round(+String(v).normalize('NFKC').replace(/[,，¥円\s]/g,'')||0));el.value=v?v.toLocaleString('ja-JP'):''}
    if(k==='city'){const t=Object.assign({},S.settings.tax||{});t.city=v;delete t.office;S.settings.tax=t;save();{const b=$('#txBox');if(b)b.dataset.ready=''};txRefresh();return}
    if(k==='homeCity'){const t=Object.assign({},S.settings.tax||{});t.homeCity=v;delete t.homeOffice;S.settings.tax=t;save();{const b=$('#txBox');if(b)b.dataset.ready=''};txRefresh();return}
    txSet(k,v);return}
  if(el.dataset.txo||el.dataset.txh){const grp=el.dataset.txo?'office':'homeOffice',k=el.dataset.txo||el.dataset.txh;const t=Object.assign({},S.settings.tax||{});const o=Object.assign({},t[grp]||{});
    let v=el.value.trim();if(k==='cityRate')v=Math.max(0,+String(v).normalize('NFKC')||0);if(k==='cityKinto')v=Math.max(0,Math.round(+String(v).normalize('NFKC').replace(/[,，¥円\s]/g,'')||0));
    o[k]=v;t[grp]=o;S.settings.tax=t;save();txRefresh()}});
document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('#txBox [data-txreset]');if(!b)return;const t=Object.assign({},S.settings.tax||{});delete t.office;delete t.homeOffice;S.settings.tax=t;save();$('#txBox').dataset.ready='';txRefresh();toast('支払先と市の税率を、所在地の標準に戻しました')});
document.addEventListener('keydown',e=>{if((e.key==='Enter'||e.key===' ')&&e.target.closest&&e.target.closest('.txHc')){e.preventDefault();e.target.closest('.txHc').click()}});
