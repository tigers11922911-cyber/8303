#!/usr/bin/env python3
"""計画相談 管理PRO（外側アプリ）に法令・報酬の修正と機能改善を当てる。
使い方: python3 -I apply_improvements.py <入力html> <出力html>
埋め込みバンドル（最終の <script type=application/json>）は、中の様式アプリ（core.html）だけを直す（14）。"""
import base64
import gzip
import json
import re
import sys

src, dst = sys.argv[1], sys.argv[2]
html = open(src, encoding='utf-8').read()
marker = '<script type="application/json" id="ksEmbeddedBundle">'
head, sep, bundle = html.partition(marker)
assert sep, 'bundle marker not found'

def rep(old, new, count=1):
    global head
    n = head.count(old)
    if n != count:
        raise SystemExit(f'expected {count} match(es), found {n}: {old[:90]!r}')
    head = head.replace(old, new)

# ---------------------------------------------------------------- 1. 個別加算マスタ
start = head.index('// 令和6年度 個別業務系加算マスタ')
end = head.index('];', start) + 2
head = head[:start] + r"""// 令和6年度 個別業務系加算マスタ（令和6年4月改定後の単位数）
// when: base=計画作成/モニタリングの月, plan=計画作成の月, new=新規の計画作成月, mon=モニタリング月, extra=基本報酬のない月, all=いつでも
// max: 1か月に数えられる回数の上限（チップを押すたびに回数が増え、上限の次で解除）
const INDIV_ADDS=[
  {id:'mtg',name:'担当者会議実施',u:100,when:'mon',ex:['medM'],tip:'モニタリングの月に居宅等を訪問して面接し、サービス担当者会議を開いて計画の変更等を検討（医療・保育・教育連携の面談・会議と同じ月は併算定不可）'},
  {id:'mon',name:'提供時モニタリング',u:100,when:'base',ex:[],tip:'サービス事業所等を訪問し提供状況を直接確認・記録（相談支援専門員1人につき1月39件まで）'},
  {id:'medM',name:'医療・保育・教育連携(面談・会議)',u:m=>(m==='◎'||m==='計')?200:300,when:'base',ex:['mtg'],tip:'医療・保育・教育機関等との面談・会議で情報を受け計画等に反映（計画作成月200／モニタリング月300単位）'},
  {id:'medV',name:'医療連携(通院同行)',u:300,max:3,when:'base',ex:[],tip:'通院に同行して医療機関へ情報提供（1回300単位・月3回まで・同一医療機関は月1回）。基本報酬のない月は「集中支援(通院同行)」'},
  {id:'medI',name:'医療・教育連携(情報提供)',u:150,when:'base',ex:[],tip:'医療・保育・教育機関等の求めに応じて情報提供（150単位）。基本報酬のない月は「集中支援(情報提供)」'},
  {id:'hosp1',name:'入院時情報連携Ⅰ(訪問)',u:300,when:'all',ex:['hosp2'],tip:'入院時に病院等を訪問して心身の状況・生活環境等の情報を提供（令和6年度改定：200→300単位）'},
  {id:'hosp2',name:'入院時情報連携Ⅱ(文書等)',u:150,when:'all',ex:['hosp1'],tip:'訪問以外の方法で医療機関へ情報提供（令和6年度改定：100→150単位）'},
  {id:'disch',name:'退院・退所加算',u:300,max:3,when:'plan',ex:['initX'],tip:'入院・入所中に病院等と連携して情報を受け、退院・退所後の計画を作成（1回300単位・3回まで／令和6年度改定：200→300単位／初回加算とは併算定不可）'},
  {id:'initX',name:'初回加算の上乗せ(3か月超)',u:300,max:3,when:'new',ex:['disch'],tip:'契約日から計画案の交付まで3か月以上かかり、3か月目以降の月に月2回以上居宅等を訪問して面接した場合、その月数×300単位（3か月分まで・令和6年度新設）'},
  {id:'remote',name:'遠隔地訪問加算',u:300,max:6,when:'all',ex:[],tip:'特別地域加算の対象地域に住み、事業所から一定以上離れた利用者の居宅・病院等を訪問して、初回加算・入院時情報連携・退院退所・医療等連携・集中支援などを算定した回数分（1回300単位・令和6年度新設）'},
  {id:'conc',name:'集中支援(訪問)',u:300,when:'extra',ex:[],tip:'計画作成・モニタリングの月以外に、本人の求め等で月2回以上居宅等を訪問して面接（300単位／月）'},
  {id:'concM',name:'集中支援(会議開催)',u:300,when:'extra',ex:[],tip:'計画作成・モニタリングの月以外に、サービス担当者会議を開いて調整（300単位／月）'},
  {id:'concP',name:'集中支援(会議参加)',u:300,when:'extra',ex:[],tip:'計画作成・モニタリングの月以外に、事業所等が開く会議に参加（300単位／月）'},
  {id:'concV',name:'集中支援(通院同行)',u:300,max:3,when:'extra',ex:[],tip:'計画作成・モニタリングの月以外に通院へ同行して情報提供（1回300単位・月3回まで）'},
  {id:'concI',name:'集中支援(情報提供)',u:150,when:'extra',ex:[],tip:'計画作成・モニタリングの月以外に、福祉サービス等提供機関の求めに応じて情報提供（150単位）'}
];""" + head[end:]

rep("const addAllow=(a,mk_)=>a.when==='all'||(a.when==='base'&&!!mk_)||(a.when==='mon'&&mk_==='●')||(a.when==='extra'&&!mk_);",
    "const addAllow=(a,mk_)=>a.when==='all'||(a.when==='base'&&!!mk_)||(a.when==='plan'&&(mk_==='◎'||mk_==='計'))||(a.when==='new'&&mk_==='計')||(a.when==='mon'&&mk_==='●')||(a.when==='extra'&&!mk_);\n"
    "const addCnt=(p,a)=>{const n=+((p&&p.cnt&&p.cnt[a.id])||1);return Math.max(1,Math.min(a.max||1,n))};")

rep("return p.adds.reduce((s,id)=>{const a=INDIV_ADDS.find(x=>x.id===id);return(a&&addAllow(a,mk_))?s+addUnitVal(a,mk_):s},0);",
    "return p.adds.reduce((s,id)=>{const a=INDIV_ADDS.find(x=>x.id===id);return(a&&addAllow(a,mk_))?s+addUnitVal(a,mk_)*addCnt(p,a):s},0);")

# 退院・退所加算と初回加算の重複判定は、その月に実際に数えられるときだけ
rep("const hasDisch=M!=null&&(getProg(M,c.id).adds||[]).includes('disch');",
    "const hasDisch=M!=null&&mk_==='計'&&(getProg(M,c.id).adds||[]).includes('disch');")

# ---------------------------------------------------------------- 2. 機能強化型の取扱件数要件・処遇改善加算
rep("function unitOf(kid,mk_,low){const st=S.settings;return",
    """// 機能強化型は「取扱件数40件未満」が要件。満たさない月は通常（Ⅰ／40件以上の部分はⅡ）の単位で計算する
const NGM={};
function toriAt(M){const staff=Math.max(+S.settings.staff||1,0.5);let sum=0;for(let k=1;k<=6;k++)sum+=S.clients.filter(c=>mark(c,M-k)).length;return(sum/6)/staff}
function tierNG(M){if(M==null||(S.settings.tier||'std')==='std')return false;if(!(M in NGM))NGM[M]=toriAt(M)>=40;return NGM[M]}
// 令和8年度臨時改定：相談支援の処遇改善加算（令和8年6月サービス提供分から・一律5.1%）
const SHOGU_FROM=2026*12+5;
function unitOf(kid,mk_,low,M){if(tierNG(M)){const s=TIERS.std;return mk_==='●'?(kid?(low?S.settings.mC2:s.mC):(low?S.settings.mA2:s.mA)):(mk_==='◎'||mk_==='計')?(kid?(low?S.settings.pC2:s.pC):(low?S.settings.pA2:s.pA)):0}
  const st=S.settings;return""")

rep("const base=unitOf(kid,mk_,low);", "const base=unitOf(kid,mk_,low,M);")
rep("if(!base&&!indiv)return{base:0,dup:0,pred:0,dedBcp:0,dedAbuse:0,dedPub:0,ded:0,sp:0,taisei:0,init:0,indiv:0,units:0,yen:0};\n  if(!base)return{base:0,dup:0,pred:0,dedBcp:0,dedAbuse:0,dedPub:0,ded:0,sp:0,taisei:0,init:0,indiv,units:indiv,yen:Math.floor(indiv*(+st.yen||10))};",
    "const shoguOf=u=>(M!=null&&M>=SHOGU_FROM&&+st.shogu)?Math.round(u*(+st.shogu)/100):0;\n"
    "  if(!base&&!indiv)return{base:0,dup:0,pred:0,dedBcp:0,dedAbuse:0,dedPub:0,ded:0,sp:0,taisei:0,init:0,indiv:0,shogu:0,units:0,yen:0};\n"
    "  if(!base){const sh=shoguOf(indiv);return{base:0,dup:0,pred:0,dedBcp:0,dedAbuse:0,dedPub:0,ded:0,sp:0,taisei:0,init:0,indiv,shogu:sh,units:indiv+sh,yen:Math.floor((indiv+sh)*(+st.yen||10))}}")
rep("const units=Math.max(0,pred-ded+sp+taisei+init+indiv);\n  return{base,dup,pred,dedBcp,dedAbuse,dedPub,ded,sp,taisei,init,indiv,units,yen:Math.floor(units*(+st.yen||10))};",
    "const sub=Math.max(0,pred-ded+sp+taisei+init+indiv),shogu=shoguOf(sub),units=sub+shogu;\n"
    "  return{base,dup,pred,dedBcp,dedAbuse,dedPub,ded,sp,taisei,init,indiv,shogu,units,yen:Math.floor(units*(+st.yen||10))};")

# 計算のたびに機能強化型判定のキャッシュを捨てる（データが変わるため）
rep("  const ms=fyx!=null?Array.from({length:12},(_,i)=>fyx*12+3+i):fyMonths();",
    "  for(const k in NGM)delete NGM[k];\n  const ms=fyx!=null?Array.from({length:12},(_,i)=>fyx*12+3+i):fyMonths();")

# 逓減額の試算は同じ月のMを渡す（機能強化型判定を反映）
rep("(k&&r.lows[i])?b+(money(r.c,k,false)-money(r.c,k,true)):b",
    "(k&&r.lows[i])?b+(money(r.c,k,false,R.ms[i])-money(r.c,k,true,R.ms[i])):b")

rep("presetVer:'v50'};", "presetVer:'v50',shogu:0};")

# ---------------------------------------------------------------- 3. 内訳表示
rep("      if(d.indiv)parts.push(`個別+${d.indiv}`);",
    "      if(d.indiv)parts.push(`個別+${d.indiv}`);\n      if(d.shogu)parts.push(`処遇+${d.shogu}`);")
rep("const key=[x.low?1:0,x.c.special?1:0,x.c.careDup||0,d.indiv||0,d.units].join('|');",
    "const key=[x.low?1:0,x.c.special?1:0,x.c.careDup||0,d.indiv||0,d.shogu||0,d.units].join('|');")

# ---------------------------------------------------------------- 4. 個別加算チップ（回数）
rep("${availAdds.map(a=>{const on=curAdds.includes(a.id),uv=addUnitVal(a,k);return`<button type=\"button\" class=\"addChip${on?' on':''}\" data-wadd=\"${a.id}\" title=\"${esc(a.tip)}\">${on?'✓ ':''}${esc(a.name)} +${uv}</button>`}).join('')}",
    "${availAdds.map(a=>{const on=curAdds.includes(a.id),uv=addUnitVal(a,k),n=on?addCnt(p,a):0;return`<button type=\"button\" class=\"addChip${on?' on':''}\" data-wadd=\"${a.id}\" aria-pressed=\"${on}\" title=\"${esc(a.tip+(a.max>1?'（押すたびに回数が増え、'+a.max+'回の次で解除）':''))}\">${on?'✓ ':''}${esc(a.name)} +${uv}${a.max>1&&on?'×'+n:''}</button>`}).join('')}")

rep("""    if(p.adds.includes(aid)){p.adds=p.adds.filter(x=>x!==aid)}
    else{p.adds=p.adds.filter(x=>!(a.ex||[]).includes(x));p.adds.push(aid);""",
    """    const n=addCnt(p,a);
    if(p.adds.includes(aid)&&a.max>1&&n<a.max){p.cnt=p.cnt||{};p.cnt[aid]=n+1;commit();toast(`${a.name}：${n+1}回`);return}
    if(p.adds.includes(aid)){p.adds=p.adds.filter(x=>x!==aid);if(p.cnt){delete p.cnt[aid];if(!Object.keys(p.cnt).length)delete p.cnt}}
    else{p.adds=p.adds.filter(x=>!(a.ex||[]).includes(x));if(p.cnt)(a.ex||[]).forEach(x=>delete p.cnt[x]);p.adds.push(aid);""")

# ---------------------------------------------------------------- 5. 設定画面
rep("""    <div class="sumBar${staffOk?'':' warn'}"><span>体制加算合計（全利用者に毎月算定）""",
    """    <div class="row"><label for="sb-shogu">福祉・介護職員等処遇改善加算（令和8年6月〜・相談支援は新設）<small>令和8年度臨時改定で計画相談・障害児相談も対象に（一律5.1%）。キャリアパス要件Ⅰ・Ⅱと職場環境等要件、処遇改善計画書の届出が必要（令和8年度は誓約で可）。加算額は全額を賃金改善に充てます</small></label><select id="sb-shogu" data-ta="shogu">${opt([[0,'算定しない'],[5.1,'算定する（5.1%・令和8年6月提供分から）']],+st.shogu||0)}</select></div>
    <div class="sumBar${staffOk?'':' warn'}"><span>体制加算合計（計画作成・モニタリングの請求1件ごとに算定）""")

# ---------------------------------------------------------------- 6. 助言：処遇改善・機能強化型の件数要件・体制加算の文言
rep("t:`未取得の体制加算（全利用者毎月対象）の取得検討`,d:`体制加算は<b>全利用者の毎月の請求に上乗せ</b>されるため",
    "t:`未取得の体制加算の取得検討`,d:`体制加算は<b>計画作成・モニタリングの請求1件ごとに上乗せ</b>されるため")
rep("  // 4. 機能強化型ステップアップ試算",
    """  // 3b. 令和8年度臨時改定：処遇改善加算（相談支援は令和8年6月から新設）
  if(!(+st.shogu)&&R.ms[R.ms.length-1]>=SHOGU_FROM){
    const est=R.rows.reduce((a,r)=>a+r.mks.reduce((b,k,i)=>{const M=R.ms[i];if(M<SHOGU_FROM)return b;const d=unitDetail(r.c,k,r.lows[i],M);return b+Math.floor(Math.round(d.units*0.051)*(+st.yen||10))},0),0);
    if(est>0)advs.push({cls:'t-law',badge:'⚖ 令和8年度改定',imp:`約 ＋${yen(est)}/年度`,t:'処遇改善加算（5.1%）の届出を検討してください',d:'令和8年度の臨時改定で、計画相談支援・障害児相談支援も<b>令和8年6月サービス提供分から</b>処遇改善加算の対象になりました（一律5.1%）。キャリアパス要件Ⅰ・Ⅱと職場環境等要件が必要ですが、令和8年度中は処遇改善計画書での<b>誓約</b>でも算定できます。加算額は全額を職員の賃金改善に充てる必要があります。届出期限は指定権者（茨城県・市）の案内で確認してください。',act:'settings',actLbl:'設定で試算する →'});
  }
  // 3c. 機能強化型なのに取扱件数40件以上の月
  if(st.tier!=='std'){
    const ngMs=R.ms.filter(M=>tierNG(M));
    if(ngMs.length)advs.push({cls:'t-warn',badge:'🚨 機能強化型の要件',imp:`${ngMs.length}か月`,t:'取扱件数40件以上の月は機能強化型を算定できません',d:`${ngMs.map(ml).join('・')}は前6か月平均の取扱件数が1人40件以上のため、機能強化型の要件（40件未満）を満たしません。これらの月は<b>通常のサービス利用支援費（Ⅰ・40件以上の部分はⅡ）</b>で計算しています。相談支援専門員の増員や受入時期の調整を検討してください。`,act:'settings',actLbl:'人員を見直す →'});
  }
  // 4. 機能強化型ステップアップ試算""")

# ---------------------------------------------------------------- 7. 法令早見表
rep('title="令和6年度 関係法令・報酬早見表"', 'title="関係法令・報酬早見表（令和6年度改定・令和8年度臨時改定）"')
rep('<p class="sm">令和6年度障害福祉サービス等報酬改定・障害者総合支援法・児童福祉法準拠</p>',
    '<p class="sm">令和6年度障害福祉サービス等報酬改定（令和6年4月）・令和8年度臨時改定（令和8年6月）・障害者総合支援法・児童福祉法。<b>請求の前に、最新の告示・留意事項通知・Q&amp;Aと指定権者（県・市）の資料で必ず確認してください。</b></p>')
rep("<td>前6月平均<b>40件以上</b>の超過分：floor((平均-39)×人員)件</td></tr>\n      </tbody>\n    </table>",
    "<td>前6月平均<b>40件以上</b>の超過分：floor((平均-39)×人員)件</td></tr>\n      </tbody>\n    </table>\n"
    "    <div class=\"lawBox\"><b>機能強化型の注意</b><br>・機能強化型はどの区分も<b>取扱件数40件未満</b>が要件です。40件以上の月は通常のサービス利用支援費（Ⅰ・Ⅱ）になります（このアプリも自動でそう計算します）。<br>・令和6年度改定で（Ⅰ）〜（Ⅲ）に<b>協議会への定期的な参画</b>・基幹相談支援センターの取組への参加が加わりました。複数事業所の協働による体制確保も一定の要件で認められます。<br>・このほか24時間の連絡体制、事例検討会への参加、運営規程への記載など区分ごとの要件があります。</div>")

old_indiv = head[head.index('<tr><td><b>個別業務系加算（参考）</b>'):]
old_indiv = old_indiv[:old_indiv.index('</tr>') + 5]
rep(old_indiv, """<tr><td><b>入院時情報連携加算</b></td><td class="r">Ⅰ:300／Ⅱ:150</td><td>令和6年度改定で引上げ（旧200／100）。Ⅰは病院等を訪問、Ⅱは文書等で情報提供。</td></tr>
        <tr><td><b>退院・退所加算</b></td><td class="r">300／回</td><td>令和6年度改定で引上げ（旧200）。計画作成の月に算定・3回まで。初回加算とは併算定不可。</td></tr>
        <tr><td><b>医療・保育・教育機関等連携加算</b></td><td class="r">200〜300</td><td>面談・会議（計画作成月200／モニタリング月300）、通院同行300／回（月3回まで）、情報提供150。計画作成・モニタリングの月に算定。</td></tr>
        <tr><td><b>集中支援加算</b></td><td class="r">150〜300</td><td>計画作成・モニタリングの月<b>以外</b>に算定。訪問300・会議開催300・会議参加300（各／月）、通院同行300／回、情報提供150。</td></tr>
        <tr><td><b>サービス担当者会議実施／提供時モニタリング</b></td><td class="r">各100</td><td>担当者会議実施はモニタリング月。提供時モニタリングは相談支援専門員1人につき月39件まで。</td></tr>
        <tr><td><b>遠隔地訪問加算</b></td><td class="r">300／回</td><td>令和6年度新設。特別地域加算の対象地域に住み、事業所から一定以上離れた利用者を訪問して、初回加算・入院時情報連携・退院退所・医療等連携・集中支援等を算定した回数分。</td></tr>
        <tr><td><b>初回加算の上乗せ</b></td><td class="r">300×月数</td><td>令和6年度新設。契約から計画案交付まで3か月以上かかり、3か月目以降に月2回以上訪問・面接した月数分（3か月まで）。</td></tr>""")

old_mon = head[head.index('<tr><td><b>一般の在宅サービス</b></td>'):]
old_mon = old_mon[:old_mon.index('<tr><td><b>18歳到達（児→者）</b>')]
rep(old_mon, """<tr><td><b>3か月ごと</b></td><td>居宅介護・重度訪問介護・同行援護・行動援護・短期入所・就労移行支援・自立訓練・就労定着支援・自立生活援助・日中サービス支援型共同生活援助。</td></tr>
        <tr><td><b>6か月ごと</b></td><td>生活介護・就労継続支援A型/B型・共同生活援助（日中サービス支援型以外）・地域移行支援・地域定着支援（65歳以上で介護保険のケアマネジメントを受けていない人は3か月ごと）。</td></tr>
        <tr><td><b>施設入所支援・療養介護・重度障害者等包括支援</b></td><td><b>6か月ごと</b>（平成30年度から1年→6か月に短縮）。</td></tr>
        <tr><td><b>障害児相談支援</b></td><td>通所給付決定のとき市町村が個別に定めます（受給者証の記載が正）。</td></tr>
        <tr><td colspan="2"><small>※上記は「標準」です。市町村が本人の状況を踏まえて個別に決め、受給者証に書かれた期間が優先します。</small></td></tr>
        """)

rep("※いずれも要件不備が発覚した場合、<b>基準を満たさなくなった時点まで遡及返還</b>の対象となります。</div>",
    """※いずれも要件不備が発覚した場合、<b>基準を満たさなくなった時点まで遡及返還</b>の対象となります。</div>
    <h3 class="lawSec">5. 令和8年度臨時改定（令和8年6月サービス提供分から）</h3>
    <div class="lawBox"><b>福祉・介護職員等処遇改善加算が相談支援にも新設（一律5.1%）</b><br>・対象：計画相談支援・障害児相談支援・地域相談支援（令和8年4・5月は対象外）。<br>・計算：基本報酬＋各種加算・減算の合計単位数×5.1%（1単位未満四捨五入）。<br>・要件：キャリアパス要件Ⅰ（任用・賃金体系）・Ⅱ（研修計画）と職場環境等要件。令和8年度は処遇改善計画書で令和9年3月末までの整備を誓約すれば算定可。<br>・加算額は全額を職員の賃金改善に充て、年度終了後に実績報告が必要です。</div>
    <h3 class="lawSec">6. 日々の業務に関わるその他の法令</h3>
    <div class="lawBox">・<b>個人情報保護法</b>：障害・病歴は「要配慮個人情報」。取得や第三者提供（担当者会議での共有を含む）は本人・家族の文書同意を取り、このアプリのバックアップファイルも鍵のかかる場所で保管してください。<br>・<b>障害者差別解消法</b>：令和6年4月から民間事業者も合理的配慮の提供が義務です。<br>・<b>障害者虐待防止法</b>：虐待を受けたと思われる人を見つけたら市町村へ通報する義務があります。<br>・<b>記録の保存</b>：計画相談支援の記録は運営基準でサービス完結の日から5年間保存（条例で年数が異なる場合あり）。<br>・<b>次の報酬改定</b>：令和9年度（2027年4月）に定期改定の予定です。単位数が変わったら「設定」で更新してください。</div>""")

head = head.replace('（全利用者に毎月）。Ⅰは基幹センター', '（計画作成・モニタリングの請求ごと）。Ⅰは基幹センター')
head = head.replace('全利用者に毎月算定。</td>', '請求1件ごとに算定。</td>')
head = head.replace('＋年1回研修＋公表。全利用者に毎月。</td>', '＋年1回研修＋公表。請求1件ごと。</td>')

rep("const addNames=(p.adds||[]).map(id=>{const a=INDIV_ADDS.find(x=>x.id===id);return a?a.name:''}).filter(Boolean).join('・');",
    "const addNames=(p.adds||[]).map(id=>{const a=INDIV_ADDS.find(x=>x.id===id);return a?a.name+(a.max>1?'×'+addCnt(p,a):''):''}).filter(Boolean).join('・');")

# ---------------------------------------------------------------- 8. データ保全・CSV
rep("  try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){}",
    "  try{localStorage.setItem(KEY,JSON.stringify(S));save.warned=false}catch(e){if(!save.warned){save.warned=true;setTimeout(()=>{try{toast('⚠ 端末の保存容量がいっぱいで自動保存できませんでした。「💾 保存」でファイルに書き出してください')}catch(_){alert('端末に保存できませんでした。「保存」でファイルに書き出してください')}},0)}}\n"
    "  if(!save.asked&&navigator.storage&&navigator.storage.persist){save.asked=true;navigator.storage.persist().catch(()=>{})}")
rep("const csv='\\uFEFF'+rows.map(r=>r.map(v=>`\"${String(v??'').replace(/\"/g,'\"\"')}\"`).join(',')).join('\\r\\n');",
    "const csvCell=v=>{let t=String(v??'');if(typeof v==='string'&&/^[=+\\-@\\t\\r]/.test(t))t=\"'\"+t;return`\"${t.replace(/\"/g,'\"\"')}\"`};\n"
    "  const csv='\\uFEFF'+rows.map(r=>r.map(csvCell).join(',')).join('\\r\\n');")

# ---------------------------------------------------------------- 9. スマホ表示
rep(".nav{z-index:5;position:fixed;inset:auto 0 0 0;display:grid;grid-template-columns:repeat(6,1fr);",
    ".nav{z-index:5;position:fixed;inset:auto 0 0 0;display:grid;grid-template-columns:repeat(7,1fr);")
rep(".view[hidden]{display:none}\n</style>",
    ".view[hidden]{display:none}\n"
    "@media(max-width:600px){.top{padding:9px 12px;gap:8px}.top .logo{width:30px;height:30px;font-size:16px}.top h1{font-size:16px}.top h1 .pro{display:none}.palDot{width:17px;height:17px}.fy{gap:5px}.nav a{font-size:10px;padding:0 1px}.nav a b{font-size:16px}.fyb .btn{white-space:nowrap;padding-inline:9px}}\n"
    "@media(max-width:900px){.top .bsub{display:none}.top .brand{flex:1 1 auto}.top .fy{flex:none}.top .fy>*{flex:none}.top select{min-width:7.5em}}\n"
    "@media(max-width:560px){.top{flex-wrap:wrap}.top .brand{flex:1 1 100%}.top .fy{flex:1 1 100%;justify-content:space-between}}\n</style>")

# ---------------------------------------------------------------- 10. iPad 幅の見出し（色ボタンとボタンが重なる）
rep("@media(max-width:600px){.lawBtn span,.prtBtn span{display:none}.fy>label{display:none}}",
    "@media(max-width:900px){.lawBtn span,.prtBtn span{display:none}.fy>label{display:none}}")

# ---------------------------------------------------------------- 11. 利用者の詳細画面から「まとめ入力」を開く
rep('data-ftab="ichiran">様式①〜⑧（HTML/PDF）</button>',
    'data-ftab="ichiran">様式①〜⑧（HTML/PDF）</button><button type="button" class="btn pri" data-a="forms" data-id="${esc(id)}" data-ftab="master" title="全部の項目を1画面で入力（入力した内容は様式①〜⑧・計画案・会議録などに反映）">✏️ まとめ入力</button>')

# ---------------------------------------------------------------- 12. サービスをプルダウンで選ぶ（一覧にないものは「その他」で手入力）
rep("""function svRow(n){return`<div class="svr"><input class="svn" list="svcDL" value="${esc(n||'')}" placeholder="サービス名を選ぶ・入力" autocomplete="off"><span class="svp"></span><button type="button" class="svx" data-a="delsvc" aria-label="このサービスを削除">×</button></div>`}""",
    """function svRow(n){n=typeof n==='string'?n.trim():'';const known=SVA.includes(n)||SVC.includes(n);const o=x=>`<option value="${esc(x)}"${x===n?' selected':''}>${esc(x)}</option>`;
  return`<div class="svr"><select class="svn" aria-label="サービス"><option value="">サービスを選ぶ</option>${n&&!known?`<optgroup label="今の登録（一覧にない名前）"><option value="${esc(n)}" selected>${esc(n)}</option></optgroup>`:''}<optgroup label="障害福祉サービス・地域相談支援（者）">${SVA.map(o).join('')}</optgroup><optgroup label="障害児通所支援（児）">${SVC.map(o).join('')}</optgroup><option value="__other__">その他（一覧にないサービスを入力）</option></select><span class="svp"></span><button type="button" class="svx" data-a="delsvc" aria-label="このサービスを削除">×</button></div>`}""")
rep("  if(e.target.name==='city'||e.target.name==='area'||e.target.name==='freq'||e.target.name==='isNew'||e.target.name==='careDup'||e.target.name==='kind'||e.target.name==='status'||e.target.classList.contains('svn')){formAuto(true);return}",
    "  if(e.target.classList.contains('svn')&&e.target.value==='__other__'){const inp=document.createElement('input');inp.className='svn';inp.type='text';inp.placeholder='サービス名を入力';inp.autocomplete='off';e.target.replaceWith(inp);inp.focus();formAuto(true);return}\n"
    "  if(e.target.name==='city'||e.target.name==='area'||e.target.name==='freq'||e.target.name==='isNew'||e.target.name==='careDup'||e.target.name==='kind'||e.target.name==='status'||e.target.classList.contains('svn')){formAuto(true);return}")

# ---------------------------------------------------------------- 15. まとめ画面の4つの数字（カード）を押すと、その中身へ移る
# 売上見込み→年度の内訳、今月の見込み→今月の内訳、利用中の利用者→台帳、月平均の件数→月別の表
rep('<div class="kpi main">',
    '<div class="kpi main" data-kgo="all" role="button" tabindex="0" title="押すと年度の金額の内訳が開きます" aria-label="${fyl(st.fy)}の売上見込みの内訳を開く">')
rep('<div class="kpi k-mo">',
    '<div class="kpi k-mo" data-kgo="${nowCol?nowCol.M:\'bars\'}" role="button" tabindex="0" title="${nowCol?\'押すと今月の金額の内訳が開きます\':\'押すと月別の表へ移ります\'}" aria-label="${nowCol?\'今月の見込みの内訳を開く\':\'月別の売上見込みの表へ移る\'}">')
rep('<div class="kpi k-us">',
    '<div class="kpi k-us" data-kgo="people" role="button" tabindex="0" title="押すと台帳（利用者の一覧）へ移ります" aria-label="台帳（利用者の一覧）へ移る">')
rep('<div class="kpi k-av">',
    '<div class="kpi k-av" data-kgo="bars" role="button" tabindex="0" title="押すと月別の件数の表へ移ります" aria-label="月別の売上見込みと件数の表へ移る">')
rep(".kpi::before{", ".kpi[data-kgo]{cursor:pointer;transition:transform .12s,box-shadow .15s,border-color .15s;-webkit-tap-highlight-color:transparent}.kpi[data-kgo]:hover{border-color:color-mix(in srgb,var(--pri) 45%,var(--line))}.kpi[data-kgo]:active{transform:scale(.985)}.kpi[data-kgo]:focus-visible{outline:3px solid color-mix(in srgb,var(--pri) 55%,transparent);outline-offset:2px}\n.kpi[data-kgo]::after{content:'›';position:absolute;right:14px;top:9px;font-size:22px;font-weight:700;line-height:1;opacity:.45}\n#v-home h2.sec{scroll-margin-top:110px}.panel.kgoFlash{animation:kgoFlash 1.6s ease}@keyframes kgoFlash{0%,60%{box-shadow:0 0 0 3px var(--pri)}100%{box-shadow:var(--sh)}}\n.kpi::before{")
rep("""$('#bars').addEventListener('keydown',e=>{if(e.key!=='Enter')return;const b=e.target.closest('[data-mm]');if(b){e.preventDefault();askBk(b.dataset.mm)}});""",
    """$('#bars').addEventListener('keydown',e=>{if(e.key!=='Enter')return;const b=e.target.closest('[data-mm]');if(b){e.preventDefault();askBk(b.dataset.mm)}});
function kpiGo(v){
  if(v==='people'){location.hash='#people';return}
  if(v==='bars'){const sw=$('#swp'),h=sw&&sw.previousElementSibling,pn=$('#bars').closest('.panel');(h||sw).scrollIntoView({behavior:'smooth',block:'start'});if(pn){pn.classList.remove('kgoFlash');void pn.offsetWidth;pn.classList.add('kgoFlash')}return}
  breakdown(v)}
$('#kpis').addEventListener('click',e=>{const k=e.target.closest('[data-kgo]');if(k)kpiGo(k.dataset.kgo)});
$('#kpis').addEventListener('keydown',e=>{if(e.key!=='Enter'&&e.key!==' ')return;const k=e.target.closest('[data-kgo]');if(k){e.preventDefault();kpiGo(k.dataset.kgo)}});""")

# ---------------------------------------------------------------- 16. 試算：どこに・いつ・いくら払うか（会社の税金・社会保険・役員の手取り）
# 計算と画面の中身は tax_section.js（税金＆手取りシミュレーターと同じ式）。売上は年度の売上見込みを使う
import os
TAX_JS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tax_section.js'), encoding='utf-8').read()
TAX_CSS = r"""<style>
.txJump{margin:0 0 12px}
#txSec{scroll-margin-top:110px}
#txBox{display:grid;gap:12px;margin-bottom:22px}
.txSet{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:10px 14px;box-shadow:var(--sh)}
.txSet>summary,.txSet2>summary{cursor:pointer;font-weight:800;padding:4px 0;color:var(--ink)}
.txSet2{margin-top:8px;border-top:1px dashed var(--line);padding-top:6px}.txSet2>summary{font-size:13px;color:var(--sub)}
.txGrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px 14px;margin:8px 0}
@media(max-width:640px){.txGrid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.txGrid label.txChk{grid-column:1/-1}.txGrid label{min-width:0}.txGrid small{line-height:1.4}}
.txPL{background:var(--card);border:2px solid #0d9488;border-radius:18px;padding:12px 14px;box-shadow:var(--sh)}.txPLh{margin:0;font-size:13px;font-weight:800;color:var(--sub)}
.txPLbig{margin:2px 0 8px;font-size:30px;font-weight:900;color:#0f766e;display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px}.txPLbig.neg{color:#dc2626}.txPLbig small{font-size:13px;font-weight:700;color:var(--sub)}
.txPLt{display:grid;gap:2px;font-size:13px}.txPLr{display:flex;justify-content:space-between;gap:10px;padding:3px 2px}.txPLr span{color:var(--sub)}.txPLr.sum{border-top:1px solid var(--line);font-weight:800}.txPLr.hd{margin-top:6px;padding-bottom:0}.txPLr.hd span{color:var(--ink);font-weight:900;font-size:12.5px}.txPLr.hd b{display:none}.txPLr.sum span{color:var(--ink)}.txPLr.fin{border-top:2px solid #0d9488;font-weight:900;font-size:14.5px}.txPLr.fin span{color:var(--ink)}.txPLr.fin b{color:#0f766e}.txPLr.fin.neg b{color:#dc2626}
.txPLn{margin:8px 0 0;font-size:11.5px;color:var(--sub)}
.hcItem.txHc{cursor:pointer;background:rgb(255 255 255/.2);border-color:rgb(255 255 255/.45);font-size:12.5px;padding:6px 12px}.txHc .hcVals b{font-size:15px}.txHc .hcVals b.neg{color:#fecaca}.txHc small{opacity:.85}.txHc::after{content:"›";font-weight:900;margin-left:2px}
#advHeroGauge .gaugeHd{font-size:11px;margin-bottom:3px}#advHeroGauge .gauge{height:7px}#advHeroGauge .gaugeMk{top:-3px;bottom:-3px}#advHeroGauge .gaugeMk span{top:11px;font-size:9px}#advHeroGauge .gaugeScale{height:10px}#advHeroGauge{gap:6px}
.ahTx{display:contents}.ahTx>div{background:rgb(0 0 0/.18);border:1px solid rgb(255 255 255/.18);border-radius:12px;padding:10px 12px;min-width:0;overflow-x:auto}
.ahTxH{display:flex;justify-content:space-between;align-items:baseline;gap:6px;font-size:12px;font-weight:800;color:#fff;margin-bottom:2px}.ahTxH button{background:none;border:0;color:#fde047;font-size:11.5px;font-weight:800;cursor:pointer;padding:0}
.ahTx .ahSumTbl td{white-space:normal}.ahTx .ahSumTbl td small{display:block;font-size:10.5px;font-weight:600;opacity:.8}.ahTx .ahSumTbl td.neg{color:#fecaca}.ahTx .ahSumTbl tr.fin td{border-top:1px solid rgb(255 255 255/.4);border-bottom:0;font-size:13px;color:#fff}.ahTx .ahSumTbl tr.fin td.add{color:#fde047}
.ahTx .ahSumTbl tr.hd td{text-align:left;font-size:11.5px;font-weight:900;color:#fde047;border-bottom:0;padding-top:6px}
.ahTxN{margin:4px 0 0;font-size:11px;color:rgb(255 255 255/.85)}
.advHeroBot{grid-template-columns:1fr}@media(min-width:1000px){.advHeroBot{grid-template-columns:minmax(0,1fr) minmax(0,1.3fr) minmax(220px,.62fr);grid-template-rows:auto 1fr;grid-template-areas:"pl g q" "pl s q";align-items:start}.advHeroBot>*,.ahTx>div{align-self:stretch}#advHeroGauge{grid-area:g}#advHeroSum{grid-area:s}.ahTx>div:nth-child(1){grid-area:pl}.ahTx>div.ahQ{grid-area:q}}
.txTop{display:grid;gap:12px}.txCards{display:grid;gap:12px}.txHero .txTwo{grid-template-columns:minmax(0,1fr)}
@media(min-width:1000px){.txTop{grid-template-columns:minmax(0,1fr) minmax(0,2fr);align-items:stretch}.txHero .txTwo{grid-template-columns:repeat(2,minmax(0,1fr))}.txCards{grid-template-columns:repeat(auto-fit,minmax(200px,1fr));align-items:stretch}.txCards>.txCard{margin:0;display:flex;flex-direction:column;justify-content:flex-start}.txCards>.txCard>.txCardB{flex:1;align-content:start}.txCards .txTwo{align-content:start}.txCards .txItem{height:auto}.advHeroBot .advHeroSum{justify-content:flex-start}}
.capGrid{grid-template-columns:minmax(0,1fr)!important}
/* 戻るボタン（ヘッダーの左）と「上へ」ボタン */
.navBack{flex:none;display:inline-flex;align-items:center;gap:7px;height:40px;padding:0 14px 0 7px;border-radius:99px;border:1px solid rgb(255 255 255/.42);background:rgb(255 255 255/.16);color:#fff;font:inherit;font-size:13.5px;font-weight:800;cursor:pointer;backdrop-filter:blur(6px);transition:background .15s,opacity .15s,transform .15s;-webkit-tap-highlight-color:transparent}
.navBack .nbI{width:26px;height:26px;border-radius:50%;background:#fff;color:var(--pri);display:grid;place-items:center;flex:none;box-shadow:0 2px 6px rgb(15 23 42/.18)}
.navBack .nbI svg{width:16px;height:16px}
.navBack .nbT{display:flex;flex-direction:column;align-items:flex-start;line-height:1.12}
.navBack .nbT small{font-size:10px;font-weight:700;opacity:.86;max-width:9.5em;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.navBack .nbT small:empty{display:none}
.navBack:hover:not(:disabled){background:rgb(255 255 255/.3)}
.navBack:active:not(:disabled){transform:scale(.95)}
.navBack:disabled{opacity:.38;cursor:default}
.navBack:focus-visible{outline:2px solid #fff;outline-offset:2px}
@media(max-width:900px){.navBack .nbT small{display:none}}
@media(max-width:600px){.navBack{height:34px;padding:0 11px 0 5px;font-size:12.5px;gap:5px}.navBack .nbI{width:24px;height:24px}}
.toTop{position:fixed;right:18px;bottom:24px;z-index:6;width:46px;height:46px;border-radius:50%;border:1px solid var(--line);background:var(--card);color:var(--pri);box-shadow:0 6px 18px rgb(15 23 42/.2);display:grid;place-items:center;cursor:pointer;opacity:0;pointer-events:none;transform:translateY(10px);transition:opacity .2s,transform .2s;font:inherit}
.toTop.on{opacity:1;pointer-events:auto;transform:none}
.toTop svg{width:20px;height:20px}
.toTop small{position:absolute;bottom:-17px;font-size:10px;font-weight:800;color:var(--sub);white-space:nowrap}
@media(max-width:859px){.toTop{bottom:calc(82px + env(safe-area-inset-bottom));right:12px;width:42px;height:42px}.toTop small{display:none}}
@media print{.navBack,.toTop{display:none!important}}
/* 計算のしかた（すべての計算式） */
.txCalcD{margin:14px 0;background:var(--card);border:1px solid var(--line);border-radius:16px;box-shadow:var(--sh);overflow:hidden}
.txCalcD>summary{cursor:pointer;list-style:none;padding:13px 16px;font-weight:800;font-size:14.5px;display:flex;align-items:center;gap:8px}
.txCalcD>summary::-webkit-details-marker{display:none}
.txCalcD>summary::after{content:'開く ▾';margin-left:auto;font-size:12px;font-weight:700;color:var(--pri);background:var(--priSoft);padding:3px 11px;border-radius:99px;flex:none}
.txCalcD[open]>summary::after{content:'閉じる ▴'}
.txCalcD>.note{margin:8px 16px 14px}
.txCalcW{overflow-x:auto;padding:0 16px}
.txCalcT{width:100%;border-collapse:collapse;font-size:12.5px;font-variant-numeric:tabular-nums}
.txCalcT thead th{font-size:11px;color:var(--sub);font-weight:700;text-align:left;padding:6px 8px;border-bottom:2px solid var(--line)}
.txCalcT thead th:last-child{text-align:right}
.txCalcT tbody tr{border-bottom:1px solid var(--line)}
.txCalcT tbody th{text-align:left;font-weight:700;padding:7px 8px;white-space:nowrap;vertical-align:top;color:var(--ink)}
.txCalcT td{padding:7px 8px;color:var(--sub);vertical-align:top;line-height:1.55}
.txCalcT td.num{text-align:right;font-weight:800;color:var(--ink);white-space:nowrap}
.txCalcT tr.hd th{padding:14px 8px 6px;font-size:13px;font-weight:800;color:var(--pri)}
.txCalcT tr.sum th,.txCalcT tr.sum td{background:var(--priSoft);color:var(--ink);font-weight:800}
@media(max-width:600px){.txCalcT tbody th{white-space:normal;min-width:6.5em}.txCalcT{font-size:12px}.txCalcW{padding:0 10px}}
/* 見た目の調整：表の見出しを折り返さない・ダッシュボードの月別表をカードと同じ幅に */
.ahPL th{white-space:nowrap}
.txRow span{flex:0 0 auto;white-space:nowrap}
#swp,#v-home>.sec,#v-home>.note{max-width:none}
#bars .tWrap{grid-template-columns:minmax(0,1fr)}
@media(max-width:440px){#bars .bar{grid-template-columns:2.3rem minmax(4.9rem,1.3fr) repeat(3,minmax(1.6rem,1fr)) minmax(2rem,1.1fr) repeat(2,minmax(1.4rem,1fr)) minmax(2rem,1.1fr);column-gap:2px;padding:6px 3px;font-size:12.5px}}
.advHeroBot>.ahTx>div,.advHeroBot>#advHeroGauge,.advHeroBot>.advHeroSum{background:var(--card)!important;border:1px solid var(--line)!important;color:var(--ink)!important;box-shadow:0 1px 3px rgb(0 0 0/.08);border-radius:14px}
.advHeroBot .ahTxH{color:var(--ink)}.advHeroBot .ahTxH button{color:#0f766e}.advHeroBot .ahTxN{color:var(--sub)}
.ahPL{width:100%;border-collapse:separate;border-spacing:0 5px;font-size:13px;font-variant-numeric:tabular-nums}.ahPL th{font-size:11px;font-weight:700;color:var(--sub);text-align:right;padding:0 10px}
.ahPL td{padding:8px 10px;text-align:right;font-weight:700;white-space:nowrap;color:var(--ink);background:var(--rb)}.ahPL td:first-child{text-align:left;border-radius:9px 0 0 9px;font-weight:800}.ahPL td:last-child{border-radius:0 9px 9px 0}
.ahPL td i{font-style:normal;margin-right:6px}.ahPL td small{display:block;font-size:10px;font-weight:600;color:var(--sub)}.ahPL td.neg{color:#dc2626}.ahPL td.dv.up{color:#059669}.ahPL td.dv.dn{color:#dc2626}.ahPL td.tc{font-weight:900}
.ahPL tr.p{--rb:color-mix(in srgb,#3b82f6 9%,var(--card))}.ahPL tr.k{--rb:color-mix(in srgb,#8b5cf6 8%,var(--card))}.ahPL tr.i{--rb:color-mix(in srgb,#10b981 10%,var(--card))}.ahPL tr.o{--rb:color-mix(in srgb,#f59e0b 11%,var(--card))}.ahPL tr.d{--rb:color-mix(in srgb,#64748b 9%,var(--card))}
.advHeroBot .gaugeHd{color:var(--ink)!important}.advHeroBot .gauge{background:var(--line)!important}.advHeroBot .gaugeMk{background:var(--ink)!important}.advHeroBot .gaugeMk span{color:var(--sub)!important}
.advHeroBot .ahSumTbl,.advHeroBot .ahSumTbl td,.advHeroBot .ahSumTbl tr.tot td,.advHeroBot .ahSumTbl td.totC{color:var(--ink)!important}.advHeroBot .ahSumTbl th{color:var(--sub)!important;border-color:var(--line)!important}.advHeroBot .ahSumTbl td{border-color:var(--line)!important}
.advHeroBot .ahSumTbl td.add,.advHeroBot .ahSumTbl tr.tot td.add{color:#059669!important}.advHeroBot .ahSumTbl th.gsep,.advHeroBot .ahSumTbl td.gsep{border-left-color:var(--line)!important}.advHeroBot .advHeroSum *{color:inherit}
.moRow{display:grid;grid-template-columns:repeat(12,minmax(94px,1fr));gap:6px;padding:2px 1px 4px}.moC{border:1px solid var(--line);border-radius:12px;background:var(--card);padding:7px 7px 8px;display:grid;gap:6px;box-shadow:0 1px 3px rgb(0 0 0/.06);min-width:0}
.moC.cyc{border-color:color-mix(in srgb,var(--cc) 55%,var(--line))}.moC.sel{border:2px solid var(--cc)}.moC.nw{border:2px solid #f59e0b;background:color-mix(in srgb,#f59e0b 9%,var(--card))}
.moH{display:flex;justify-content:space-between;align-items:flex-end;gap:3px}.moH b{font-size:16px;color:var(--ink);white-space:nowrap;line-height:1.6}.moH span{display:flex;gap:2px;flex-wrap:wrap;justify-content:flex-end}
.moTag{font-style:normal;font-size:9.5px;font-weight:800;border:1px solid;border-radius:5px;padding:0 3px;line-height:1.5}.moTag.pk{color:#7c3aed;border-color:#c4b5fd;background:#f5f3ff}.moTag.nw{color:#b45309;border-color:#fcd34d;background:#fef3c7}
.csInner[hidden]{display:none!important}.moCap{display:grid;justify-items:center;gap:1px}.moCap small{font-size:10px;color:var(--sub);white-space:nowrap}.moCap .csPillBtn{flex:none;width:auto;min-width:0;padding:3px 7px;white-space:nowrap}
.moN{display:grid;gap:1px;font-size:10.5px;color:var(--sub);border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:5px 0}.moN span{display:flex;justify-content:space-between;white-space:nowrap}.moN b{font-size:12.5px;color:var(--ink)}.moN b.chg{color:#b45309}.moN b.ovr{color:#dc2626}.moN b.wrn{color:#d97706}.moN.last{border-top:0;padding-top:0}.moC.ovr{border-color:#f87171;background:color-mix(in srgb,#ef4444 6%,var(--card))}.moCap .csTotPill{min-width:0;padding:3px 7px;white-space:nowrap}
.moS{display:grid;gap:5px}.moS>div{display:flex;align-items:center;gap:4px}.moS .csSt{flex:1;min-width:0}
.csSt.inh:not(.on){border-color:#e8c37a;background:color-mix(in srgb,#facc15 12%,var(--card))}.csSt.inh .csStV{color:#a16207;font-weight:800}
.txQuick{background:var(--card);border:2px solid #0d9488;border-radius:18px;padding:12px 14px;box-shadow:var(--sh);display:flex;flex-direction:column;gap:9px;min-width:0}.txQuickH{margin:0;font-size:14px;font-weight:900;color:#0f766e}
.txQuick label{display:grid;gap:3px;font-size:12px;font-weight:700;color:var(--sub)}.txQuick label span{display:flex;align-items:center;gap:4px}.txQuick input{flex:1;min-width:0;text-align:right;font-size:16px;font-weight:800;padding:7px 9px;border:1px solid var(--line);border-radius:10px;background:var(--plane);color:var(--ink)}.txQuick i{font-style:normal;font-size:12px;color:var(--sub)}
.txQuickAcct{margin-top:4px}.txQuickAcct .txCard{margin:0;padding:10px;border-width:1px}.txQuickAcct .txCardH b{font-size:15px}.txQuickAcct .txItem{margin:0;padding:8px 9px}.txQuickAcct .txCardB{padding:6px}.txQuickAcct .txAmt{font-size:17px}.txQuickAcct .txAmt span{display:block;font-size:11.5px}
@media(min-width:600px) and (max-width:1299px){.txQuickAcct{grid-column:1/-1}}
.ahQ{display:flex;flex-direction:column;gap:6px;padding:10px 12px!important}.ahQr{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);align-items:center;gap:6px;font-size:11.5px;font-weight:700;color:var(--sub)}
.ahQi{display:flex;align-items:center;gap:3px}.ahQi input{flex:1;min-width:0;text-align:right;font-size:14px;font-weight:800;padding:5px 7px;border:1px solid var(--line);border-radius:8px;background:var(--plane);color:var(--ink)}.ahQi i{font-style:normal;font-size:11px;color:var(--sub)}
.advHeroBot .ahQw{margin:0;font-size:10.5px;font-weight:700;color:#b45309!important;line-height:1.4}.advHeroBot .ahQn,.advHeroBot .ahQa small{color:var(--sub)!important}.advHeroBot .ahQa b{color:var(--ink)!important}.ahPLbox{display:flex;flex-direction:column}.ahPL{flex:1}.ahQn{margin:auto 0 0;font-size:10.5px;color:var(--sub)}.ahQa{margin-top:auto;display:grid;gap:1px;background:color-mix(in srgb,#2563eb 8%,var(--card));border-radius:10px;padding:7px 9px}.ahQa small{font-size:10.5px;color:var(--sub);line-height:1.4}.ahQa b{font-size:18px;color:var(--ink)}.ahQb{display:grid;grid-template-columns:1fr auto;gap:1px 8px;font-size:11px;color:var(--sub);border-top:1px dashed var(--line);border-bottom:1px dashed var(--line);padding:4px 0;margin:2px 0}.advHeroBot .ahQb span{color:var(--sub)!important}.advHeroBot .ahQa .ahQb b{font-size:12px;text-align:right}
.txQuickW{margin:0;font-size:11.5px;color:#b45309;font-weight:700}.txQuickN{margin:0;font-size:11px;color:var(--sub)}
@media(min-width:1000px){.txCards>.txCard{display:grid;grid-row:span 3;grid-template-rows:subgrid;row-gap:10px}.txCards>.txCard>.txCardB{grid-row:2/4;display:grid;grid-template-rows:subgrid;row-gap:8px}.txCards .txCardB>.txTwo{grid-row:1/3;display:grid;grid-template-rows:subgrid;grid-template-columns:minmax(0,1fr);row-gap:10px}.txCards .txTwo>div{display:flex;flex-direction:column}.txCards .txTwo>div>.txItem{flex:1;margin-bottom:0}.txCards .txCardB>.txItem{margin-bottom:0}}
.cal tr.calSim td{background:color-mix(in srgb,#facc15 10%,var(--card))}.cal tr.calSim td:first-child{background:color-mix(in srgb,#facc15 16%,var(--card))}.cal tr.calSim .simDot{outline:2px dashed #ca8a04;outline-offset:1px;opacity:.9}.cal .simN{display:block;font-size:10.5px;font-weight:800;color:#ca8a04;line-height:1.1}
.cal tr.calSimHd td{background:color-mix(in srgb,#facc15 22%,var(--card));font-size:12.5px;font-weight:800;color:var(--ink);text-align:left;padding:6px 10px;position:static}.cal tr.calSimTot td{background:color-mix(in srgb,#facc15 14%,var(--card))}.cal tr.calSimTot td small{display:block;font-size:10.5px;color:#a16207}
.txPLbadge{display:inline-block;margin-left:6px;padding:1px 8px;border-radius:99px;background:#fef08a;color:#713f12;font-size:11px;font-weight:800;vertical-align:middle}
.txGrid label{display:flex;flex-direction:column;gap:4px;font-size:12.5px;font-weight:700;color:var(--sub)}
.txGrid input,.txGrid select{width:100%;min-width:0;box-sizing:border-box;min-height:40px;border:1px solid var(--line);border-radius:10px;padding:0 10px;background:var(--bg);color:var(--ink);font-size:16px;font-weight:600}
.txGrid input[inputmode]{text-align:right}.txGrid small{font-weight:500;font-size:11.5px;color:var(--sub)}
.txGrid label.txChk{flex-direction:row;align-items:center;gap:8px;color:var(--ink)}.txChk input{min-height:0;width:20px;height:20px}
.txHero{background:linear-gradient(135deg,#0f766e,#1e293b);color:#fff;border-radius:18px;padding:14px;display:grid;gap:10px}
.txHeroH{display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px 12px;font-size:12.5px;color:#ccfbf1}.txHeroH b{color:#fff;font-size:15px}
.txTwo{display:grid;grid-template-columns:minmax(0,1fr);gap:10px}.txCard,.txCardB,.txItem{min-width:0;overflow-wrap:anywhere}
.txCol{background:rgba(255,255,255,.1);border-radius:14px;padding:12px;display:grid;gap:6px;align-content:start}
.txColT{margin:0;font-size:17px;font-weight:800}.txBig{margin:0;font-size:clamp(22px,3.6vw,30px);font-weight:800;line-height:1.1}.txSub{margin:0;font-size:12.5px;color:#ccfbf1}
.txLine{display:grid;grid-template-columns:auto 1fr auto;gap:2px 8px;align-items:center;margin-top:4px}.txLine b{font-size:14.5px}.txLine small{grid-column:2/4;font-size:11.5px;color:#ccfbf1}.txLine small.txF{font-size:11px;line-height:1.5;color:#fef9c3;background:rgb(0 0 0/.18);border-radius:6px;padding:3px 7px;margin-top:2px;white-space:nowrap;overflow-x:auto;scrollbar-width:none}
.txPay{display:inline-grid;place-items:center;min-width:24px;height:22px;padding:0 5px;border-radius:6px;font-size:11px;font-weight:800;color:#fff}.txPay.pm{background:#14b8a6}.txPay.py{background:#7c3aed}.txPay.py2{background:#d97706}
.txLeg{margin:0;font-size:11.5px;color:#ccfbf1}
.txCard{background:var(--card);border:2px solid color-mix(in srgb,var(--tc) 35%,var(--line));border-radius:18px;padding:12px;display:grid;gap:10px}
.txCardH{display:flex;gap:10px;align-items:center}.txIc{font-size:30px;line-height:1}.txCardH small{display:block;font-size:11px;font-weight:800;color:var(--tc)}.txCardH b{display:block;font-size:17px}.txCardH small.addr{color:var(--sub);font-weight:500}
.txCardB{background:color-mix(in srgb,var(--tc) 6%,transparent);border-radius:14px;padding:10px;display:grid;gap:8px}
.txWho{margin:0 0 6px;text-align:center;font-size:12.5px;font-weight:800;border-radius:8px;padding:4px}.txWho.c{background:#ccfbf1;color:#115e59}.txWho.p{background:#dbeafe;color:#1e40af}:root[data-theme="dark"] .txWho.c{color:#115e59!important}:root[data-theme="dark"] .txWho.p{color:#1e40af!important}
.txItem{background:var(--card);border-radius:12px;padding:9px 11px;display:grid;gap:2px;margin-bottom:6px}.txItem>small{color:var(--sub);font-size:11.5px}.txItem p{margin:0;font-size:13.5px}.txItem u{text-decoration-color:#fbbf24;text-decoration-thickness:2px}
.txItem .txAmt{font-size:19px;font-weight:800}.txAmt span{font-size:12.5px;font-weight:600;color:var(--sub)}.txItem.none{background:transparent;border:1px dashed var(--line);color:var(--sub);font-size:12px}
.txWarn{margin:0;font-size:12px;font-weight:700;color:#b45309}
.txOk,.txNg{border-radius:12px;padding:10px 12px;font-size:13px;line-height:1.6}.txOk{background:#ecfdf5}.txOk b{color:#047857}.txNg{background:#fffbeb}.txNg>b{color:#92400e}.txOk p{margin:2px 0 0}.txNg ul{margin:4px 0;padding-left:20px}
.txRows{background:var(--card);border-radius:10px;padding:6px 10px;display:grid;gap:3px}.txRow{display:flex;justify-content:space-between;gap:10px;font-size:12.5px}.txRow span{color:var(--sub)}.txRow b{text-align:right}
:root[data-theme="dark"] .txOk,:root[data-theme="dark"] .txNg{color:#1f2937}
:root[data-theme="dark"] .txPLbig:not(.neg),:root[data-theme="dark"] .txPLr.fin b{color:#5eead4}:root[data-theme="dark"] .txPLbig.neg{color:#f87171}:root[data-theme="dark"] .txPLr.fin.neg b{color:#f87171}
@media print{.txSet{display:none}}
</style>
"""
rep('<section class="view" id="v-advice" hidden>', TAX_CSS + '<section class="view" id="v-advice" hidden>')
rep('  <div id="advHero"></div>\n',
    '  <div id="advHero"></div>\n  <p class="txJump"><button type="button" class="btn sm" data-txjump="1">💴 税金・社会保険の支払い（どこに・いつ・いくら）へ</button></p>\n')
# 税金の欄はアドバイスの前に入れ、アドバイス（自動診断）はいちばん下に1列で出す
rep('  <h2 class="sec">収益アップ＆法令対策アドバイス（自動診断）</h2>\n  <div class="advCards" id="advList"></div>\n</section>',
    '  <h2 class="sec" id="txSec">💴 どこに・いつ・いくら払うか（会社の税金・社会保険）</h2>\n  <div id="txBox"></div>\n  <h2 class="sec">収益アップ＆法令対策アドバイス（自動診断）</h2>\n  <div class="advCards" id="advList"></div>\n</section>')
rep('.advCards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-bottom:16px}',
    '.advCards{display:grid;grid-template-columns:minmax(0,1fr);gap:12px;margin-bottom:16px}@media(min-width:1000px){.advCards{grid-template-columns:repeat(auto-fit,minmax(260px,1fr))}}')
rep('renderAdvice(R);', 'renderAdvice(R);if(typeof renderTax===\'function\')renderTax(R);')
# 受入試算（何月にあと何人）の増収を、税金・利益の計算と上の色つきの欄に反映
rep('const planRevTotal=R.total+SS.addRev;',
    "const planRevTotal=R.total+SS.addRev;txSimAdd=SS.addRev;txSimPeople=addPeople;const txHc=typeof txHeroItem==='function'?txHeroItem(R,SS.addRev,addPeople):'';")
rep('（+${yen(SS.addRev)}）`:\'\'}</b></span></div></div>`;',
    '（+${yen(SS.addRev)}）`:\'\'}</b></span></div>${txHc}</div>`;')
# 上の欄の「合計人数」「年間見込み報酬」「会社の利益」の行は消す（同じ数字は下の収支・合計の表に出ている）
rep('<p>${heroDesc}</p>${heroCompHtml}', '<p>${heroDesc}</p>')
rep('if(rstEl)rstEl.hidden=!SS.active;',
    "if(rstEl)rstEl.hidden=!SS.active;if(typeof renderTax==='function')renderTax();if(typeof calSimRows==='function')renderCal(R);")
# 受入試算（何月にあと何人）で足した人を、年間予定表にも「試算」の行として出す
CAL_SIM_JS = r"""
// 年間予定表：受入試算で足した人を、開始月に「新」、その後の頻度ごとに「モ」として表示（実在の利用者とは別の行）
function calSimRows(R,ckf,C,ev,E){
  const ms=R.ms,groups=[];
  const kinds=[['a','者'],['c','児']].filter(([,k])=>ckf==='all'||ckf===k);
  SIM_FQS.forEach(fq=>kinds.forEach(([kd,k])=>(sim.months[fq][kd]||[]).forEach((n,i0)=>{if(n>0)groups.push({fq,k,n,i0})})));
  if(sim.m1>0&&ckf!=='児')groups.push({fq:1,k:'者',n:sim.m1,i0:0});
  if(!groups.length)return'';
  const per=ms.map(()=>({m:0,n:0,y:0}));let tM=0,tN=0,tY=0;
  const fqL=fq=>fq===1?'毎月':fq===12?'年1回':fq+'か月ごと';
  const rows=groups.map(g=>{const yP=unitDetail({kind:g.k,special:false,careDup:0},'計',false).yen,yM=unitDetail({kind:g.k,special:false,careDup:0},'●',false).yen;let cm=0,cn=0,cy=0;
    const cells=ms.map((M,i)=>{if(((i-g.i0)%g.fq+g.fq)%g.fq!==0)return`<td class="${ev(M)}"></td>`;const isN=i===g.i0,y=(isN?yP:yM)*g.n;cy+=y;per[i].y+=y;if(isN){cn+=g.n;per[i].n+=g.n}else{cm+=g.n;per[i].m+=g.n}
      return`<td class="${ev(M)}" title="${ml(M)}：試算 ${g.k} ${g.n}人の${isN?'新規（計画作成）':'モニタリング'}"><span class="dot ${isN?'n':'m'} simDot">${isN?'新':'モ'}</span>${g.n>1?`<small class="simN">×${g.n}</small>`:''}</td>`}).join('');
    tM+=cm;tN+=cn;tY+=cy;const z=v=>v?v:'<i class="zero">·</i>';
    return`<tr class="calSim"><td title="試算：${g.k} ＋${g.n}人（${fqL(g.fq)}・${ml(ms[g.i0])}開始）"><div class="rw"><span class="no nk ${g.k==='児'?'c':'a'}">試</span><span class="cy">${fqL(g.fq)}</span><span class="k2"></span><span class="nm">${g.k} ＋${g.n}人</span><span></span></div></td>${cells}<td class="tc">${z(cm)}</td>${E}<td class="tc">${z(cn)}</td><td class="tc b">${cm+cn}</td><td class="num yt act z0">${yen(0)}</td><td class="num yt est">${yen(cy)}</td></tr>`}).join('');
  const head=`<tr class="calSimHd"><td colspan="${ms.length+7}">🧪 受入試算（「受入試算・助言」で足した人。まだ決まっていない予定です）　<button type="button" class="btn sm" data-gov="advice">試算を変える ›</button></td></tr>`;
  const tot=`<tr class="calSum calSumTot calSimTot"><td>試算を入れた合計件数</td>${C.map((c,i)=>`<td class="${ev(c.M)}">${c.p+c.m+per[i].m+per[i].n}</td>`).join('')}<td class="tc">${C.reduce((a,c)=>a+c.m,0)+tM}</td><td class="tc">${C.reduce((a,c)=>a+c.u,0)}</td><td class="tc">${C.reduce((a,c)=>a+c.n,0)+tN}</td><td class="tc">${C.reduce((a,c)=>a+c.p+c.m,0)+tM+tN}</td><td class="num yt act" colspan="2" title="年度合計（実績＋見込み）＋試算">${yen(C.reduce((a,c)=>a+c.y,0)+tY)}<small>（試算 ＋${yen(tY)}）</small></td></tr>`;
  return head+rows+tot}
document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('.calSimHd [data-gov]');if(b){location.hash='#'+b.dataset.gov}});
"""
rep("  const b='<tbody>'+sumRows+(ckf!=='児'?grp('者'):'')+(ckf!=='者'?grp('児'):'')+'</tbody>';",
    "  const b='<tbody>'+sumRows+(typeof calSimRows==='function'?calSimRows(R,ckf,C,ev,E):'')+(ckf!=='児'?grp('者'):'')+(ckf!=='者'?grp('児'):'')+'</tbody>';")
rep('\nfunction save(){', CAL_SIM_JS.rstrip('\n') + '\nfunction save(){')
# 試算の上の欄：「受入上限人数」「月間受入余力」の箱をなくし、収支と税金の一覧を出す。グラフは小さく。
_i = head.index('            <div class="ahCapRow">')
_j = head.index('          <div class="advHeroSum" id="advHeroSum">', _i)
assert head[_i:_j].endswith('<div class="advHeroBig" id="advHeroBig">${bigHtml}</div>\n            </div>\n          </div>\n')
head = head[:_i] + "          </div>\n          <div class=\"ahTx\" id=\"advHeroTx\">${typeof txHeroPanel==='function'?txHeroPanel(R,SS.addRev,addPeople):''}</div>\n" + head[_j:]
rep("if(!$('#capPeopleIn')){", "if(!$('#advHeroTx')){")
rep("    $('#capPeopleSub').innerHTML=capSubTxt;\n    $('#advHeroBig').innerHTML=bigHtml;\n",
    "    const txp=$('#advHeroTx');if(txp&&typeof txHeroPanel==='function')txp.innerHTML=txHeroPanel(R,SS.addRev,addPeople);\n")
# 受入上限人数は「設定」の事業所体制へ移す
rep('data-k="staff"></div>',
    'data-k="staff"></div>\n    <div class="row"><label for="sb-capPeople">事業所の受入上限人数<small>0なら上限なし（40件の基準だけで受入れ枠を計算）</small></label><input id="sb-capPeople" type="number" inputmode="numeric" step="1" min="0" max="999" value="${esc(st.capPeople||0)}" data-k="capPeople"></div>')
rep("  if(t.dataset.k==='staff'){",
    "  if(t.dataset.k==='capPeople'){\n    const v=Math.min(999,Math.max(0,Math.round(Number(t.value)||0)));\n    S.settings.capPeople=v;commit();renderSet();toast(v?`受入上限人数を${v}人にしました`:'受入上限人数をなしにしました');return;\n  }\n  if(t.dataset.k==='staff'){")
rep('「事業所の受入上限人数」を設定すると、下の受け入れ枠計算にも上限として反映されます。', '「設定」タブで「事業所の受入上限人数」を入れると、下の受け入れ枠計算にも上限として反映されます。')
rep('\nfunction save(){', '\n' + TAX_JS.strip() + "\ndocument.addEventListener('click',e=>{if(e.target.closest&&e.target.closest('[data-txjump]')){const h=$('#txSec');if(h)h.scrollIntoView({behavior:'smooth',block:'start'})}});\nfunction save(){")

# ---------------------------------------------------------------- 13. まとめ入力の「台帳」ブロック：メイン側で台帳の項目を読み書きする
# 計算（終期・特別地域・区分・サービスの最長期間・法令ヒント）はメイン側だけで行い、様式アプリには結果を渡す
LEDGER_JS = r"""
// ---- まとめ入力（様式アプリ）の「台帳」ブロック用：台帳の項目を渡す・受け取る ----
function ledgerTerm(c){const mo=c.start&&c.end?(mk(c.end)-mk(c.start)+(c.start.endsWith('-01')?1:0)):12;return mo>0?mo:12}
function ledgerDesc(id){const c=S.clients.find(x=>x.id===id);if(!c)return null;
  const term=!c.start?12:ledgerTerm(c),city=c.city||'常陸大宮市',ar=SPA[city],st=c.start||'',O=(v,l)=>[String(v),l];
  const a=ageRef(c.birth||'',st||null),gfy=grad18FY(c.birth||''),inHigh3=a===18&&gfy!=null&&gfy>=curFY,ag=c.birth?ages(c.birth):null;
  const sp=ar==='ALL'?['対象',city+'は全域が中山間地域等']:Array.isArray(ar)?(spaOn(city,c.area||'')?['対象',(c.area||'')+'（'+spaCat(city,c.area||'')+'）']:['対象外','住んでいる地区が一覧にあれば選んでください']):['対象外',city+'には中山間地域等がありません'];
  const svs=svList(c);
  const F=[
    {k:'seiKana',l:'ふりがな（せい）',t:'text',v:c.seiKana||'',ph:'ひらがなのみ'},
    {k:'meiKana',l:'ふりがな（めい）',t:'text',v:c.meiKana||'',ph:'ひらがなのみ'},
    {k:'sei',l:'名字',t:'text',v:c.sei??c.name??''},
    {k:'mei',l:'名前',t:'text',v:c.mei||''},
    {k:'certNo',l:'受給者証番号（任意）',t:'text',v:c.certNo||'',ph:'10桁など',im:'numeric'},
    {k:'shienKubun',l:'障害支援区分',t:'sel',v:c.shienKubun||'',opts:[O('','未設定'),...SHIEN_KUBUN.map(x=>O(x,x))]},
    {k:'staffName',l:'担当相談支援専門員（任意）',t:'text',v:c.staffName||'',list:staffList(),ph:'担当者名を選択または入力'},
    {k:'birth',l:'生年月日',t:'date',v:c.birth||'',note:ag?`満${ag.n}歳（年度内に${ag.e}歳）`:''},
    {k:'kind',l:'区分（18歳到達年度末まで児の継続可）',t:'sel',v:c.kind||'者',opts:[O('者','者（計画相談）'),O('児','児（障害児相談）')],note:a!=null?`${st?'開始日':'今日'}の時点で${a}歳${inHigh3?'（18歳到達年度末まで児の継続可）':a<18?'（18歳未満）':'（18歳以上）'}。生年月日・開始日を変えると自動で決まります`:'生年月日を入れると自動で決まります'},
    {k:'city',l:'支給決定を受けている市町村',t:'sel',v:city,opts:[...CITIES.map(x=>O(x,x)),O('その他','その他（県外など）')]},
    Array.isArray(ar)?{k:'area',l:'特別地域の地区（平成21年告示第176号）',t:'sel',v:c.area||'',opts:[O('','対象の地区ではない（対象外）'),...ar.map(x=>O(x,x+'（'+spaCat(city,x)+'）'))],note:'特別地域：'+sp[0]+'　'+sp[1]}
      :{k:'area',l:'特別地域（市町村から自動・平成21年告示第176号）',t:'info',v:sp[0],note:sp[1]},
    {k:'term',l:'支給期間',t:'sel',v:String(term),opts:[O(1,'1か月（就労選択支援）'),O(3,'3か月'),O(6,'6か月'),O(12,'1年（通常）'),O(36,'3年（施設入所・生介等）'),...([1,3,6,12,36].includes(term)?[]:[O(term,term+'か月（今の期間）')])]},
    {k:'freq',l:'モニタリング頻度（施行規則第6条の16）',t:'sel',v:String(+c.freq||6),opts:[O(1,'毎月（新規当初3か月・集中）'),O(2,'2か月ごと'),O(3,'3か月ごと'),O(6,'6か月ごと（在宅標準）'),O(12,'12か月ごと（年1回・施設入所標準）')]},
    {k:'start',l:'支給決定期間の開始日',t:'date',v:st,note:c.end?'終期：〜'+jd(c.end)+'（開始日と支給期間から自動）':'終期は、開始日と支給期間から自動で決まります'},
    {k:'isNew',l:'新規の利用者',t:'sel',v:c.isNew?'1':'0',opts:[O(1,'はい（初回加算あり）'),O(0,'いいえ（継続）')]},
    {k:'status',l:'状態',t:'sel',v:c.status||'利用中',opts:[O('利用中','利用中'),O('終了','終了')]},
    {k:'careDup',l:'介護保険の居宅介護支援と一体提供（重複減算・者のみ）',t:'sel',v:String(+c.careDup||0),opts:[O(0,'なし（通常の計画相談）'),O(1,'重複減算Ⅰ（要介護1・2：計画-582／モ-633単位）'),O(2,'重複減算Ⅱ（要介護3〜5：計画-894／モ-945単位）')],w:1},
    {k:'services',l:'サービス（右は支給決定の最長期間・自動）',t:'svc',v:svs,per:svs.map(n=>{const m=svMonths(n);return[m===36?'3年':m===12?'1年':m+'か月',st?'〜'+eraS(endOf(st,m)):'開始日待ち']}),groups:[['障害福祉サービス・地域相談支援（者）',SVA],['障害児通所支援（児）',SVC]],w:1},
    {k:'note',l:'備考',t:'text',v:c.note||'',w:1}
  ];
  return{id,name:dname(c),fields:F,hints:clientLawFlags(c).map(x=>({b:x.badge,m:x.msg,warn:x.type==='a18'||x.type==='a65'}))}}
// 1項目ずつ台帳へ書き込む（利用者の編集画面の「保存」と同じ決まりで直す）。だめなときは理由を返す
function ledgerSet(id,k,v){const c=S.clients.find(x=>x.id===id);if(!c)return'この利用者は台帳にありません';
  const s=x=>String(x==null?'':x).trim(),iso=x=>/^\d{4}-\d{2}-\d{2}$/.test(x);
  const autoKind=()=>{const a=ageRef(c.birth||'',c.start||null);if(a==null)return;const gfy=grad18FY(c.birth);if(!(a===18&&gfy!=null&&gfy>=curFY))c.kind=a<18?'児':'者'};
  if(c.sei==null)c.sei=c.name||'';
  switch(k){
    case'seiKana':case'meiKana':{const r=toHira(s(v));if(!KANA_OK.test(r))return'ふりがなは、ひらがなだけで入れてください（漢字・英字・数字は入れられません）';c[k]=cleanKana(r);break}
    case'sei':if(!s(v))return'名字は空にできません';c.sei=s(v);break;
    case'mei':c.mei=s(v);break;
    case'certNo':case'staffName':case'note':c[k]=s(v);break;
    case'shienKubun':if(v&&!SHIEN_KUBUN.includes(v))return'障害支援区分を一覧から選んでください';c.shienKubun=v||'';break;
    case'birth':if(v&&!iso(v))return'生年月日の形が正しくありません';c.birth=v||'';autoKind();break;
    case'kind':if(v!=='者'&&v!=='児')return'区分を選んでください';c.kind=v;break;
    case'city':if(!CITIES.includes(v)&&v!=='その他')return'市町村を一覧から選んでください';c.city=v;c.area='';c.special=spaOn(v,'');break;
    case'area':{const ar=SPA[c.city];if(v&&!(Array.isArray(ar)&&ar.includes(v)))return'地区を一覧から選んでください';c.area=v||'';c.special=spaOn(c.city,c.area);break}
    case'term':{const n=+v;if(!c.start)return'先に支給決定期間の開始日を入れてください';if(!n||n<1||n>36)return'支給期間を選んでください';c.end=endOf(c.start,n);break}
    case'start':{if(!iso(v))return'支給決定期間の開始日は空にできません';const n=c.start?ledgerTerm(c):12;c.start=v;c.end=endOf(v,n);autoKind();break}
    case'freq':{const n=+v;if(![1,2,3,6,12].includes(n))return'モニタリング頻度を選んでください';c.freq=n;break}
    case'isNew':c.isNew=String(v)==='1';break;
    case'status':if(v!=='利用中'&&v!=='終了')return'状態を選んでください';c.status=v;break;
    case'careDup':{const n=+v;if(![0,1,2].includes(n))return'重複減算を選んでください';c.careDup=n;break}
    case'services':{const a=(Array.isArray(v)?v:[]).map(s).filter(Boolean).map(x=>x.replace(/[・、,]/g,' ').trim()).filter(Boolean);c.services=[...new Set(a)];c.service=c.services.join('・');break}
    default:return'この項目はここでは変えられません'}
  c.name=(s(c.sei)+' '+s(c.mei)).trim();delete c.sample;return''}
"""
rep('function formsClientsPayload(){', LEDGER_JS.strip() + '\nfunction formsClientsPayload(){')
rep("""  }else if(m.type==='KS_OPEN_MAIN'){""",
    """  }else if(m.type==='KS_LEDGER_GET'||m.type==='KS_LEDGER_SET'){
    const fr=$('#formsFrame');if(!fr||e.source!==fr.contentWindow)return;
    const pl=m.payload||{};let err='';
    if(m.type==='KS_LEDGER_SET'){try{err=ledgerSet(pl.clientId,pl.k,pl.v)}catch(x){err='保存できませんでした（'+(x&&x.message||x)+'）'}if(!err){skipFormsPush=true;save();render();skipFormsPush=false}}
    let desc=null;try{desc=ledgerDesc(pl.clientId)}catch(x){err=err||'台帳の内容を読み込めませんでした'}
    try{fr.contentWindow.postMessage({type:'KS_LEDGER',payload:{clientId:pl.clientId,desc,client:formsClientsPayload().find(x=>x.id===pl.clientId)||null,settings:S.settings,err,k:pl.k||'',set:m.type==='KS_LEDGER_SET'}},'*')}catch(x){}
  }else if(m.type==='KS_OPEN_MAIN'){""")

# ---------------------------------------------------------------- 14. 様式アプリのまとめ入力に「台帳」ブロック（請求・管理の項目）を足す
bpos = bundle.find('</script>')
assert bpos > 0
bjson = json.loads(bundle[:bpos])
core = gzip.decompress(base64.b64decode(bjson['core.html'])).decode('utf-8')

def crep(old, new):
    global core
    n = core.count(old)
    if n != 1:
        raise SystemExit(f'core: expected 1 match, found {n}: {old[:90]!r}')
    core = core.replace(old, new)

crep("""    ['kihon', '共通', '基本情報',""",
     """    ...(IN_MAIN ? [['daicho', '請求', '台帳', '受給者証・支給決定期間・サービス・状態など（請求・予定の計算に使う台帳の項目）', ldgHTML]] : []),
    ['kihon', '共通', '基本情報',""")
CORE_LDG = r"""
// ---- まとめ入力：台帳（請求・管理）の項目。値と計算はメイン管理アプリが持ち、変えるとすぐ台帳へ保存する ----
var LDG = {}, LDG_PEND = {}, ldgMsg = { cid: '', text: '', err: false };
document.head.insertAdjacentHTML('beforeend', '<style>.ldg-svr{display:flex;gap:6px;align-items:stretch;margin-bottom:6px}.ldg-svr select,.ldg-svr input{flex:1 1 auto;min-width:0}.ldg-svp{flex:none;min-width:88px;padding:4px 8px;border-radius:8px;background:var(--sunk);font-size:12px;line-height:1.35;display:flex;flex-direction:column;justify-content:center}.ldg-svr .btn{flex:none}.ldg-info{padding:6px 0;display:flex;flex-wrap:wrap;gap:4px 8px;align-items:baseline}#ldgMsg:empty{display:none}#ldgMsg.ok{color:var(--accent);font-weight:700}.ldg-hints{margin-top:10px;display:grid;gap:4px}</style>');
function ldgReq(cid) { if (!IN_MAIN || !cid || LDG_PEND[cid]) return; LDG_PEND[cid] = 1; postToMain('KS_LEDGER_GET', { clientId: cid }); }
function ldgOpts(opts, v) { return opts.map(o => `<option value="${esc(o[0])}"${String(o[0]) === String(v) ? ' selected' : ''}>${esc(o[1])}</option>`).join(''); }
function ldgSvRow(n, per, groups) {
  n = String(n || '').trim();
  const known = groups.some(g => g[1].includes(n)), o = x => `<option value="${esc(x)}"${x === n ? ' selected' : ''}>${esc(x)}</option>`;
  const sel = `<select data-ld="svc" aria-label="サービス"><option value="">サービスを選ぶ</option>${n && !known ? `<optgroup label="今の登録（一覧にない名前）"><option value="${esc(n)}" selected>${esc(n)}</option></optgroup>` : ''}${groups.map(g => `<optgroup label="${esc(g[0])}">${g[1].map(o).join('')}</optgroup>`).join('')}<option value="__other__">その他（一覧にないサービスを入力）</option></select>`;
  return `<div class="ldg-svr">${sel}<span class="ldg-svp">${per ? `<b>${esc(per[0])}</b><small>${esc(per[1])}</small>` : '<small>—</small>'}</span><button type="button" class="btn small" data-ldact="svdel" aria-label="このサービスを削除">×</button></div>`;
}
function ldgField(f) {
  const id = 'ld-' + f.k, cls = f.w ? ' wide' : '', note = f.note ? `<span class="hint">${esc(f.note)}</span>` : '', lab = `<label for="${id}">${esc(f.l)}</label>`;
  if (f.t === 'info') return `<div class="f${cls}"><span class="lab">${esc(f.l)}</span><div class="ldg-info"><b>${esc(f.v)}</b>${note}</div></div>`;
  if (f.t === 'sel') return `<div class="f${cls}">${lab}<select id="${id}" data-ld="${f.k}">${ldgOpts(f.opts, f.v)}</select>${note}</div>`;
  if (f.t === 'date') return `<div class="f${cls}">${lab}<input type="date" id="${id}" data-ld="${f.k}" value="${esc(f.v)}" min="1900-01-01" max="2100-12-31">${note}</div>`;
  if (f.t === 'svc') return `<div class="f${cls}"><span class="lab">${esc(f.l)}</span><div id="ldgSvc">${(f.v.length ? f.v : ['']).map((n, i) => ldgSvRow(n, f.per[i], f.groups)).join('')}</div><div class="row"><button type="button" class="btn small" data-ldact="svadd">＋ サービスを追加</button></div>${note}</div>`;
  const dl = f.list && f.list.length ? `<datalist id="${id}-dl">${f.list.map(x => `<option value="${esc(x)}">`).join('')}</datalist>` : '';
  return `<div class="f${cls}">${lab}<input type="text" id="${id}" data-ld="${f.k}" value="${esc(f.v)}"${f.ph ? ` placeholder="${esc(f.ph)}"` : ''}${f.im ? ` inputmode="${f.im}"` : ''}${dl ? ` list="${id}-dl"` : ''} autocomplete="off">${dl}${note}</div>`;
}
function ldgInner(L, cid) {
  const m = ldgMsg.cid === cid ? ldgMsg : { text: '', err: false };
  const hints = L.hints && L.hints.length ? `<div class="ldg-hints">${L.hints.map(h => `<p class="note${h.warn ? ' warn' : ''}">⚖ <b>${esc(h.b)}</b>：${esc(h.m)}</p>`).join('')}</div>` : '';
  return `<header><h2>台帳（請求・管理）：${esc(L.name)}</h2></header><p class="lead">利用者の台帳と同じ項目です。ここで変えると、すぐ台帳に保存され、請求・予定の計算に使われます（「確定する」を押さなくても保存されます）。</p><p class="note${m.err ? ' warn' : m.text ? ' ok' : ''}" id="ldgMsg" role="status">${esc(m.text)}</p><div class="fields">${L.fields.map(ldgField).join('')}</div>${hints}`;
}
function ldgHTML() {
  const cs = cur();
  if (!cs || !cs.clientId) return '<section class="card"><p class="note">台帳の項目は、メイン管理アプリの利用者のシートを開いているときに入力できます。</p></section>';
  const L = LDG[cs.clientId];
  if (!L) { ldgReq(cs.clientId); return `<section class="card" id="ldgBox" data-cid="${esc(cs.clientId)}"><p class="note">台帳の内容を読み込んでいます…</p></section>`; }
  return `<section class="card" id="ldgBox" data-cid="${esc(cs.clientId)}">${ldgInner(L, cs.clientId)}</section>`;
}
function ldgFocusKey() {
  const a = document.activeElement; if (!a || !a.closest || a === document.body) return null;
  if (a.closest('#ldgBox')) { if (a.dataset.ld === 'svc') return { svc: [...document.querySelectorAll('#ldgBox [data-ld="svc"]')].indexOf(a) }; if (a.dataset.ld) return { ld: a.dataset.ld }; return null; }
  return a.id ? { id: a.id } : null;
}
function ldgFocusRestore(fk) {
  if (!fk) return;
  const t = fk.svc != null ? document.querySelectorAll('#ldgBox [data-ld="svc"]')[fk.svc] : fk.ld ? document.querySelector(`#ldgBox [data-ld="${fk.ld}"]`) : document.getElementById(fk.id);
  if (t && t !== document.activeElement) try { t.focus({ preventScroll: true }); } catch (e) { }
}
function ldgPaint(cid) { const box = document.getElementById('ldgBox'); if (!box || box.dataset.cid !== cid || !LDG[cid]) return; const fk = ldgFocusKey(); box.innerHTML = ldgInner(LDG[cid], cid); ldgFocusRestore(fk); }
function ldgSend(cid, k, v) {
  ldgMsg = { cid, text: '保存しています…', err: false };
  const m = document.getElementById('ldgMsg'); if (m) { m.textContent = ldgMsg.text; m.className = 'note'; }
  postToMain('KS_LEDGER_SET', { clientId: cid, k, v });
}
function ldgSvcValues() { return [...document.querySelectorAll('#ldgSvc [data-ld="svc"]')].map(x => x.value.trim()).filter(x => x && x !== '__other__'); }
// 台帳ブロックの入力は、様式の「未確定の変更」に数えない（ほかの入力処理へ渡さない）
['input', 'change'].forEach(type => document.addEventListener(type, e => {
  const el = e.target; if (!el || !el.closest || !el.closest('#ldgBox')) return;
  e.stopPropagation();
  const k = el.dataset && el.dataset.ld, cid = el.closest('#ldgBox').dataset.cid;
  if (type === 'input' || !k || !cid) return;
  if (k === 'svc') {
    if (el.value === '__other__') { const inp = document.createElement('input'); inp.type = 'text'; inp.dataset.ld = 'svc'; inp.placeholder = 'サービス名を入力'; inp.autocomplete = 'off'; inp.setAttribute('aria-label', 'サービス名'); el.replaceWith(inp); inp.focus(); return; }
    ldgSend(cid, 'services', ldgSvcValues()); return;
  }
  ldgSend(cid, k, el.value);
}, true));
document.addEventListener('click', e => {
  const b = e.target.closest && e.target.closest('#ldgBox [data-ldact]'); if (!b) return;
  e.stopPropagation(); e.preventDefault();
  const cid = b.closest('#ldgBox').dataset.cid, L = LDG[cid];
  if (b.dataset.ldact === 'svadd') {
    const f = L && L.fields.find(x => x.k === 'services'), wrap = document.getElementById('ldgSvc');
    if (f && wrap) { wrap.insertAdjacentHTML('beforeend', ldgSvRow('', null, f.groups)); const s = wrap.lastElementChild.querySelector('select'); if (s) s.focus(); }
  } else if (b.dataset.ldact === 'svdel') {
    const row = b.closest('.ldg-svr'), inp = row && row.querySelector('[data-ld="svc"]'), had = inp && inp.value.trim();
    if (row) row.remove();
    if (had && had !== '__other__') ldgSend(cid, 'services', ldgSvcValues());
    else if (!document.querySelector('#ldgSvc .ldg-svr')) ldgPaint(cid);
  }
}, true);
window.addEventListener('message', e => {
  const msg = e.data; if (!IN_MAIN || !msg || typeof msg !== 'object' || e.source !== window.parent) return;
  if (msg.type === 'KS_LEDGER') {
    const pl = msg.payload || {}, cid = pl.clientId; if (!cid) return;
    delete LDG_PEND[cid];
    if (pl.desc) LDG[cid] = pl.desc; else delete LDG[cid];
    if (pl.set) ldgMsg = { cid, text: pl.err ? '⚠ ' + pl.err : '✓ 台帳に保存しました', err: !!pl.err };
    else if (pl.err) ldgMsg = { cid, text: '⚠ ' + pl.err, err: true };
    const cs = S.cases.find(c => c.clientId === cid);
    if (pl.set && !pl.err && pl.client && cs) {
      // 台帳の値（氏名・生年月日・市町村・区分・頻度・開始年月・サービス）を、様式の入力にも反映する
      const before = JSON.stringify(cs.data), wasUnsaved = unsaved;
      applyMainClientToCase(cs, pl.client, pl.settings || {});
      if (JSON.stringify(cs.data) !== before) {
        if (wasUnsaved && snap && cs.id === S.cur) { const sc = JSON.parse(snap); applyMainClientToCase(sc, pl.client, pl.settings || {}); snap = JSON.stringify(sc); }
        persistS();
        if (!wasUnsaved) postToMain('KS_COMMIT', { cases: S.cases, cur: S.cur, tab: S.tab, tplMap: S.tplMap || {}, stampOff: !!S.stampOff, outMode: S.outMode || 'pdf', reason: 'ledger' });
        if (S.tab === 'master' && cs.id === S.cur) {
          const y = window.scrollY, fk = ldgFocusKey();
          renderAll(); if (!wasUnsaved) takeSnap();
          window.scrollTo(0, y); ldgFocusRestore(fk);
          return;
        }
      }
    }
    ldgPaint(cid);
  } else if (msg.type === 'KS_INIT_SYNC' || msg.type === 'KS_NAVIGATE') {
    // メイン側で台帳が変わったかもしれないので、読み直す
    Object.keys(LDG).forEach(k => delete LDG[k]);
    if (S && S.tab === 'master') { const c = cur(); if (c && c.clientId && document.getElementById('ldgBox')) ldgReq(c.clientId); }
  }
});
"""
# ---------------------------------------------------------------- 受入試算の＋−に、前の月に始めた人の分（その月のモニタリング）も出す
rep("""      const val=sim.months[x.fqN][kd][a.i]||0;
      return`<div class="csSt${val>0?' on':''}"><button type="button" class="csStB m" data-smf="${x.fqN}" data-smk="${kd}" data-smi="${a.i}" data-smd="-1" ${val<=0?'disabled':''} aria-label="${ml(a.M)}の${lbl}を1人減らす">−</button><span class="csStV">${val}</span>""",
"""      const own=sim.months[x.fqN][kd][a.i]||0,val=simCycleCnt(x.fqN,kd,a.i),inh=val-own;
      return`<div class="csSt${own>0?' on':''}${inh>0?' inh':''}" title="${ml(a.M)}の${lbl}：${val}人${inh>0?`（うち${inh}人は前の月に始めた人のモニタリング${own>0?`、${own}人はこの月に始める人`:''}）`:''}"><button type="button" class="csStB m" data-smf="${x.fqN}" data-smk="${kd}" data-smi="${a.i}" data-smd="-1" ${val<=0?'disabled':''} aria-label="${ml(a.M)}の${lbl}を1人減らす">−</button><span class="csStV">${val}</span>""")
rep("""    sim.months[fq][kd][idx]=Math.max(0,(sim.months[fq][kd][idx]||0)+d);""",
"""    if(d>0||(sim.months[fq][kd][idx]||0)>0)sim.months[fq][kd][idx]=Math.max(0,(sim.months[fq][kd][idx]||0)+d);
    else{const j=simCycleFrom(fq,kd,idx);if(j>=0)sim.months[fq][kd][j]--}""")
rep("$('#capSimReset').addEventListener('click',resetSim);",
"""// その月にいる試算の人数（この月に始める人＋同じ周期で前に始めた人）と、減らすときに使う開始月
function simCycleCnt(fq,kd,i){let n=0;const a=sim.months[fq][kd]||[];for(let j=0;j<12;j++)if(((i-j)%fq+fq)%fq===0)n+=a[j]||0;return n}
function simCycleFrom(fq,kd,i){const a=sim.months[fq][kd]||[];for(let k=1;k<=12;k++){const j=((i-k)%12+12)%12;if(((i-j)%fq+fq)%fq===0&&(a[j]||0)>0)return j}return -1}
$('#capSimReset').addEventListener('click',resetSim);""")
# ---------------------------------------------------------------- 3か月ごとの枠を、月ごとのカード（4月〜3月を横1行）で出す
rep("""    const stepRowHtml=(kd,lbl)=>arr.map(a=>{
      const own=sim.months[x.fqN][kd][a.i]||0,""","""    const stepOne=(kd,lbl,a)=>{
      const own=sim.months[x.fqN][kd][a.i]||0,""")
rep("""aria-label="${ml(a.M)}の${lbl}を1人増やす">＋</button></div>`;
    }).join('');
    return`""","""aria-label="${ml(a.M)}の${lbl}を1人増やす">＋</button></div>`;
    };
    const stepRowHtml=(kd,lbl)=>arr.map(a=>stepOne(kd,lbl,a)).join('');
    const moCards=()=>`<div class="moRow">${arr.map(a=>{
      const isNow=a.M===T,isSel=a.i===selIdx,isCyc=cycSet.has(a.i);
      const cls=[a.cap===0?'z0':a.isBest?'best':'ok',isNow?'nw':'',isSel?'sel':isCyc?'cyc':''].filter(Boolean).join(' ');
      return`<div class="moC${isNow?' nw':''}${isSel?' sel':isCyc?' cyc':''}"><div class="moH"><b>${ml(a.M)}</b><div class="moCap"><small>受入枠</small><button type="button" class="csPillBtn ${cls}" data-cfq="${x.fqN}" data-ci="${a.i}" title="${ml(a.M)}開始：あと${a.cap}人受入可能（${x.tit}：現在${fBase[a.i]}件→計画${fPlan[a.i]}件／全体：現在${SS.baseCnt[a.i]}件→計画${SS.simCnt[a.i]}件）">${a.cap>0?`+${a.cap}`:'0'}<small>人</small></button></div></div>
        <div class="moN"><span>現在 <b>${fBase[a.i]}件</b></span><span>計画 <b class="${fAdd[a.i]>0?'chg':''}">${fAdd[a.i]}件</b></span></div>
        <div class="moS"><div>${kb('者')}${stepOne('a','障害者',a)}</div><div>${kb('児')}${stepOne('c','障害児',a)}</div></div></div>`}).join('')}</div>`;
    return`""")
rep("""        <div class="csInner">
          <div class="csMl"><span class="csRowLab">開始月</span>""","""        ${moCards()}<div class="csInner" hidden>
          <div class="csMl"><span class="csRowLab">開始月</span>""")
# ---------------------------------------------------------------- 全合計一覧も月ごとのカード（4月〜3月を横1行）で出す
rep("""      <div class="csScroll">
        <div class="csInner">
          <div class="csMl"><span class="csRowLab">対象月</span>""","""      <div class="csScroll"><div class="moRow">${mStats.map(s=>{
          const lbl=s.overCnt>0?`+${s.overCnt}<small>超</small>`:s.overAvg?'逓減<small>超</small>':s.overCapP?'上限<small>超</small>':s.diffM===0?'0<small>枠</small>':`+${s.diffM}<small>枠</small>`;
          const cls=s.isOver?'over':s.diffM===0?'full':'';
          return`<div class="moC${s.M===T?' nw':''}${s.isOver?' ovr':''}"><div class="moH"><b>${ml(s.M)}</b><div class="moCap"><small>残枠/超</small><div class="csTotPill ${cls}" title="${ml(s.M)}：予定 ${s.totM}件 ／ 月間上限 ${monthCap}件">${lbl}</div></div></div>
            <div class="moN"><span>現在計 <b>${s.curM}件</b></span><span>計画増 <b class="${s.addM>0?'chg':''}">${s.addM>0?`+${s.addM}`:'0'}件</b></span><span>予定計 <b class="${s.isOver?'ovr':''}">${s.totM}件</b></span></div>
            <div class="moN last"><span title="相談支援専門員1人あたりの前6月平均取扱件数（40.0以上で逓減）">6月平均 <b class="${s.overAvg?'ovr':s.toriM>=35?'wrn':''}">${s.toriM.toFixed(1)}</b></span></div></div>`}).join('')}</div>
        <div class="csInner" hidden>
          <div class="csMl"><span class="csRowLab">対象月</span>""")
# ---------------------------------------------------------------- 戻るボタン：アプリの中で前に開いていた画面へ戻る
rep('<div class="brand"><span class="logo" aria-hidden="true">✦</span>',
    '<div class="brand"><button type="button" class="navBack" id="navBackBtn" disabled title="前の画面はありません" aria-label="戻る：前の画面はありません"><span class="nbI" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><path d="M19 12H5"/><path d="M11 18l-6-6 6-6"/></svg></span><span class="nbT">戻る<small class="nbTo"></small></span></button><span class="logo" aria-hidden="true">✦</span>')
rep("""  document.querySelectorAll('.nav a,.topNav a').forEach(a=>a.classList.toggle('on',a.dataset.v===ok));window.scrollTo(0,0);""",
    """  document.querySelectorAll('.nav a,.topNav a').forEach(a=>a.classList.toggle('on',a.dataset.v===ok));const ny=navEnter(ok);window.scrollTo(0,ny);""")
rep("""  requestAnimationFrame(()=>{initSx($('#v-'+ok));if(ok==='people')scrollPT()})}
window.addEventListener('hashchange',route);""",
    """  requestAnimationFrame(()=>{initSx($('#v-'+ok));if(ok==='people')scrollPT();if(ny)window.scrollTo(0,ny)})}
window.addEventListener('hashchange',route);""")
rep("function route(){const v=(location.hash||'#home').slice(1);", r"""// 戻るボタン：アプリの中で前に開いていた画面へ戻る（スクロール位置も戻す）。スマホ・ブラウザの「戻る」で詳細シートを閉じる
const NAV_NM={home:'ダッシュボード',work:'月次進捗・加算',people:'利用者台帳',calendar:'年間予定表',forms:'様式・記録',advice:'受入試算・助言',settings:'設定・データ'};
try{history.scrollRestoration='manual'}catch(e){}
let navCur=null,navTk=0,navSkip=false,navRepl=false;const navMem={y:{},seq:0};
try{Object.assign(navMem,JSON.parse(sessionStorage.getItem('ksNav')||'{}'))}catch(e){}
function navSave(){try{const k=Object.keys(navMem.y);if(k.length>300)k.slice(0,k.length-300).forEach(x=>delete navMem.y[x]);sessionStorage.setItem('ksNav',JSON.stringify(navMem))}catch(e){}}
function navFrom(st){return{n:st.ksN,d:st.d||0,v:st.v,pv:st.pv||null}}
function navEnter(v){let st=history.state;const trav=!!(st&&st.ksN!=null);
  if(!trav){const d=navRepl||!navCur?0:navCur.d+1;st={ksN:++navMem.seq,d,v,pv:navRepl||!navCur?null:navCur.v};navSave();try{history.replaceState(st,'')}catch(e){}}
  else if(st.v!==v){st=Object.assign({},st,{v});try{history.replaceState(st,'')}catch(e){}}
  navRepl=false;navCur=navFrom(st);navUpd();return trav?(+navMem.y[st.ksN]||0):0}
function navUpd(){const b=$('#navBackBtn');if(!b||!navCur)return;
  const to=navCur.d>0?(NAV_NM[navCur.pv]||'前の画面'):navCur.v!=='home'?NAV_NM.home:'';
  const tt=to?`「${to}」へ戻る`:'前の画面はありません';b.disabled=!to;b.title=tt;b.setAttribute('aria-label','戻る：'+tt);
  const s=b.querySelector('.nbTo');if(s)s.textContent=to}
function navBack(){if(!$('#cf').hidden){closeAsk(false);return}if(!$('#ov').hidden){leave(closeSheet);return}
  if(!navCur)return;if(navCur.d>0){history.back();return}if(navCur.v!=='home'){navRepl=true;location.replace('#home')}}
$('#navBackBtn').addEventListener('click',navBack);
addEventListener('scroll',()=>{if(navTk)return;navTk=requestAnimationFrame(()=>{navTk=0;if(navCur){navMem.y[navCur.n]=Math.round(scrollY);navSave()}
  const tb=$('#toTopBtn');if(tb)tb.classList.toggle('on',scrollY>700)})},{passive:true});
// 詳細シートを開いたら履歴を1つ足す（スマホ・ブラウザの「戻る」でシートだけ閉じる）
new MutationObserver(()=>{const open=!$('#ov').hidden,st=history.state||{};
  if(open&&!st.ksSheet&&navCur){const ns={ksN:++navMem.seq,d:navCur.d,v:navCur.v,pv:navCur.pv,ksSheet:1};navSave();try{history.pushState(ns,'');navCur=navFrom(ns)}catch(e){}}
  else if(!open&&st.ksSheet){navSkip=true;history.back()}
  navUpd()}).observe($('#ov'),{attributes:true,attributeFilter:['hidden']});
addEventListener('popstate',()=>{const st=history.state||{},prev=navCur;
  if(st.ksN!=null&&(!prev||st.v===prev.v))navCur=navFrom(st);
  if(navSkip){navSkip=false;navUpd();return}
  if(!$('#ov').hidden&&!st.ksSheet){const keep=Object.assign({},st);leave(()=>closeSheet(),()=>{const ns=Object.assign({},keep,{ksN:++navMem.seq,ksSheet:1});navSave();try{history.pushState(ns,'');navCur=navFrom(ns)}catch(e){}});navUpd();return}
  if(st.ksSheet&&$('#ov').hidden){navSkip=true;if(prev&&st.ksN<prev.n)history.back();else history.forward();return}
  navUpd()});
// ページの上へ（長い画面で使う）
{const tb=document.createElement('button');tb.type='button';tb.className='toTop';tb.id='toTopBtn';tb.title='ページの上へ';tb.setAttribute('aria-label','ページの上へ');
  tb.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5"/><path d="M6 11l6-6 6 6"/></svg><small>上へ</small>';
  tb.addEventListener('click',()=>window.scrollTo({top:0,behavior:'smooth'}));document.body.appendChild(tb)}
function route(){const v=(location.hash||'#home').slice(1);""")
# ---------------------------------------------------------------- v3：見やすさの改善（進捗の個別加算は選んだものだけ・受入試算は頻度を切替・配色は設定へ）
rep("let wkM=T,wkFlt='all',wkStaff='all';", "let wkM=T,wkFlt='all',wkStaff='all';\nconst wkAddsOpen=new Set();   // 個別加算の一覧を開いている利用者（再描画しても開いたまま）")
rep(r"""      <div class="addsWrap">
        <span class="albl">""", r"""      <div class="addsWrap${wkAddsOpen.has(c.id)?' open':''}">
        <span class="albl">""")
rep(r"""      </div>
      <div class="wkMemo">""", r"""        <button type="button" class="addsTog" data-wadds-tog="${esc(c.id)}" aria-expanded="${wkAddsOpen.has(c.id)}">${wkAddsOpen.has(c.id)?'閉じる ▴':availAdds.some(a=>curAdds.includes(a.id))?`選んだ加算 ${availAdds.filter(a=>curAdds.includes(a.id)).length}件 ・ 変更 ▾`:`＋ 個別加算を選ぶ（${availAdds.length}種類） ▾`}</button>
      </div>
      <div class="wkMemo">""")
rep("$('#wkList').addEventListener('change',e=>{", r"""$('#wkList').addEventListener('click',e=>{const t=e.target.closest('[data-wadds-tog]');if(!t)return;
  const id=t.dataset.waddsTog;if(wkAddsOpen.has(id))wkAddsOpen.delete(id);else wkAddsOpen.add(id);renderWork()});
$('#wkList').addEventListener('change',e=>{""")
rep('  <div class="capGrid" id="advCap"></div>', r"""  <div class="seg capTabs" id="capTabs" role="tablist" aria-label="モニタリング頻度の切替">
    <button type="button" role="tab" data-capt="3" class="on">3か月ごと</button>
    <button type="button" role="tab" data-capt="6">6か月ごと</button>
    <button type="button" role="tab" data-capt="12">年1回</button>
    <button type="button" role="tab" data-capt="all">全合計</button>
  </div>
  <div class="capGrid" id="advCap"></div>""")
rep(r'''    <div class="capCard" style="--cc:${x.c}">''', r'''    <div class="capCard" data-fq="${x.fqN}" style="--cc:${x.c}">''')
rep(r'''    <div class="capCard totCard${hasAnyOver?' hasOver':''}" style=''', r'''    <div class="capCard totCard${hasAnyOver?' hasOver':''}" data-fq="all" style=''')
rep("function renderAdvice(R){\n  lastR=R;", r"""// 受入試算：頻度（3か月・6か月・年1回・全合計）を1つずつ見る。選んだ頻度は画面を開いている間ずっと残る
let capTabSel='3';
function capTabApply(){document.querySelectorAll('#capTabs [data-capt]').forEach(b=>{const on=b.dataset.capt===capTabSel;b.classList.toggle('on',on);b.setAttribute('aria-selected',String(on))});
  document.querySelectorAll('#advCap .capCard').forEach(el=>{el.hidden=el.dataset.fq!==capTabSel})}
function renderAdvice(R){
  lastR=R;""")
rep("  if(prevSc.length)document.querySelectorAll('#advCap .csScroll').forEach((el,i)=>{if(prevSc[i])el.scrollLeft=prevSc[i]});", "  capTabApply();\n  if(prevSc.length)document.querySelectorAll('#advCap .csScroll').forEach((el,i)=>{if(prevSc[i])el.scrollLeft=prevSc[i]});")
rep("$('#advCap').addEventListener('click',e=>{", r"""document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('#capTabs [data-capt]');if(b){capTabSel=b.dataset.capt;capTabApply()}});
$('#advCap').addEventListener('click',e=>{""")
rep("""    <div class="palGrp" role="group" aria-label="カラーテーマ">
      <button type="button" class="palDot" data-pal="ocean" title="オーシャンブルー"></button>
      <button type="button" class="palDot" data-pal="emerald" title="エメラルドグリーン"></button>
      <button type="button" class="palDot" data-pal="sakura" title="サクラコーラル"></button>
      <button type="button" class="palDot" data-pal="mocha" title="カフェモカ（薄茶）"></button>
    </div>
""", "")
rep('<section class="view" id="v-settings" hidden>', r"""<section class="view" id="v-settings" hidden>
  <div class="palSet">
    <div class="palSetT"><b>🎨 画面の配色</b><small>この端末の画面の色を変えられます（この端末に記憶されます）</small></div>
    <div class="palGrp palOpts" role="group" aria-label="カラーテーマ">
      <button type="button" class="palDot palOpt" data-pal="ocean"><i></i><span>オーシャンブルー</span></button>
      <button type="button" class="palDot palOpt" data-pal="emerald"><i></i><span>エメラルドグリーン</span></button>
      <button type="button" class="palDot palOpt" data-pal="sakura"><i></i><span>サクラコーラル</span></button>
      <button type="button" class="palDot palOpt" data-pal="mocha"><i></i><span>カフェモカ（薄茶）</span></button>
    </div>
  </div>""")
rep("#swp,#v-home>.sec,#v-home>.note{max-width:none}\n", "#swp,#v-home>.sec,#v-home>.note{max-width:none}\n" + r"""/* 見やすさ（v3）：個別加算は選んだものだけ・頻度は1つずつ・配色は設定の中 */
.addsWrap:not(.open) .addChip:not(.on){display:none}
.addsTog{margin-left:auto;border:1.5px dashed color-mix(in srgb,var(--pri) 55%,transparent);background:var(--priSoft);color:var(--pri);border-radius:99px;padding:5px 12px;font:inherit;font-size:12px;font-weight:800;cursor:pointer;white-space:nowrap}
.addsTog:hover,.addsWrap.open .addsTog{border-style:solid}
.capCard[hidden]{display:none!important}
.capTabs{grid-template-columns:repeat(4,minmax(0,1fr));margin:0 0 12px}
.capTabs button{font-size:13.5px}
@media(max-width:600px){.capTabs button{font-size:12.5px;padding:0 4px}}
.palSet{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px 16px;margin:0 0 18px;box-shadow:var(--sh)}
.palSetT{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px;margin-bottom:10px}
.palSetT b{font-size:15px}
.palSetT small{color:var(--sub);font-size:12px}
.palOpts{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:8px;background:none;border:0;padding:0;border-radius:0}
.palDot.palOpt{width:100%;height:auto;border:1.5px solid var(--line);border-radius:12px;padding:8px 14px 8px 9px;background:var(--card);color:var(--ink);display:inline-flex;align-items:center;gap:9px;font:inherit;font-size:13.5px;font-weight:800;box-shadow:var(--sh);cursor:pointer}
.palDot.palOpt i{width:22px;height:22px;border-radius:50%;flex:none;box-shadow:inset 0 0 0 2px rgb(255 255 255/.5)}
.palDot.palOpt[data-pal=ocean] i{background:linear-gradient(135deg,#1d63dc,#0ea5e9)}
.palDot.palOpt[data-pal=emerald] i{background:linear-gradient(135deg,#059669,#14b8a6)}
.palDot.palOpt[data-pal=sakura] i{background:linear-gradient(135deg,#db2777,#8b5cf6)}
.palDot.palOpt[data-pal=mocha] i{background:linear-gradient(135deg,#7c5130,#c5894f)}
.palDot.palOpt.on{border-color:var(--pri);box-shadow:0 0 0 3px color-mix(in srgb,var(--pri) 25%,transparent);transform:none}
""")
# ---------------------------------------------------------------- v4：最初の画面を広く・進捗のカードを低く・文字を切らない
# 説明文は短く（スマホでは出さない）。CSVのボタンは、出す表のそばへ移す
rep("<b>ダッシュボード</b>：年間の売上見込み・今月の予定・制度移行アラートをひと目で確認できます。月の行を押すと詳細な計算内訳が開きます。", "<b>ダッシュボード</b>：売上見込みと今月の予定をまとめた画面です。月の行を押すと計算の内訳が開きます。")
rep("<b>月次進捗・個別加算チェック</b>：面談〜書類作成〜同意交付〜請求OKまでの進捗と、当月の個別加算（担当者会議・医療教育連携・集中支援等）をワンタップで記録し、売上見込みに即時反映します。", "<b>月次進捗</b>：利用者ごとの進捗と個別加算を記録します。加算は入力するとすぐ売上見込みに反映されます。")
rep('<button type="button" class="btn sm pri" data-nav="work">✅ 今月の進捗・加算を入力</button><button type="button" class="btn sm" id="csvSumBtn">📥 月別売上CSV</button></div>', '<button type="button" class="btn sm pri" data-nav="work">✅ 今月の進捗・加算を入力</button></div>')
rep('<h2 class="sec">月別の売上見込みと件数（年度）</h2>', '<div class="secRow"><h2 class="sec">月別の売上見込みと件数（年度）</h2><button type="button" class="btn sm" id="csvSumBtn">📥 月別売上CSV</button></div>')
rep('\n    <div class="pgA"><button type="button" class="btn sm" id="wkNowBtn">今月へ戻る</button><button type="button" class="btn sm" id="wkCsvBtn">📥 当月実績CSV</button></div>', '')
# 「今月へ戻る」は、ほかの月を見ているときだけ月の横に出す
rep('<b id="wkMonthLab"></b><button type="button" class="btn" data-wkm="1">', '<span class="wkMid"><b id="wkMonthLab"></b><button type="button" class="btn" id="wkNowBtn" hidden>今月へ<span class="adL">戻る</span></button></span><button type="button" class="btn" data-wkm="1">')
rep("if(labEl){labEl.textContent=labL(wkM)+(wkM===T?'（今月）':'');labEl.classList.toggle('cur',wkM===T)}", "if(labEl){labEl.innerHTML=labL(wkM).replace(/（\\d+）$/,'<i class=\"wkY\">$&</i>')+(wkM===T?'（今月）':'');labEl.classList.toggle('cur',wkM===T);$('#wkNowBtn').hidden=wkM===T}")
rep("""'🎉 全件請求OK！':`残り ${allItems.length-doneCnt} 件`}</span>
    </div>""", """'🎉 全件請求OK！':`残り ${allItems.length-doneCnt} 件`}</span><button type="button" class="btn sm" id="wkCsvBtn">📥 当月実績CSV</button></div>
    </div>""")
rep("""      <span class="pillB ${doneCnt===allItems.length&&allItems.length?'n':'m'}">""", """      <div class="wkTopR"><span class="pillB ${doneCnt===allItems.length&&allItems.length?'n':'m'}">""")
rep("$('#wkCsvBtn').addEventListener('click',()=>{\n", "$('#wkTop').addEventListener('click',e=>{if(!e.target.closest('#wkCsvBtn'))return;\n")
rep("＋ 予定外の利用者（集中支援・入院連携等）を追加…</option>", "＋ 予定外の利用者を追加（集中支援など）</option>")
# 上のメニュー：よくあるノートPCの幅（1024〜1439px）で2段に折れていたのを1段にする（せまい幅では絵文字を隠す）
for _v, _ic in [("home", "📊"), ("work", "✅"), ("people", "👥"), ("calendar", "📅"), ("forms", "📝"), ("advice", "💡"), ("settings", "⚙️")]:
    rep(f'  <a href="#{_v}" data-v="{_v}">{_ic} ', f'  <a href="#{_v}" data-v="{_v}"><i class="nvI">{_ic}</i>')
rep("pill.textContent=`● 未保存変更（前回 ${fmtDTShort(m.lastAt)}）`;", "pill.innerHTML=`● 未保存変更<span class=\"bkW\">（前回 ${esc(fmtDTShort(m.lastAt))}）</span>`;")
rep("pill.textContent=`✓ 保存済 ${fmtDTShort(m.lastAt)}`;", "pill.innerHTML=`✓ 保存済 <span>${esc(fmtDTShort(m.lastAt))}</span>`;")
# 手順ボタンの文字は「・」のところでだけ折り返す
rep('<span class="stpLbl">${s.lbl}</span>', '<span class="stpLbl"><i>${s.lbl.replace(" ","&nbsp;").replace("・","・</i><wbr><i>")}</i></span>')
# 進捗のカード：加算を選んでいないときは、書類ボタン・メモ・加算を1行に並べる
rep("""    return`<div class="wkCard ${kCls}${p.st>=4?' done':''}" data-wcid=""", """    const adx=wkAddsOpen.has(c.id)||availAdds.some(a=>curAdds.includes(a.id));   // 加算の一覧を開いている、または選んだ加算がある
    return`<div class="wkCard ${kCls}${p.st>=4?' done':''}${adx?' adx':''}" data-wcid=""")
rep("`＋ 個別加算を選ぶ（${availAdds.length}種類） ▾`", "`＋ <span class=\"adL\">個別</span>加算を選ぶ（${availAdds.length}<span class=\"adL\">種類</span>） ▾`")
rep(".palDot.palOpt.on{border-color:var(--pri);box-shadow:0 0 0 3px color-mix(in srgb,var(--pri) 25%,transparent);transform:none}\n", ".palDot.palOpt.on{border-color:var(--pri);box-shadow:0 0 0 3px color-mix(in srgb,var(--pri) 25%,transparent);transform:none}\n" + r"""/* v4：最初の画面を広く・進捗のカードを低く・文字を切らない */
.pageGuide .pgT>span{flex:none}
.secRow{display:flex;align-items:center;justify-content:space-between;gap:10px;margin:24px 0 12px;scroll-margin-top:110px}
.secRow .sec{margin:0;min-width:0}.secRow .btn{flex:none}
.wkMid{display:flex;align-items:center;gap:8px;min-width:0}.wkY{font-style:normal}
.wkTopR{display:flex;align-items:center;gap:10px;flex:none}
.wkCard{display:flex;flex-wrap:wrap;align-items:center;gap:9px 10px}
.wkCard>.wkHd,.wkCard>.steps{flex:1 1 100%;margin:0;min-width:0}
.wkAmt{display:flex;align-items:baseline;justify-content:flex-end;gap:8px}.wkAmt small{order:-1}
.wkCard>.wkFrmRow{order:3;flex:0 1 auto;margin:0;padding:0;border:0}
.wkCard>.wkMemo{order:4;flex:1 1 170px;margin:0;min-width:0}
.wkCard>.addsWrap{order:5;padding:0;border:0}
.wkCard:not(.adx)>.addsWrap .albl{display:none}
.wkCard.adx>.addsWrap{order:2;flex:1 1 100%;padding-top:9px;border-top:1px dashed var(--line)}
.stpLbl{white-space:normal;overflow:visible;text-align:left}.stpLbl i{font-style:normal;white-space:nowrap}
.moC .moH b{font-size:15px;letter-spacing:-.06em}
.palSet{max-width:1280px;margin-inline:auto}
.txLine small.txF.wrap{white-space:normal;word-break:keep-all;overflow-wrap:anywhere;overflow-x:visible}
.txLine small.txF:not(.wrap) wbr{display:none}
@media(min-width:641px){#cityFlt{flex:0 1 138px;width:138px}#nameFlt{flex:0 1 124px;width:124px}}
@media(max-width:859px){.addsTog .adL{display:none}}
@media(max-width:640px){
  .pageGuide:not(.pplBar){display:none}
  .adL{display:none}
  .secRow{margin:20px 0 10px}.secRow .sec{font-size:16px}.secRow .btn.sm{min-height:36px;padding:3px 10px;font-size:12.5px}
  .grp{gap:6px;padding:8px 10px}.grp h2{font-size:clamp(13px,3.7vw,16px)}.grp span{font-size:clamp(12px,3.3vw,14px)}
  #wkMonthBar{gap:5px}#wkMonthBar b{padding-inline:10px}.wkMid{gap:5px}
  .wkTop{padding:12px 14px;margin-bottom:10px}
  .wkTopHd{flex-wrap:nowrap;align-items:flex-start;gap:8px;margin-bottom:9px}
  .wkStats{flex:1 1 0;min-width:0;flex-flow:column nowrap;gap:3px}.wkStats .wsBig{font-size:19px}.wkStats .wsSub{font-size:13px}
  .wkTopR{flex-direction:column;align-items:flex-end;gap:6px}.wkTopR .btn.sm{min-height:34px;padding:3px 9px;font-size:12px}
  .wkProg{height:9px}.wkBar{margin-bottom:10px}.wkBar select{flex:1 1 100%;min-width:0}
  .wkCard{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 6px;padding:12px}
  .wkCard>.wkHd,.wkCard>.wkMemo,.wkCard>.wkFrmRow,.wkCard>.addsWrap{grid-column:1/-1}
  .wkCard>.steps{display:contents}
  .wkCard:not(.adx)>.addsWrap{order:0}.wkCard.k-u:not(.adx)>.addsWrap,.wkCard.k-n:not(.adx)>.addsWrap{grid-column:auto}
  .wkCard.adx>.steps:not(.cols4)>.stp:last-child{grid-column:1/-1}
  .wkCard:not(.adx)>.addsWrap .addsTog{width:100%;min-height:40px;border-radius:10px;padding:4px 6px}
  .wkHd{justify-content:flex-start;gap:5px 7px}.wkWho{display:contents}
  .wkWho .wmeta{flex:1 1 calc(100% - 150px);min-width:0}.wkAmt{flex:none;margin-left:auto}
  .palSet{padding:11px 12px}.palSetT{margin-bottom:8px}.palOpts{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}
  .palDot.palOpt{font-size:clamp(11px,3.2vw,12.5px);padding:7px 8px 7px 7px;gap:7px}.palDot.palOpt i{width:18px;height:18px}
}
.topNav .nvI{font-style:normal}
@media(max-width:1639px){.bkPill .bkW{display:none}}
@media(min-width:860px) and (max-width:1439px){.topNav{gap:6px 2px}.topNav>a{padding-inline:9px;gap:4px}.bkGrp{gap:5px;flex-wrap:nowrap}.bkBtns{gap:5px}.bkBtn{padding-inline:10px}}
@media(min-width:860px) and (max-width:1299px){.topNav .nvI{display:none}}
@media(min-width:860px) and (max-width:1139px){.topNav>a{padding-inline:7px;font-size:12.5px;letter-spacing:0}.bkPill{padding-inline:8px;font-size:11.5px}.bkBtn{padding-inline:8px;font-size:12.5px;gap:3px}}
@media(max-width:560px){.top .fy{justify-content:flex-start;gap:8px}.top .fy>select{flex:1 1 auto;order:-1}}
@media(max-width:480px){.wkY{display:none}}
@media(max-width:380px){#sb-city{padding-inline:8px 2px;letter-spacing:-.02em}}
@media(max-width:640px){.toast.toast{white-space:normal;width:max-content;border-radius:18px;text-align:center;line-height:1.45;font-size:13.5px}}
@media print{.secRow .btn,.wkTopR .btn,.wkBar,.wkFrmRow,.addsTog,.wkCard:not(.adx)>.addsWrap,.wkMid .btn{display:none!important}.wkCard{break-inside:avoid}}
""")
# ---------------------------------------------------------------- v5：文字をはっきり（背景とのコントラスト比 4.5 以上）
# 同じ色を「文字」と「白い文字をのせる地」の両方に使っていたので分ける。文字用は名前の末尾に T（明るい画面では濃く、暗い画面では明るく）
rep("  --pri:#1d63dc;\n  --pri2:#0284c7;\n", "  --pri:#1d63dc;\n  --pri2:#057bb9;\n  --priT:light-dark(#0e56ce,#80affe);\n")
rep("  --pri:#059669;\n  --pri2:#0d9488;\n", "  --pri:#01855d;\n  --pri2:#078379;\n  --priT:light-dark(#026747,#45bb8c);\n")
rep("  --pri:#db2777;\n  --pri2:#7c3aed;\n", "  --pri:#db2777;\n  --pri2:#7c3aed;\n  --priT:light-dark(#b2005c,#ff74a8);\n")
rep("  --pri:light-dark(#8b5a2b,#d49b63);\n  --pri2:light-dark(#b0743d,#e2b27e);\n", "  --pri:light-dark(#8b5a2b,#9b6230);\n  --pri2:#a26730;\n  --priT:light-dark(#7d4d1f,#d49b63);\n")
rep("  --mo:#0284c7;\n", "  --mo:#057bb9;\n  --moT:light-dark(#046498,#56b5f5);\n")
rep("  --up:#e11d48;\n", "  --up:#e11d48;\n  --upT:light-dark(#bf0138,#ff8a92);\n")
rep("  --nw:#059669;\n", "  --nw:#01855d;\n  --nwT:light-dark(#026747,#4ec494);\n")
rep("  --ad:#d97706;\n", "  --ad:#b16002;\n  --adT:light-dark(#914d01,#f2984a);\n")
rep("  --ch:#7c3aed;\n", "  --ch:#7c3aed;\n  --chT:light-dark(#752fe3,#b39bff);\n")
rep("  --tk:#0d9488;\n  --ok:light-dark(#058c5f,#34d399);\n  --warn:light-dark(#dc2626,#f87171);\n", "  --tk:#078379;\n  --ok:light-dark(#026443,#34d399);\n  --warn:light-dark(#c10413,#fe7c6f);\n")
head, _n = re.subn(r'(?<![-\w])color:var\(--(pri|mo|up|nw|ch)\)', r'color:var(--\1T)', head)
assert _n > 60, _n
rep("border-radius:50%;background:#fff;color:var(--priT)", "border-radius:50%;background:#fff;color:var(--pri)")   # 戻るボタンの矢印は、いつも白い丸の中
# 白い文字をのせる地：色みはそのままで少し濃く
for _old, _new, _c in [
    ("#0f3d7a 0%,#1d63dc 55%,#0284c7 100%", "#0f3d7a 0%,#0f57cf 55%,#036397 100%", 1),
    ("#064e3b 0%,#059669 55%,#0d9488 100%", "#064e3b 0%,#056b4a 55%,#046961 100%", 1),
    ("#831843 0%,#db2777 52%,#7c3aed 100%", "#831843 0%,#cb096a 52%,#7732e6 100%", 1),
    ("#4e331f 0%,#7c5130 55%,#a87549 100%", "#4e331f 0%,#6f4829 55%,#815124 100%", 1),
    ("(135deg,#f59e0b,#f97316)", "(135deg,#c05504,#cb4a03)", 5), ("(135deg,#f59e0b,#ea580c)", "(135deg,#c05504,#cb4a03)", 1),
    ("(135deg,#8b5cf6,#a855f7)", "(135deg,#7c3aed,#9333ea)", 2), ("(135deg,#8b5cf6,#9333ea)", "(135deg,#7c3aed,#9333ea)", 1),
    ("(135deg,#0d9488,#14b8a6)", "(135deg,#0f766e,#058376)", 1), ("(135deg,#059669,#10b981)", "(135deg,#01855d,#08855c)", 2),
    ("(135deg,#10b981,#059669)", "(135deg,#08855c,#01855d)", 1), ("(135deg,#059669,#0d9488)", "(135deg,#01855d,#078379)", 2),
    ("(135deg,#0ea5e9,#0284c7)", "(135deg,#027cb2,#057bb9)", 1), ("(135deg,#f43f5e,#e11d48)", "(135deg,#df264e,#d0153f)", 1),
    ("(135deg,#e11d48,#f43f5e)", "(135deg,#d0153f,#df264e)", 1), ("#059669 0%,#0d9488 55%,#0284c7 100%", "#056b4a 0%,#046961 55%,#036397 100%", 1),
    ("#1d4ed8 0%,#4f46e5 55%,#7c3aed 100%", "#1d4ed8 0%,#4338ca 55%,#6d28d9 100%", 1), ("#d97706 0%,#ea580c 60%,#e11d48 100%", "#9a4f00 0%,#ad4108 60%,#be123c 100%", 1),
    ("#be123c 0%,#e11d48 55%,#9333ea 100%", "#9f1239 0%,#be123c 55%,#7e22ce 100%", 1), ("(135deg,#0f766e,#1e293b)", "(135deg,#0b5f58,#1e293b)", 1),
    (".txPay.pm{background:#14b8a6}", ".txPay.pm{background:#058376}", 1), (".txPay.py2{background:#d97706}", ".txPay.py2{background:#b16002}", 1),
]:
    rep(_old, _new, _c)
# 直書きの文字色と、淡い箱（年末調整・確定申告の案内）：暗い画面でも読めるように
for _old, _new in [
    (".advHeroBot .ahTxH button{color:#0f766e}", ".advHeroBot .ahTxH button{color:light-dark(#0f766e,#5eead4)}"),
    (".ahPL td.neg{color:#dc2626}.ahPL td.dv.up{color:#059669}.ahPL td.dv.dn{color:#dc2626}", ".ahPL td.neg,.ahPL td.dv.dn{color:var(--warn)}.ahPL td.dv.up{color:var(--nwT)}"),
    (".moN b.chg{color:#b45309}.moN b.ovr{color:#dc2626}.moN b.wrn{color:#d97706}", ".moN b.chg,.moN b.wrn{color:var(--adT)}.moN b.ovr{color:var(--warn)}"),
    (".csSt.inh .csStV{color:#a16207;", ".csSt.inh .csStV{color:light-dark(#7a4b00,#fbbf24);"),
    (".advHeroBot .ahQw{margin:0;font-size:10.5px;font-weight:700;color:#b45309!important;", ".advHeroBot .ahQw{margin:0;font-size:10.5px;font-weight:700;color:var(--adT)!important;"),
    (".txQuickW{margin:0;font-size:11.5px;color:#b45309;", ".txQuickW{margin:0;font-size:11.5px;color:var(--adT);"),
    (".cal .simN{display:block;font-size:10.5px;font-weight:800;color:#ca8a04;", ".cal .simN{display:block;font-size:10.5px;font-weight:800;color:light-dark(#7a4b00,#fbbf24);"),
    (".cal tr.calSimTot td small{display:block;font-size:10.5px;color:#a16207}", ".cal tr.calSimTot td small{display:block;font-size:10.5px;color:light-dark(#7a4b00,#fbbf24)}"),
    (".txQuickH{margin:0;font-size:14px;font-weight:900;color:#0f766e}", ".txQuickH{margin:0;font-size:14px;font-weight:900;color:light-dark(#0f766e,#5eead4)}"),
    (".txWarn{margin:0;font-size:12px;font-weight:700;color:#b45309}", ".txWarn{margin:0;font-size:12px;font-weight:700;color:var(--adT)}"),
    (".txCardH small{display:block;font-size:11px;font-weight:800;color:var(--tc)}", ".txCardH small{display:block;font-size:11px;font-weight:800;color:light-dark(color-mix(in oklab,var(--tc) 76%,#000),color-mix(in oklab,var(--tc) 60%,#fff))}"),
    (".txOk{background:#ecfdf5}.txOk b{color:#047857}.txNg{background:#fffbeb}.txNg>b{color:#92400e}", ".txOk{background:light-dark(#ecfdf5,#0c2f27)}.txOk b{color:light-dark(#047857,#6ee7b7)}.txNg{background:light-dark(#fffbeb,#33260c)}.txNg>b{color:light-dark(#92400e,#fcd34d)}"),
    (':root[data-theme="dark"] .txOk,:root[data-theme="dark"] .txNg{color:#1f2937}\n', ""),
    (".txWho.c{background:#ccfbf1;color:#115e59}.txWho.p{background:#dbeafe;color:#1e40af}:root[data-theme=\"dark\"] .txWho.c{color:#115e59!important}:root[data-theme=\"dark\"] .txWho.p{color:#1e40af!important}", ".txWho.c{background:light-dark(#ccfbf1,#134e4a);color:light-dark(#115e59,#99f6e4)}.txWho.p{background:light-dark(#dbeafe,#1e3a8a);color:light-dark(#1e40af,#dbeafe)}"),
    (".txIc{font-size:30px;line-height:1}", ".txIc{font-size:30px;line-height:1;flex:none}"),
    (".capHd .cbest{display:inline-flex;align-items:center;gap:2px;padding:2px 7px;border-radius:99px;background:color-mix(in srgb,var(--cc,var(--pri)) 16%,var(--card));color:var(--cc,var(--pri));", ".capHd .cbest{display:inline-flex;align-items:center;gap:2px;padding:2px 7px;border-radius:99px;background:color-mix(in srgb,var(--cc,var(--pri)) 16%,var(--card));color:light-dark(color-mix(in oklab,var(--cc,var(--pri)) 80%,#000),color-mix(in oklab,var(--cc,var(--pri)) 58%,#fff));"),
    (".csCur span.cyc{color:var(--cc,var(--pri));", ".csCur span.cyc{color:light-dark(color-mix(in oklab,var(--cc,var(--pri)) 80%,#000),color-mix(in oklab,var(--cc,var(--pri)) 58%,#fff));"),
    (".csMl span.nw{color:var(--hi)}", ".csMl span.nw{color:var(--adT)}"),
    (".pt thead th.svcTop small{font-weight:600;margin-left:4px;opacity:.85", ".pt thead th.svcTop small{font-weight:600;margin-left:4px;opacity:1"),
    (".csPillBtn small{font-size:8.5px;font-weight:700;opacity:.88", ".csPillBtn small{font-size:8.5px;font-weight:700;opacity:1"),
    (".csPillBtn.z0{opacity:.48;", ".csPillBtn.z0{opacity:.85;"),
    (".seg small{font-weight:600;margin-left:2px;opacity:.8", ".seg small{font-weight:600;margin-left:2px;opacity:1"),
    (".pt td.amt.z0{color:var(--sub);opacity:.44;", ".pt td.amt.z0{color:var(--sub);opacity:.9;"),
    (".navBack .nbT small{font-size:10px;font-weight:700;opacity:.86", ".navBack .nbT small{font-size:10px;font-weight:700;opacity:1"),
    ("background:rgb(255 255 255/.24);letter-spacing:.06em}", "background:rgb(255 255 255/.14);letter-spacing:.06em}"),
    (".top .bsub{font-size:11.5px;color:rgb(255 255 255/.82)", ".top .bsub{font-size:11.5px;color:rgb(255 255 255/.94)"),
    (".kpi.main .pill{background:rgb(255 255 255/.22)", ".kpi.main .pill{background:rgb(255 255 255/.1)"),
    ("border-radius:99px;background:rgb(255 255 255/.2);backdrop-filter:blur(6px);font-size:12px;", "border-radius:99px;background:rgb(255 255 255/.12);backdrop-filter:blur(6px);font-size:12px;"),
    (".stp.on .stpChk{opacity:1;background:color-mix(in srgb,currentColor 18%,transparent)}", ".stp.on .stpChk{opacity:1;background:color-mix(in srgb,currentColor 6%,transparent)}"),
    (".pt .pyBar .pySum{font-size:12px;color:var(--sub);", ".pt .pyBar .pySum{font-size:12px;color:var(--ink);"),
    ("box-shadow:none!important;font-weight:700;opacity:.82}", "box-shadow:none!important;font-weight:700}"),
    ("color:var(--ok);background:color-mix(in srgb,var(--nw) 10%,var(--plane))}", "color:var(--ok);background:color-mix(in srgb,var(--nw) 5%,var(--plane))}"),
    ("color:var(--priT);background:color-mix(in srgb,var(--pri) 10%,var(--plane))}", "color:var(--priT);background:color-mix(in srgb,var(--pri) 5%,var(--plane))}"),
    (".pt tfoot td.amt.act{background:color-mix(in srgb,var(--nw) 12%,var(--plane))", ".pt tfoot td.amt.act{background:color-mix(in srgb,var(--nw) 5%,var(--plane))"),
    (".pt tfoot td.amt.est{background:color-mix(in srgb,var(--pri) 12%,var(--plane))", ".pt tfoot td.amt.est{background:color-mix(in srgb,var(--pri) 5%,var(--plane))"),
]:
    rep(_old, _new)
rep("td.yt.z0{color:var(--sub);opacity:.45;", "td.yt.z0{color:var(--sub);", 2)
rep("background:var(--hi);color:#fff", "background:#c05504;color:#fff", head.count("background:var(--hi);color:#fff"))
rep(".ct th.now{background:var(--hi)!important;", ".ct th.now{background:#c05504!important;")
rep("background:var(--warn);color:#fff", "background:#dc2626;color:#fff", head.count("background:var(--warn);color:#fff"))
rep(".csTotPill.over{background:var(--warn);border-color:var(--warn);color:#fff", ".csTotPill.over{background:#dc2626;border-color:#dc2626;color:#fff")
rep("@media print{.secRow .btn,", "::placeholder{color:var(--sub);opacity:.9}\n@media print{.secRow .btn,")
# 様式の画面へ渡す主役の色と、様式の画面の「実施済・今月・期限切れ」の印も同じ考え方で
for _old, _new in [
    ("pri:'#3b82f6',priSoft:'#172e54'", "pri:'#80affe',priSoft:'#172e54'"), ("pri:'#1d63dc',priSoft:'#e7eef8'", "pri:'#0e56ce',priSoft:'#e7eef8'"),
    ("pri:'#10b981',priSoft:'#11382c'", "pri:'#45bb8c',priSoft:'#11382c'"), ("pri:'#059669',priSoft:'#e3f3ec'", "pri:'#026747',priSoft:'#e3f3ec'"),
    ("pri:'#ec4899',priSoft:'#3c1630'", "pri:'#ff74a8',priSoft:'#3c1630'"), ("pri:'#db2777',priSoft:'#f7e5ee'", "pri:'#b2005c',priSoft:'#f7e5ee'"),
    ("pri:'#8b5a2b',priSoft:'#efe2d0'", "pri:'#7d4d1f',priSoft:'#efe2d0'"),
]:
    rep(_old, _new)
crep(".mc-done,.mc-extra{background:var(--ok);color:#fff}.mc-now{background:var(--warn);color:#fff}", ".mc-done,.mc-extra{background:var(--ok);color:light-dark(#fff,#0b1512)}.mc-now{background:var(--warn);color:light-dark(#fff,#0b1512)}")
crep(".mc-late{background:var(--bad);color:#fff}", ".mc-late{background:var(--bad);color:light-dark(#fff,#0b1512)}")
crep(".late{color:#b42318}.now{color:#b45309}", ".late{color:var(--bad)}.now{color:var(--warn)}")
crep("color:#fff;background:#8a958f}.ck-ok .ckmark{background:var(--accent)}", "color:#fff;background:#66726c}.ck-ok .ckmark{background:var(--accent);color:var(--accent-ink)}")
crep(".btn.danger{color:#b42318;", ".btn.danger{color:var(--bad);")
crep(".note.warn{color:#9a4b07}", ".note.warn{color:light-dark(#9a4b07,#fbbf24)}")
# ---------------------------------------------------------------- v6：画面を開くだけの確認をなくす・二度押しで誤って動かないようにする
# 詳細・台帳・内訳・利用者の追加は、押すとすぐ開く（開くだけでデータは変わらない）。保存・変更・削除・読み込みの前の確認は残す
rep("""// 利用者の詳細確認ダイアログを開く共通ヘルパー
function askClientDetail(id){const p=S.clients.find(x=>x.id===id);ask('詳細を開きますか？',`<p>「${esc(p?dname(p):'')}」の詳細（予定・金額）を開きます。</p>`,'開く',()=>detail(id))}
""", "")
rep("をクリックした時だけ詳細確認を開く", "をクリックした時だけ詳細を開く")
rep("askClientDetail(", "detail(", 3)
rep("function askLedger(id){const c=S.clients.find(x=>x.id===id);if(!c)return;ask('台帳へ移りますか？',`<p>「${esc(dname(c))}」の台帳（編集画面）を開きます。</p>`,'移る',()=>form(id))}", "function openLedger(id){if(S.clients.some(x=>x.id===id))form(id)}")
rep("askLedger(", "openLedger(", 4)
rep("const askBk=v=>ask('内訳に進みますか？',`<p>${v==='all'?fyl(S.settings.fy)+'全体':lab(+v)}の金額の内訳を開きます。</p>`,'進む',()=>breakdown(v));\n", "")
rep("askBk(", "breakdown(", 2)
rep("$('#addBtn').addEventListener('click',()=>ask('新しい利用者を追加しますか？','<p>利用者を追加する画面を開きます。</p>','開く',()=>form('')));", "$('#addBtn').addEventListener('click',()=>form(''));")
# 二度押しの2回目を無視する。画面が開く・閉じる・切り替わると、同じ場所に別のボタンや「外側（押すと閉じる）」が来るため
# （これまでは「保存」を二度押しすると画面がすぐ閉じ、年間予定表のマスの二度押しで予定が変わることがあった）。同じボタンの連打（戻る・＋−）はそのまま効く
# 台帳・年間予定表・棒グラフの文字をなぞって選んだとき（受給者証番号のコピーなど）も、押したことにしない
rep("$('#ov').addEventListener('click',e=>{if(e.target.id==='ov')leave(closeSheet)});\n", """// 二度押しの2回目を無視する：画面が切り替わった直後（0.5秒以内）に、ほぼ同じ場所で、さっきと別の物を押したとき
{let at=-1e9,px=0,py=0,last=null,sel='';const picked=()=>{const g=getSelection();return g&&!g.isCollapsed?String(g):''},mark=()=>{at=performance.now()},ob=new MutationObserver(mark);
for(const q of ['#ov','#cf'])ob.observe($(q),{attributes:true,attributeFilter:['hidden']});
for(const q of ['#sheet','#dlg'])ob.observe($(q),{childList:true});
addEventListener('hashchange',mark);
const what=e=>e.target.closest('button,a,summary,label,input,select,textarea,[role=button],td')||e.target;
for(const t of ['mousedown','click'])document.addEventListener(t,e=>{if(!e.isTrusted||!e.target.closest)return;
  if(Math.min(e.timeStamp||Infinity,performance.now())-at<500&&Math.abs(e.clientX-px)<40&&Math.abs(e.clientY-py)<40&&what(e)!==last){e.preventDefault();e.stopPropagation();return}
  if(t==='mousedown'){sel=picked();return}
  if(e.target.closest('#cards,#calT,#bars')){const g=picked();if(g&&g!==sel){e.stopPropagation();return}} // 文字をなぞって選んだだけ
  px=e.clientX;py=e.clientY;last=what(e)},true)}
$('#ov').addEventListener('click',e=>{if(e.target.id==='ov')leave(closeSheet)});
""")
# ---------------------------------------------------------------- v7：スマホの年間予定表で、半年分（6か月）を一度に見えるようにする
# 左の列（番号・市町村・特・利用者）を横1行から2行に組み替えて細くする。パソコン・iPad・印刷は変えない（screen かつ 640px 以下だけ）
rep(".cal tr.calSimTot td small{display:block;font-size:10.5px;color:light-dark(#7a4b00,#fbbf24)}\n", """.cal tr.calSimTot td small{display:block;font-size:10.5px;color:light-dark(#7a4b00,#fbbf24)}
.fySegBar .seg.calHf{display:none}
/* v7：スマホの年間予定表。名前の下に番号・市町村を小さく入れて左の列を細くし、6か月がちょうど入る幅にする */
@media screen and (max-width:640px){
.fySegBar .seg.calHf{display:grid;grid-template-columns:repeat(3,1fr);flex:1 1 100%;padding:3px}.fySegBar .seg.calHf button{min-height:34px;height:34px}
.cal{--lw:112px;--cw:clamp(36px,calc((100vw - 2*max(3.5vw,14px) - 2px - var(--lw))/6),50px)}
.cal table{min-width:0;border-collapse:separate;border-spacing:0}
.cal thead tr:first-child th:nth-child(n+2):nth-child(-n+13),.cal td:nth-child(n+2):nth-child(-n+13){box-sizing:border-box;min-width:var(--cw);width:var(--cw);padding-left:1px;padding-right:1px}
.cal thead tr:first-child th:first-child,.cal td:first-child,.cal tr.calSum td:first-child{box-sizing:border-box;width:var(--lw);min-width:var(--lw);max-width:var(--lw);padding:4px 5px 4px 8px;box-shadow:5px 0 7px -6px rgb(15 23 42/.35)}
.cal tr.calSum td{padding-top:3px;padding-bottom:3px}.cal th.yt,.cal td.yt{min-width:calc(var(--cw)*3 - 22.4px)}.cal td.yt,.cal tr.calSum td.yt{padding-right:7px}
.cal tr.calSum td:first-child{font-size:12px;white-space:normal;word-break:keep-all;line-height:1.25}.cal tr.calSum td:first-child .sw{width:11px;height:11px;margin-right:4px}
.cal .rw{grid-template:"nm nm nm" auto "no cy k2" auto/auto minmax(0,1fr) auto;gap:2px 3px}
.cal .rw .nm{grid-area:nm;padding:0;white-space:normal;word-break:keep-all;overflow-wrap:anywhere;line-height:1.25}
.cal .rw .no{grid-area:no}.cal .rw .cy{grid-area:cy;font-size:11px;line-height:1.3;text-align:left;white-space:normal}.cal .rw .k2{grid-area:k2}
.cal .rw .nk{min-width:1.6em;height:1.5em;padding:0 2px;border-radius:5px;font-size:10.5px}.cal .rw .k2 .kb{font-size:9px}
.cal .rw>span:last-child,.cal .rw.hd .no,.cal .rw.hd .k2{display:none}
.cal .rw.hd{gap:1px}.cal .rw.hd .nm,.cal .rw.hd .cy{justify-self:start}.cal .rw.hd .cy{grid-column:1/-1;font-size:11px;font-weight:700;color:var(--sub)}
.cal thead th{padding:5px 2px}.cal th.tc{min-width:3.2em;padding:4px 2px}.cal td.tc{min-width:3.2em}
.cal thead th.ytTop{padding:4px 8px;font-size:11.5px;white-space:nowrap}.cal thead th.ytTop b{display:inline;margin:0 0 0 6px;font-size:13.5px}
.cal thead tr.r2 th{padding:3px 6px}.cal thead tr.r2 th b{margin-top:0}
.cal tr.calSimHd td:first-child{width:auto;max-width:none;overflow:visible;box-shadow:none;padding:6px 0}.cal .simN{margin-top:3px}
.cal tr.calSimHd .simHdIn{position:sticky;left:10px;display:inline-block;box-sizing:border-box;max-width:calc(100vw - 2*max(3.5vw,14px) - 22px);white-space:normal;line-height:1.5}
}
""")
rep('<div class="seg" id="calSeg" role="tablist" aria-label="区分で切り替え"></div>', '<div class="seg" id="calSeg" role="tablist" aria-label="区分で切り替え"></div>\n    <div class="seg calHf" id="calHf" role="group" aria-label="表に出す月を選ぶ"><button type="button" data-hf="0">4〜9月</button><button type="button" data-hf="1">10〜3月</button><button type="button" data-hf="2">年度計</button></div>')
rep("<td>試算を入れた合計件数</td>", "<td>試算を入れた<wbr>合計件数</td>")
rep("🧪 受入試算（「受入試算・助言」で足した人。まだ決まっていない予定です）　<button type=\"button\" class=\"btn sm\" data-gov=\"advice\">試算を変える ›</button></td>", "<span class=\"simHdIn\">🧪 受入試算（「受入試算・助言」で足した人。まだ決まっていない予定です）　<button type=\"button\" class=\"btn sm\" data-gov=\"advice\">試算を変える ›</button></span></td>")
rep("  if(calBox){calBox.scrollTop=prevTop;calBox.scrollLeft=prevLeft}\n}\n", """  if(calBox){calBox.scrollTop=prevTop;calBox.scrollLeft=prevLeft}
  if(calFY!==R.ms[0]){calFY=R.ms[0];calNow()}else calHfUpd();
}
// スマホの年間予定表：表に出す月（4〜9月／10〜3月／年度計）を切り替える。開いたときと年度を変えたときは、今月がある半年（ほかの年度は4月から）を出す
let calFY=null;
const calTh=()=>[...document.querySelectorAll('#calT thead tr:first-child th')];
function calPos(i){const b=$('.cal'),h=calTh();return i===2?b.scrollWidth-b.clientWidth:i===1&&h[7]?h[7].offsetLeft-h[0].offsetWidth:0}
function calHfUpd(){const b=$('.cal');if(!b.offsetWidth)return;const x=b.scrollLeft,m=calPos(1),z=calPos(2),k=x<m/2?0:x<(m+z)/2?1:2;$('#calHf').querySelectorAll('button').forEach((e,i)=>{e.classList.toggle('on',i===k);e.setAttribute('aria-pressed',String(i===k))})}
function calNow(){const b=$('.cal');if(!b.offsetWidth)return;if(matchMedia('(max-width:640px)').matches)b.scrollLeft=calPos(calTh().findIndex(x=>x.classList.contains('now'))>6?1:0);calHfUpd()}
$('#calHf').addEventListener('click',e=>{const t=e.target.closest('button[data-hf]');if(t)$('.cal').scrollTo({left:calPos(+t.dataset.hf),behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})});
{let k=0;$('.cal').addEventListener('scroll',()=>{if(!k)k=requestAnimationFrame(()=>{k=0;calHfUpd()})},{passive:true})}
""")
rep("if(ok==='people')scrollPT();", "if(ok==='people')scrollPT();if(ok==='calendar')calNow();")
# ---------------------------------------------------------------- v8：スマホの台帳で、1画面に3〜4人見えるようにする
# 上の操作（11個）を2段にまとめ、1人分の枠を3行に詰める。出す内容は減らさない。パソコン・iPad・印刷は変えない（screen かつ 640px 以下だけ）
rep("/* v7：スマホの年間予定表。", """.pplTog,.card .cdL{display:none}
/* v8：スマホの台帳。1段目＝検索・追加、2段目＝区分・「絞り込みなど」。年度・市町村・氏名・担当者・一覧表・CSV は押すと出る */
@media screen and (max-width:640px){
.pplBar{--rw:100px;gap:6px;padding:8px 10px;margin-bottom:10px}
.pplLeft,.pplRight,.pplCtrls,.pplBar .pgA{display:contents}
.pplCtrls #q{order:1;flex:1 1 calc(100% - var(--rw) - 8px);height:40px;min-height:40px;font-size:16px}.pplCtrls #q::placeholder{font-size:13px}
.pplBar .pgA #addBtn{order:2;flex:0 0 var(--rw);height:40px;min-height:40px;padding:0 4px;font-size:0}.pplBar .pgA #addBtn::after{content:"＋ 追加";font-size:14px}
.pplBar #seg{order:3;flex:1 1 calc(100% - var(--rw) - 8px);min-width:0;height:38px;grid-template-columns:repeat(3,auto)}.pplBar #seg button{min-height:32px;height:32px;padding:0 3px}
.pplBar .pplTog{order:4;flex:0 0 var(--rw);display:inline-flex;align-items:center;justify-content:center;height:38px;min-height:38px;padding:0 2px;font-size:12px;border-radius:9px;white-space:nowrap}
.pplBar .pplTog:not(.on):hover{border-color:var(--line);background:var(--card);color:var(--ink)}.pplBar .pplTog.on,.pplCtrls #staffFlt.on{border-color:var(--pri);background:var(--priSoft);color:var(--priT)}
.pplBar #pplFy{order:5;height:38px}.pplBar #pplFy .btn{min-width:52px;height:32px;font-size:16px}
.pplFltGrp{order:6}.pplCtrls #staffFlt{order:7;flex:1 1 100%}
.pplFltGrp select,.pplCtrls #staffFlt{font-size:13px}
.pplBar .pgA #viewModeBtn,.pplBar .pgA #csvPplBtn{order:8;flex:1 1 40%;height:38px;min-height:38px;font-size:13px}
.pplBar:not(.open) #pplFy,.pplBar:not(.open) .pgA #viewModeBtn,.pplBar:not(.open) .pgA #csvPplBtn,.pplBar:not(.open) select:not(.on),.pplBar:not(.open):not(.flt) .pplFltGrp,.pplBar:not(.open)~#staffBar{display:none}
/* 1人分の枠：1行目＝名前・サービス・頻度、2行目＝市町村・年齢など、3行目＝次の予定・金額 */
#cards .grp{flex-wrap:wrap;gap:0 6px;padding:5px 10px;margin:0 0 7px}#cards .grp>span{margin-left:auto}#cards .cards+.grp{margin-top:14px}#cards .cards{gap:8px}
#cards .card{display:grid;grid-template:"nm sv tg" auto "mt mt mt" auto "ft ft ft" auto/auto minmax(0,1fr) auto;align-items:baseline;gap:2px 6px;padding:6px 10px 7px;border-radius:12px}
#cards .card>.n,#cards .card>.m{display:contents}
#cards .card>.n>span:first-child{grid-area:nm;width:calc(100% + 3px);max-width:calc(100vw - 2*max(3.5vw,14px) - 170px);margin-right:-3px;font-size:16px;line-height:1.3;word-break:keep-all;overflow-wrap:anywhere}#cards .card rt{font-size:9.5px;line-height:1.1}
#cards .card .svbs{grid-area:sv;margin:0;gap:3px}#cards .card .svb{padding:1px 7px;font-size:11px}
#cards .card .tag{grid-area:tg;padding:1px 8px;font-size:12px}#cards .card .tag .lk:empty{display:none}
#cards .card .cdM{grid-area:mt;font-size:12.5px;line-height:1.4;color:var(--sub);word-break:keep-all;overflow-wrap:anywhere}#cards .card .cdN{white-space:nowrap}#cards .card.off .cdM::after{content:"・終了"}
#cards .card>.m br,#cards .card .cdE,#cards .card dt,#cards .card dd small{display:none}
#cards .card .cdF{grid-area:ft;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:3px 5px}
#cards .card .nxt{margin:0;gap:3px 6px}#cards .card .nxt>span:not(.pillB){padding:0;background:none;gap:0;font-size:0}#cards .card .nxt>span[data-r]::after{content:attr(data-r);margin-left:3px;font-size:12px}
#cards .card dl{margin:0 0 0 auto;padding:0;border:0}#cards .card dd{font-size:13px;white-space:nowrap}
#cards .card .cdL{display:inline;margin-right:2px;font-size:11px;font-weight:600;font-style:normal;color:var(--sub)}#cards .card dd>.cdL{margin:0 -1px 0 4px}
/* 一覧表：年間予定表と同じく、名前の下に番号・市町村を小さく入れて左の列を細くする */
.pt{width:calc(var(--ptw) - 21rem + 112px)!important}.pt col.cNm{width:112px!important}
.pt thead th.pn,.pt td.pn{padding:5px 5px 5px 8px;white-space:normal}.pt .pnw{gap:4px;font-size:12.5px;line-height:1.25;word-break:keep-all}
.pt .rw{grid-template:"nm nm nm" auto "no cy k2" auto/auto minmax(0,1fr) auto;gap:2px 3px}
.pt .rw .nm{grid-area:nm;padding:0;white-space:normal;word-break:keep-all;overflow-wrap:anywhere;line-height:1.25}
.pt .rw .no{grid-area:no}.pt .rw .cy{grid-area:cy;font-size:11px;line-height:1.3;white-space:normal}.pt .rw .k2{grid-area:k2}
.pt .rw .nk{min-width:1.6em;height:1.5em;padding:0 2px;border-radius:5px;font-size:10.5px}.pt .rw .k2 .kb{font-size:9px}
.pt .rw>span:last-child,.pt .rw.hd .no{display:none}
.pt .rw.hd{grid-template:"nm nm" auto "cy k2" auto/auto 1fr;gap:3px}.pt .rw.hd .nm,.pt .rw.hd .cy,.pt .rw.hd .k2{justify-self:start}.pt .rw.hd .srtBtn{padding:2px 5px;min-height:24px;font-size:11px;gap:2px}
}
/* iPhoneの「拡大表示」など、幅が350px以下のとき */
@media screen and (max-width:350px){
.pplBar{--rw:84px}.pplCtrls #q{padding-left:8px;padding-right:6px}.pplCtrls #q::placeholder,.pplFltGrp select{font-size:12px}
.pplBar .pplTog{padding:0;font-size:11px}
.pplBar #seg button{padding:0 1px;font-size:11px;gap:2px}.pplBar #seg small{margin:0;font-size:10.5px}
}
/* v7：スマホの年間予定表。""")
# サービスの印のうち、白い字が読みにくかった3色（GHなど・生介など・居宅など）を少し濃くする（一覧表の丸印も同じ色にそろえる）
for k in ("svb", "svo"):
    for n, o, w in (("h", "#d97706", "#b45309"), ("d", "#0891b2", "#0e7490"), ("v", "#059669", "#047857")):
        rep(".%s.%s{background:%s}" % (k, n, o), ".%s.%s{background:%s}" % (k, n, w))
rep(".card .nxt span{display:inline-flex;", ".card .nxt span:not(.pillB){display:inline-flex;")
rep('<div class="seg compact" id="seg" role="tablist" aria-label="区分で切り替え"></div>\n', '<div class="seg compact" id="seg" role="tablist" aria-label="区分で切り替え"></div>\n      <button type="button" class="btn sm pplTog" id="pplTog" aria-expanded="false">絞り込みなど ▾</button>\n')
rep('id="addBtn">＋ 利用者を追加</button>', 'id="addBtn" aria-label="利用者を追加">＋ 利用者を追加</button>')
rep("「＋ 利用者を追加」から登録してください", '「＋ <span class="adL">利用者を</span>追加」から登録してください')
rep("""  const staffs=staffList();
  const hasUnassigned""", """  $('.pplBar').classList.toggle('flt',!!clrBtn&&!clrBtn.hidden);
  const staffs=staffList();
  const hasUnassigned""")
rep("  const vmb=$('#viewModeBtn');", "  $('#staffFlt').classList.toggle('on',staffFltVal!=='all');$('#pplTog').classList.toggle('on',staffFltVal!=='all'||$('.pplBar').classList.contains('flt'));\n  const vmb=$('#viewModeBtn');")
rep("<div class=\"m\">${esc([c.city,ageText(c),c.shienKubun,c.staffName?'担当:'+c.staffName:''].filter(Boolean).join('・'))}${(c.city||c.birth||c.shienKubun||c.staffName)?'<br>':''}${svBadges(c)}${c.status==='終了'?'・終了':''}</div>\n   ${(n.mon", "<div class=\"m\"><span class=\"cdM\">${[c.city,ageText(c),c.shienKubun,c.staffName?'担当:'+c.staffName:''].filter(Boolean).map((x,i,l)=>c.staffName&&i===l.length-1?`<span class=\"cdN\">${esc(x)}</span>`:esc(x)).join('・')}</span>${(c.city||c.birth||c.shienKubun||c.staffName)?'<br>':''}${svBadges(c)}${c.status==='終了'?'<span class=\"cdE\">・終了</span>':''}</div>\n   <div class=\"cdF\">${(n.mon")
rep('<dd class="num"><span style="color:var(--ok)">${yen(r.actYen)}</span> <small style="color:var(--sub);font-weight:600">／</small> ${yen(r.remYen)}</dd></dl>\n   </div>`}', '<dd class="num"><span style="color:var(--ok)"><em class="cdL">実績</em>${yen(r.actYen)}</span> <small style="color:var(--sub);font-weight:600">／</small><em class="cdL">見込</em> ${yen(r.remYen)}</dd></dl></div>\n   </div>`}')
rep("${n.mon!=null?`<span><i class=\"m\">モ</i>${lab(n.mon)}</span>`:''}${n.up!=null?`<span><i class=\"u\">更</i>${lab(n.up)}</span>`:''}", "${n.mon!=null?`<span data-r=\"${labR(n.mon)}\"><i class=\"m\">モ</i>${lab(n.mon)}</span>`:''}${n.up!=null?`<span data-r=\"${labR(n.up)}\"><i class=\"u\">更</i>${lab(n.up)}</span>`:''}")
rep("function card(r){const c=r.c", "const labR=M=>lab(M).replace(/^令和/,'R');\nfunction card(r){const c=r.c")
rep('<col style="width:${colW.nm}rem">', '<col class="cNm" style="width:${colW.nm}rem">')
rep('<table class="pt" style="width:${tblRem}rem">', '<table class="pt" style="--ptw:${tblRem}rem;width:${tblRem}rem">')
rep("$('#addBtn').addEventListener('click',()=>form(''));", """$('#addBtn').addEventListener('click',()=>form(''));
// スマホの台帳：「絞り込みなど」を押すと、年度・市町村・氏名・担当者・一覧表・CSV が出る（続けて2回押しても閉じない）
{const b=$('#pplTog');let t=0;b.addEventListener('click',()=>{const n=Date.now();if(n-t<450)return;t=n;const o=$('.pplBar').classList.toggle('open');b.setAttribute('aria-expanded',String(o));b.textContent=o?'閉じる ▴':'絞り込みなど ▾'})}""")
# ---------------------------------------------------------------- v9：iPhone・iPad で、入力欄を押したときに画面が勝手に拡大されるのを止める
# iOS は字が16px未満の欄を押すと拡大する。最大倍率を1にすると止まり、Safari では指で広げる拡大はそのまま使える。
# Android では指の拡大まで止まるので、iPhone・iPad（iPadは「MacIntel」と名乗る）だけに入れる
VP = '<meta name="viewport" content="width=device-width,initial-scale=1">'
rep(VP, VP + """
<script>if(/iPhone|iPad|iPod/.test(navigator.userAgent)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1))document.querySelector('meta[name=viewport]').content+=',maximum-scale=1'</script>""")
# ---------------------------------------------------------------- v10：見た目の整理（画面だけ。印刷の指定は変えない）
# 絵文字のアイコンを線のアイコンにそろえ、枠ごとの色の帯・グラデーション・濃い影を減らし、薄茶の地を明るくする
ICONS = {
    'home': 'M4 20h16M7 16v-5M12 16V6M17 16v-8',
    'check': 'M20 11v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h9M9 11l3 3 8-9',
    'users': 'M2.5 20v-1.5a4.5 4.5 0 0 1 4.5-4.5h4a4.5 4.5 0 0 1 4.5 4.5V20M9 10.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7M16.5 3.8a3.5 3.5 0 0 1 0 6.4M18.5 14.3a4.5 4.5 0 0 1 3 4.2V20',
    'user': 'M5 20.5v-1.5a5 5 0 0 1 5-5h4a5 5 0 0 1 5 5v1.5M12 10.5a3.75 3.75 0 1 0 0-7.5 3.75 3.75 0 0 0 0 7.5',
    'cal': 'M5 5h14a1.5 1.5 0 0 1 1.5 1.5v12A1.5 1.5 0 0 1 19 20H5a1.5 1.5 0 0 1-1.5-1.5v-12A1.5 1.5 0 0 1 5 5M8 3v4M16 3v4M3.5 10h17',
    'doc': 'M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8zM14 3v5h5M8.5 13h7M8.5 16.5h5',
    'pen': 'M4 20l1-4.5L16.5 4a2.1 2.1 0 0 1 3 3L8.5 19zM14.5 6l3.5 3.5',
    'bulb': 'M9 17.5h6M10 21h4M8.5 14.5a6 6 0 1 1 7 0c-.6.5-.8 1.2-.8 2v1H9.3v-1c0-.8-.2-1.5-.8-2',
    'set': 'M4 7h9M17 7h3M4 17h3M11 17h9M15 9.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5M9 19.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5',
    'save': 'M5 4h11l4 4v11a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1M8 4v5h7V4M8 20v-6h8v6',
    'open': 'M3.5 18V6.5A1.5 1.5 0 0 1 5 5h4l2 2.5h6.5A1.5 1.5 0 0 1 19 9v1.5M3.5 18l2.6-6.5a1.5 1.5 0 0 1 1.4-1H20a1 1 0 0 1 .9 1.3L18.7 18a1.5 1.5 0 0 1-1.4 1H4.5a1 1 0 0 1-1-1',
    'dl': 'M12 4v11M7.5 11l4.5 4.5 4.5-4.5M4.5 19.5h15',
    'print': 'M7 9V4h10v5M7 17H5a1.5 1.5 0 0 1-1.5-1.5v-5A1.5 1.5 0 0 1 5 9h14a1.5 1.5 0 0 1 1.5 1.5v5A1.5 1.5 0 0 1 19 17h-2M7 14h10v6H7z',
    'law': 'M12 4v16M8 20h8M5 7h14M5 7l-2.5 6.5a2.7 2.7 0 0 0 5 0zM19 7l-2.5 6.5a2.7 2.7 0 0 0 5 0z',
    'moon': 'M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5',
    'sun': 'M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4',
    'warn': 'M12 4L2.8 19.5h18.4zM12 10v4.5M12 17v.1',
    'clock': 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18M12 7.5V12l3 2',
    'yen': 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18M8.5 7.5l3.5 5 3.5-5M12 12.5V17M9 12.8h6M9 15h6',
    'wallet': 'M4 7.5V18a1.5 1.5 0 0 0 1.5 1.5h13A1.5 1.5 0 0 0 20 18V9a1.5 1.5 0 0 0-1.5-1.5H5.5A1.5 1.5 0 0 1 4 6a1.5 1.5 0 0 1 1.5-1.5H17M16 13.5v.1',
    'case': 'M5 8h14a1.5 1.5 0 0 1 1.5 1.5v8A1.5 1.5 0 0 1 19 19H5a1.5 1.5 0 0 1-1.5-1.5v-8A1.5 1.5 0 0 1 5 8M9 8V5.5h6V8M3.5 13h17',
    'files': 'M4 5h5l1.5 2H20v12H4zM4 11h16',
    'calc': 'M6 3h12a1 1 0 0 1 1 1v16a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1M8.5 7h7M8.5 12v.1M12 12v.1M15.5 12v.1M8.5 16v.1M12 16v.1M15.5 16v.1',
    'bldg': 'M5 21V4.5A1.5 1.5 0 0 1 6.5 3h7A1.5 1.5 0 0 1 15 4.5V21M15 10h3.5A1.5 1.5 0 0 1 20 11.5V21M3 21h18M8.5 7.5h3M8.5 11.5h3M8.5 15.5h3',
    'bank': 'M3.5 9.5L12 4l8.5 5.5zM6 9.5V17M10 9.5V17M14 9.5V17M18 9.5V17M3.5 20.5h17M5 17h14',
    'house': 'M3.5 11.5L12 4l8.5 7.5M6 9.5V20h12V9.5M10 20v-5.5h4V20',
    'heart': 'M12 20s-8-4.7-8-10.5A4.5 4.5 0 0 1 12 7a4.5 4.5 0 0 1 8 2.5C20 15.3 12 20 12 20',
    'link': 'M10 14a4 4 0 0 0 5.7 0l3-3A4 4 0 0 0 13 5.3l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1',
    'pal': 'M12 21a9 9 0 1 1 9-9c0 2-1.5 3-3 3h-2a2 2 0 0 0-1.5 3.3c.8 1 .3 2.7-2.5 2.7M8 10.5v.1M12 7.5v.1M16 10.5v.1',
    'card': 'M4.5 5h15A1.5 1.5 0 0 1 21 6.5v11a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 17.5v-11A1.5 1.5 0 0 1 4.5 5M8.5 12a2 2 0 1 0 0-4 2 2 0 0 0 0 4M5.8 16c.5-2 4.9-2 5.4 0M14 9.5h4M14 13.5h4',
    'grid': 'M4.5 4.5h15v15h-15zM4.5 9.5h15M4.5 14.5h15M10 4.5v15',
    'flask': 'M9 3.5h6M10 3.5V10L4.8 18.5A1.5 1.5 0 0 0 6 20.5h12a1.5 1.5 0 0 0 1.2-2L14 10V3.5M7.5 14.5h9',
    'shield': 'M12 3.5l7.5 2.5v5.5c0 4.5-3 7.5-7.5 9.5-4.5-2-7.5-5-7.5-9.5V6zM9 12l2.2 2.2L15 10.5',
}
def ic(n):
    assert n in ICONS, n
    return f'<svg class=ic aria-hidden=true><use href=#i-{n}></use></svg>'

EMO = {'📊': 'home', '✅': 'check', '👥': 'users', '📅': 'cal', '📝': 'doc', '💡': 'bulb', '⚙': 'set', '🕒': 'clock', '💾': 'save', '📂': 'open',
       '📥': 'dl', '🖨': 'print', '⚖': 'law', '◐': 'moon', '💴': 'yen', '👤': 'user', '🔗': 'link', '🎨': 'pal', '⚠': 'warn', '🧪': 'flask', '💰': 'yen',
       '✏': 'pen', '👛': 'wallet', '🏢': 'bldg', '🧮': 'calc', '🤝': 'users', '📄': 'doc', '📁': 'save', '🛡': 'shield', '🏥': 'heart', '🏛': 'bank',
       '🏤': 'house', '🗂': 'files', '💼': 'case', '🪪': 'card'}
_e = '|'.join(EMO)
# タグのすぐ後ろの絵文字だけを替える（お知らせの文や、属性の中の文字には触らない）
head, _n = re.subn(rf'(?<=>)({_e})\uFE0F?', lambda m: ic(EMO[m[1]]), head)
assert _n > 60, _n
# 文字として組み立てている所（row・card・col・h の引数）
head, _n = re.subn(rf"(\b(?:card|col|h)\('|\brow\('[pkiod]',')({_e})\uFE0F?", lambda m: m[1] + ic(EMO[m[2]]), head)
assert _n == 18, _n
rep("${h.type==='save'?'💾 保存':'📂 読込'}", "${h.type==='save'?'" + ic('save') + " 保存':'" + ic('open') + " 読込'}")
rep("${h.type==='save'?'💾':'📂'}", "${h.type==='save'?'" + ic('save') + "':'" + ic('open') + "'}")
rep("$('#thmBtn').textContent=isDark?'☀':'☾'", "$('#thmBtn').innerHTML=isDark?'" + ic('sun') + "':'" + ic('moon') + "'")
rep("pill.textContent='⚠ 未バックアップ'", "pill.innerHTML='" + ic('warn') + " 未バックアップ'")
rep("vmb.textContent=useTable?'🪪 カード表示':'▦ 一覧表'", "vmb.innerHTML=useTable?'" + ic('card') + " カード表示':'" + ic('grid') + " 一覧表'")
rep("'🔗 台帳・進捗と双方向連動'", "'台帳・進捗と双方向連動'")
rep(ic('link') + " 台帳・進捗と双方向連動", "台帳・進捗と双方向連動")
for e in ('🟢 ', '🔵 ', '🔴 '):
    rep("'" + e, "'")
rep("'🟡 ", "'", 2)
head = re.sub(r"(badge:')[🚨🔥⚖💡✅]\uFE0F? ", r"\1", head)
head = re.sub(r"(?<=[ :'])🎉 (?=全件請求OK)", '', head)

# 「様式」の中にも、同じ明るい色を渡す
for o, n in (("bg:'#f2ebe1',card:'#fdfaf5',sunk:'#f6f0e6',line:'#d8cab7'", "bg:'#f7f3ec',card:'#fffefc',sunk:'#faf7f1',line:'#e3d9ca'"),
             ("bg:'#f1ece2',card:'#fcfaf5',sunk:'#f4efe5',line:'#d4c9b7'", "bg:'#f5f3ec',card:'#fefefb',sunk:'#f9f7f1',line:'#dcd6c7'"),
             ("bg:'#f4ece6',card:'#fdf9f6',sunk:'#f6efea',line:'#dacbc2'", "bg:'#f9f4f1',card:'#fffefd',sunk:'#fbf7f5',line:'#e6dad4'"),
             ("bg:'#f0e7da',card:'#fdf9f3',sunk:'#f5ede0',line:'#d2c0a8'", "bg:'#f6f0e6',card:'#fffdf9',sunk:'#faf5ec',line:'#dfd1bd'")):
    rep(o, n)
# 文の中でボタンを指している所
for e in ('✏️ ', '💾 ', '📂 '):
    head = head.replace('「' + e, '「')
# 「様式」を開いたままページを読み込み直すと、中身のデータを読み終わる前に始めてしまい、空のままになっていた
rep("  if(!fr||formsLoaded)return;\n  formsLoaded=true;", "  if(!fr||formsLoaded)return;\n  if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',ensureFormsLoaded,{once:true});return}\n  formsLoaded=true;")
SYM = ''.join(f'<symbol id="i-{k}" viewBox="0 0 24 24"><path d="{v}"/></symbol>' for k, v in ICONS.items())
V10 = """<svg width="0" height="0" style="position:absolute" aria-hidden="true">""" + SYM + """</svg>
<style>
.ic{width:1.2em;height:1.2em;flex:none;display:inline-block;vertical-align:-.24em;fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}
@media screen{
/* 色：薄茶のあたたかさは残し、地と枠を明るくして、白い枠を浮き立たせる */
:root{--bg:light-dark(#f7f3ec,#0b1120);--card:light-dark(#fffefc,#172033);--plane:light-dark(#efe8dd,#22304a);--line:light-dark(#e3d9ca,#2e3f5c);--hdrGrad:linear-gradient(100deg,#12386f,#1b56b8);--r:14px;
 --sh:light-dark(0 1px 2px rgb(74 52 30/.05),0 1px 2px rgb(0 0 0/.3));--sh2:light-dark(0 6px 20px rgb(74 52 30/.1),0 6px 20px rgb(0 0 0/.4))}
:root[data-palette=emerald]{--bg:light-dark(#f5f3ec,#0a1814);--card:light-dark(#fefefb,#13241f);--plane:light-dark(#eae7db,#182f28);--line:light-dark(#dcd6c7,#27463c);--hdrGrad:linear-gradient(100deg,#064a39,#0a6a4f)}
:root[data-palette=sakura]{--bg:light-dark(#f9f4f1,#170d16);--card:light-dark(#fffefd,#231522);--plane:light-dark(#f1e8e3,#2d1b2c);--line:light-dark(#e6dad4,#432841);--hdrGrad:linear-gradient(100deg,#7d1640,#b01d5f)}
:root[data-palette=mocha]{--bg:light-dark(#f6f0e6,#16110d);--card:light-dark(#fffdf9,#231b15);--plane:light-dark(#ede2d2,#31261d);--line:light-dark(#dfd1bd,#46372b);--hdrGrad:linear-gradient(100deg,#4a301d,#74502f)}
/* 上部 */
.topWrap{box-shadow:0 1px 0 var(--line),0 4px 14px rgb(15 23 42/.05)}
.top .logo,.top select,.thmBtn,.lawBtn,.navBack{backdrop-filter:none}
.top .logo{background:rgb(255 255 255/.14);box-shadow:none}
.top select,.thmBtn,.lawBtn,.navBack{border-color:rgb(255 255 255/.24);background-color:rgb(255 255 255/.1)}
.navBack .nbI{box-shadow:none}
.topNav{background:var(--card);border-bottom:0}
.nvI{display:inline-flex}.nvI .ic{width:18px;height:18px}
.topNav>a{padding:8px 12px;border-radius:9px;font-weight:700}
.topNav>a.on{box-shadow:none}
.bkBtn.save{background:#01785a;box-shadow:none}.bkBtn.save:hover{box-shadow:none}
.bkBtn.load{background:var(--card);border-color:var(--line)}
/* 下のメニュー（スマホ） */
.nav{background:var(--card);backdrop-filter:none;box-shadow:0 -2px 10px rgb(15 23 42/.05)}
.nav a{font-weight:700}.nav a b{display:block;line-height:0;margin:0 0 5px}.nav a b .ic{width:22px;height:22px;stroke-width:1.8}
.nav a.on{box-shadow:none}
/* 枠：左や上の太い色の帯をやめ、細い線だけにする。種類は、もとからある印で分かる */
.pageGuide{border-left:0;border:0;background:none;box-shadow:none;padding:0 2px;margin-bottom:14px}
.pageGuide .pgT>span{color:var(--priT);display:inline-flex}.pageGuide .pgT>span .ic{width:20px;height:20px}
.kpi::before{display:none}.kpi{border-radius:var(--r)}.kpi.main{box-shadow:none}
.opCard{border-top:1px solid var(--line);border-radius:var(--r)}
.lawBox,.homeFormsBar{border-left:1px solid var(--line)}
.wkCard{border-width:1px;border-radius:var(--r)}.wkCard:not(.done){border-color:var(--line)}
.card,.capCard,.advCard{border-left:1px solid var(--line);border-radius:var(--r)}
.panel,.palSet,.txPL,.txCard,.txHero{border-radius:var(--r)}
.grp.ga,.grp.gc{border:0;background:none;box-shadow:none;padding-inline:4px}
button.li,.li{border-radius:0!important}
.opCard.c-now,.opCard.c-up,.opCard.c-law{border-top-color:var(--line)}
.card.ka,.card.kc,.advCard.t-rev,.advCard.t-warn,.advCard.t-opt,.advCard.t-law{border-left-color:var(--line)}
/* ボタン：影とグラデーションをやめて平らにする */
.btn{border-width:1px;box-shadow:none}
.btn.pri,.btn.pri:hover{background:var(--pri);box-shadow:none}
.kb,.dot,.svb,.svo{box-shadow:none}
.kb.a,.pt .nk.a,.cal .rw .nk.a{background:#c05504}.kb.c,.pt .nk.c,.cal .rw .nk.c{background:#7c3aed}.kb.t{background:#0f766e}
.dot.m{background:#057bb9}.dot.u{background:#d5193f}.dot.n{background:#01855d}
.advCard.t-rev .ab{background:#01785a}.advCard.t-warn .ab{background:#d0153f}.advCard.t-opt .ab{background:#2563eb}.advCard.t-law .ab{background:#7c3aed}
.stp{background:var(--card);border-width:1px}.stp.p{background:var(--priSoft)}.stp.on{background:var(--pri);box-shadow:none}.stp.ok.on{background:#01785a;box-shadow:none}
.wkProg{height:10px}.wkProg i{background:#01855d}
.sec::before{display:none}.sec>.ic{color:var(--priT)}
.card .tag .lk:empty{display:none}
.toast{box-shadow:0 6px 18px rgb(0 0 0/.2);background:light-dark(#2b2118,#e8eef7);color:light-dark(#fff,#111827)}
/* 年度・月の見出し：濃いだいだい色をやめ、前後のボタンを真ん中に寄せる */
.fyb b,.fyb b.cur,.pplBar .fyb b.cur{background:none;border-color:transparent;color:var(--ink);box-shadow:none}
.sxy.tfy .sxt{background:var(--pri)}
@media(min-width:641px){#swp>.fyb,#wkMonthBar,#v-advice .fyb{justify-content:center;gap:14px}}
.cal thead th.now,.ct th.now{background:var(--pri)!important}.bar.now>b{background:var(--pri)}
.bar.now{background:var(--priSoft)!important;box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--pri) 38%,transparent)}
.bar.tot{background:var(--plane);border-top:1.5px solid var(--line)}
/* 月別の棒：細くして、数字を読みやすく */
.bar .t{height:10px}.bar .s{background:none}.bar:not(.hd):not(.tot):not(.now):nth-child(even){background:none}
.bar[data-mm]:not(.now){border-radius:0}.bar[data-mm]:not(.now)+.bar[data-mm]:not(.now){box-shadow:0 -1px 0 color-mix(in srgb,var(--line) 70%,transparent)}
.bar.hd{background:none}.ct thead th{background:var(--plane)}
/* 受入試算・税金 */
.moC.nw{background:var(--priSoft)!important;border-color:var(--pri)!important;box-shadow:none!important}
.advHero.lv-ok{background:#0d5a47}.advHero.lv-good{background:#2a4aa8}.advHero.lv-warn{background:#924b06}.advHero.lv-over{background:#9f1239}
.gaugeFill{box-shadow:none}.txHero{background:#1d3f4b}
.txPL,.txCard{border-width:1px}.txPL{border-color:var(--line)}.txTop+.txCards,.txTop~.txCards{margin-top:12px}
.txIc{width:42px;height:42px;border-radius:12px;display:grid;place-items:center;background:color-mix(in srgb,var(--tc,var(--pri)) 11%,var(--card));color:light-dark(color-mix(in oklab,var(--tc,var(--pri)) 80%,#000),color-mix(in oklab,var(--tc,var(--pri)) 60%,#fff))}.txIc .ic{width:24px;height:24px;vertical-align:0}
}
</style>
<nav class="nav" id="nav">"""
rep('<nav class="nav" id="nav">', V10)
# ---------------------------------------------------------------- v11：「様式」の中も同じ見た目にそろえる（作る書類の見た目は変えない）
ICONS11 = {k: ICONS[k] for k in ('dl', 'open', 'law')}
ICONS11['up'] = 'M12 15V4M7.5 8.5 12 4l4.5 4.5M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3'
ICONS11['paste'] = 'M9 4H6a1 1 0 0 0-1 1v15a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V5a1 1 0 0 0-1-1h-3M9 3h6v4H9zM9 12h6M9 16h4'
def ic11(n):
    assert n in ICONS11, n
    return f'<svg class="ic" aria-hidden="true"><use href="#i-{n}"></use></svg>'
for e, n, k in (('⬇', 'dl', 14), ('⬆', 'up', 1), ('📥', 'open', 1), ('📋', 'paste', 1)):
    assert core.count('>' + e + ' ') == k, (e, core.count('>' + e + ' '))
    core = core.replace('>' + e + ' ', '>' + ic11(n) + ' ')
assert CORE_LDG.count('>⚖ ') == 1
CORE_LDG = CORE_LDG.replace('>⚖ ', '>' + ic11('law') + ' ')
crep('>👤 <span id="caseName">', '><span id="caseName">')
crep('>🔗 台帳連動<', '>台帳連動<')
# 「作成中…」などから元の表示へ戻すとき、アイコンも一緒に戻す
for o, n, k in (("const lb = btn ? btn.textContent : ''", "const lb = btn ? btn.innerHTML : ''", 3), ("const lb = btn.textContent;", "const lb = btn.innerHTML;", 1),
                ("btn.textContent = lb;", "btn.innerHTML = lb;", 4), ("const lb = b.textContent;", "const lb = b.innerHTML;", 1),
                ("const b = $('htDlPdf'), lb = b.textContent;", "const b = $('htDlPdf'), lb = b.innerHTML;", 1), ("b.textContent = lb;", "b.innerHTML = lb;", 2)):
    assert core.count(o) == k, (o, core.count(o))
    core = core.replace(o, n)
# スマホでは目次が横に流れるので、今いる所が見えるように寄せる
crep("""    if (on) btn.setAttribute('aria-current', 'true'); else btn.removeAttribute('aria-current');
  });
""", """    if (on) btn.setAttribute('aria-current', 'true'); else btn.removeAttribute('aria-current');
  });
  const mj = nav.querySelector('.mjump'), mo = mj && mj.querySelector('.on');
  if (mo && mj.dataset.at !== secId && mj.scrollWidth > mj.clientWidth + 2) { mj.dataset.at = secId; mj.scrollLeft += mo.getBoundingClientRect().left - mj.getBoundingClientRect().left - (mj.clientWidth - mo.offsetWidth) / 2; }
""")
V11 = '<svg width="0" height="0" style="position:absolute" aria-hidden="true">' + ''.join(f'<symbol id="i-{k}" viewBox="0 0 24 24"><path d="{v}"/></symbol>' for k, v in ICONS11.items()) + """</svg>
<style>
.ic{width:1.2em;height:1.2em;flex:none;display:inline-block;vertical-align:-.24em;fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}
:root.in-main{--plan:var(--accent);--plan-soft:var(--accent-soft)}
/* 外側の枠をなくした分、カードを外の枠の幅にそろえる */
:root.in-main .wrap{padding-left:3px;padding-right:3px}
:root.in-main main{padding-block:3px 92px;gap:12px}
.savebar{left:3px;right:3px;border:1px solid var(--line);border-radius:14px}
:root.in-main .savebar .wrap{padding-inline:16px}
.savebar.unsaved{border-color:color-mix(in srgb,var(--warn) 55%,var(--line))}
.mnav-sticky{border:1px solid var(--line);border-radius:14px;box-shadow:0 4px 12px -8px rgb(40 30 20/.35)}
.modal{background:rgb(20 24 34/.45)}
/* 大見出し：帯をやめて、外側の見出しと同じ形に */
.msec-hd{background:none;border-left:0;border-radius:0;padding:12px 2px 0}
.msec-hd h2{font-size:17px;color:var(--ink);white-space:nowrap}
.msec-hd .mstep,.msec-hd button.mstep{background:var(--accent-soft);color:var(--accent);font-size:12px}
.msec-hd small{font-weight:500}
/* ボタン：塗りつぶすのは、いちばん使う1つだけ */
.btn.plan,.tplk .btn.primary,.sub-card .btn.primary.small{background:var(--card);border-color:color-mix(in srgb,var(--accent) 45%,var(--line));color:var(--accent)}
.to .chip{border-radius:99px}
.to .chip:hover{background:var(--accent);color:var(--accent-ink)}
.meter{height:7px;border:0;background:color-mix(in srgb,var(--line) 60%,var(--card))}
.no{height:2.2em;border-radius:99px;min-width:2.6em}
/* 記載例：空のときは欄の中に出ているので、書き始めてから下に出す */
.f .ex{order:1;border-left:0;background:none;padding:0 2px}
.f:has(>textarea:placeholder-shown)>.ex{display:none}
.linkbtn{text-align:left}
.fields{grid-template-columns:repeat(auto-fill,minmax(240px,1fr))}
@media (max-width:640px){
  .card{padding:14px 12px}
  .msec-hd{flex-wrap:wrap;gap:2px 10px}
  .msec-hd small{flex-basis:100%}
  .mjump{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;margin-inline:-12px;padding-inline:12px}
  .mjump::-webkit-scrollbar{display:none}
  .mjump button{flex:none;padding:6px 12px}
  .tbl td{word-break:keep-all;overflow-wrap:break-word}
  .tbl th:nth-child(2){white-space:nowrap}
  .tplk .tpl-acts .btn{padding-inline:2px;gap:3px;font-size:12px}
  .hb-item,.hb-item .sels{flex-wrap:wrap;min-width:0;max-width:100%}
  .sheet>footer{display:grid;grid-template-columns:1fr 1fr}
  .sheet>footer>*{grid-column:1/-1;min-width:0}
  .sheet>footer>.btn:not(.primary){grid-column:auto;padding-inline:4px;font-size:13px}
  .form-row .acts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}
  .form-row .acts .btn{padding-inline:4px;min-height:34px}
}
</style>
"""
crep('\n<header class="top">\n', '\n' + V11 + '<header class="top">\n')
rep('<nav class="nav" id="nav">', """<style>
@media screen{
.frmFrameWrap{border:0;border-radius:14px;background:none;box-shadow:none;width:auto;margin-inline:-3px}
.frmQuick{gap:0;padding:3px;border-radius:12px;background:var(--plane);border:1px solid var(--line)}
.frmQuick button,.frmQuick button:hover{border:0;border-radius:9px;background:none;color:var(--sub);min-height:32px;padding:0 8px}
.frmQuick button:hover{color:var(--priT)}
.frmQuick button.on,.frmQuick button.on:hover{background:var(--card);color:var(--priT);box-shadow:0 1px 2px rgb(40 30 20/.14)}
}
@media screen and (max-width:720px){
.frmLbl,.frmSyncPill{display:none}
.frmLeft{display:grid;grid-template-columns:1fr 1fr;width:100%}
.frmSel{grid-column:1/-1;width:100%;max-width:none;min-height:42px}
.frmRight,.frmQuick{width:100%}
.frmQuick{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}
.frmQuick button,.frmQuick button:hover{min-height:36px;padding:0 2px;font-size:12.5px}
}
</style>
<nav class="nav" id="nav">""")

# ---------------------------------------------------------------- v12：「利用者を編集」からも様式へ移れるようにする（詳細と同じ欄）
_m = re.search(r'\n  <div class="detForms">.*?data-ftab="shuketsu">終結</button></div></div>\n', head, re.S)
assert _m and _m[0].count('\n') == 2, _m
head = head.replace(_m[0], '\n  ${formsLinks(id)}\n')
rep('function form(id){\n', 'const formsLinks=id=>`' + _m[0].strip() + '`;\nfunction form(id){\n')
rep("""<p class="note w" id="fmsg"></p></form>\n""", """<p class="note w" id="fmsg"></p></form>${id?formsLinks(id):''}\n""")
rep('.detFormsHd{display:flex;align-items:center;', '.detFormsHd span+span{white-space:nowrap;margin-left:auto}\n.detFormsHd{display:flex;flex-wrap:wrap;align-items:center;')
# 編集の途中なら、変更を保存するか先に聞く（詳細からは今までどおり、すぐ移る）
rep("if(a==='forms'){openFormsFor(id,b.dataset.ftab||'ichiran','');return}", "if(a==='forms'){const t=b.dataset.ftab||'ichiran';leave(()=>openFormsFor(id,t,''));return}")

# ---------------------------------------------------------------- v13：使う人の一日（朝の確認・訪問のあと・月初の請求・はじめて使う日）に沿った見直し
# 1) 開いただけの空の記録を「実施済」に数えない。書き始めたら（その回のどれかの欄を入れたら）普通の記録になる
crep("""  function openMonth(ym) {
    const a = arr('mons'); let i = a.findIndex(r => r && ymOf(r.date) === ym);
    if (i < 0) {
      const rec = { date: ym === ymOf(todayISO()) ? todayISO() : `${ym}-01`, method: '居宅を訪問して面接' };
      i = a.findIndex(r => r && s(r.date) > rec.date); if (i < 0) i = a.length;
      a.splice(i, 0, rec); touch();
    }
    showRec(i);
  }""", """  // keep＝「記録を足す」で作った回。それ以外（開いただけ）の回には auto を付け、書き始めるまで実施済に数えない
  function openMonth(ym, keep) {
    const a = arr('mons'), day = ym === ymOf(todayISO()) ? todayISO() : `${ym}-01`;
    for (let j = a.length - 1; j >= 0; j--) if (a[j] && a[j].auto && ymOf(a[j].date) !== ym) a.splice(j, 1);
    let i = a.findIndex(r => r && ymOf(r.date) === ym);
    if (i >= 0 && a[i].auto) { a[i].date = day; if (keep) { delete a[i].auto; touch(); } }
    if (i < 0) {
      const rec = { date: day, method: '居宅を訪問して面接' };
      if (!keep) rec.auto = true;
      i = a.findIndex(r => r && s(r.date) > rec.date); if (i < 0) i = a.length;
      a.splice(i, 0, rec);
      if (keep) touch(); else if (!unsaved) takeSnap();
    }
    showRec(i);
  }""")
crep("if (nx) { openMonth(nx.ym); return; }", "if (nx) { openMonth(nx.ym, true); return; }")
crep("nowYm = ymOf(todayISO()), recs = (d.mons || []).filter(r => r && r.date);\n    const out = [];", "nowYm = ymOf(todayISO()), recs = (d.mons || []).filter(r => r && r.date && !r.auto);\n    const out = [];")
crep("const ym = r && ymOf(r.date); if (ym && !map[ym]) map[ym] = 'extra';", "const ym = r && !r.auto && ymOf(r.date); if (ym && !map[ym]) map[ym] = 'extra';")
crep("late = sch.filter(x => x.st === 'late'), recs = (d.mons || []).filter(r => r && r.date), notVisit", "late = sch.filter(x => x.st === 'late'), recs = (d.mons || []).filter(r => r && r.date && !r.auto), notVisit")
crep("recs = (d.mons || []).filter(r => r && r.date).sort(", "recs = (d.mons || []).filter(r => r && r.date && !r.auto).sort(")
crep("""</summary><div class="body">
        ${fields(F.date(b + '.date', '実施日')""", """</summary><div class="body">
        ${r.auto ? `<p class="note" id="monauto-${i}">まだ書いていない回です。どれか1つでも入力すると「実施済」になります。</p>` : ''}
        ${fields(F.date(b + '.date', '実施日')""")
crep("""    const k = e.target.dataset && e.target.dataset.k || '';
    if (/^mons\\.\\d+\\.(chg|method)|""", """    const k = e.target.dataset && e.target.dataset.k || '';
    const am = k.match(/^mons\\.(\\d+)\\./), ar = am && (D().mons || [])[am[1]];
    if (ar && ar.auto) { delete ar.auto; const n = document.getElementById('monauto-' + am[1]); if (n) n.remove(); }
    if (/^mons\\.\\d+\\.(chg|method)|""")

# 2) 台帳から開いたとき、目当ての場所で止まるようにする（あとから台帳の欄が読み込まれて伸びても、ずれない）
crep("""    const top = document.querySelector('header.top'), off = (top ? top.getBoundingClientRect().height : 0) + 8;   // 上に止まっている見出しの下に出す
    window.scrollTo({ top: Math.max(0, el.getBoundingClientRect().top + window.scrollY - off), behavior: 'smooth' });""",
"""    if (navHold) { navHold.id = 'monrec-' + i; navFix(); return; }
    window.scrollTo({ top: Math.max(0, el.getBoundingClientRect().top + window.scrollY - navOff()), behavior: 'smooth' });""")
crep("""function scrollToMasterSec(sec) {
  if (!sec) return;""", """// 台帳から開いた直後は、自分で画面を動かすまで目当ての場所を保つ
var navHold = null;
function navOff() {   // 上に止まっている見出しと「入力中」の帯の高さ
  const h = document.querySelector('header.top'), n = document.getElementById('mNavSticky'), st = el => el && getComputedStyle(el).position === 'sticky' ? el.offsetHeight : 0;
  return st(h) + st(n) + 12;
}
function navFix() {
  if (!navHold) return;
  if (Date.now() > navHold.until) { navHold = null; return; }
  const el = document.getElementById(navHold.id); if (!el) return;
  window.scrollTo({ top: Math.max(0, el.getBoundingClientRect().top + window.scrollY - navOff()), behavior: 'instant' });
  updateMasterLoc();
}
function navStart(id) { navHold = { id, until: Date.now() + 5000 }; navFix(); requestAnimationFrame(navFix); }
['wheel', 'touchstart', 'pointerdown', 'keydown'].forEach(t => window.addEventListener(t, () => { navHold = null; }, { passive: true, capture: true }));
if (window.ResizeObserver) new ResizeObserver(() => navFix()).observe(document.getElementById('main'));
function scrollToMasterSec(sec) {
  if (!sec) return;""")
crep("    if (targetSec) scrollToMasterSec(targetSec);\n", "    if (targetSec) navStart('msec-' + targetSec);\n")
crep("      if (targetSec) scrollToMasterSec(targetSec); else window.scrollTo({ top: 0 });", "      if (targetSec) navStart('msec-' + targetSec); else { navHold = null; window.scrollTo({ top: 0 }); }")

# 3) 月次進捗：文字を押すと開く・丸を押すと済。②計画案と③担当者会議を別々に数える（③は 2.5）
rep("mons=Array.isArray(d.mons)?d.mons.filter(r=>r&&r.date):[];", "mons=Array.isArray(d.mons)?d.mons.filter(r=>r&&r.date&&!r.auto):[];")
rep("return{hasData:!!c,monCount:mons.length,monYms,", "return{hasData:!!c,monCount:mons.length,monYms,monFull:new Set(mons.filter(monHas).map(r=>String(r.date).slice(0,7))),")
rep("function formsRecSummary(cid){", """// 日付と方法のほかに、何か書いてあるモニタリング記録か
const monHas=r=>Object.entries(r||{}).some(([k,v])=>!['date','method','auto'].includes(k)&&(v&&typeof v==='object'?Object.values(v).some(g=>g&&(typeof g==='object'?Object.values(g).some(Boolean):true)):!!v));
function formsRecSummary(cid){""")
rep("c.data.mons.filter(r=>r&&r.date).length:0),0);", "c.data.mons.filter(r=>r&&r.date&&!r.auto).length:0),0);")
rep("""${hasThisMon?'<span class="wkFrmBadge">✓ 今月モニタ記録済</span>':''}""", """${fs.monFull&&fs.monFull.has(wkYm)?'<span class="wkFrmBadge">✓ 今月モニタ記録済</span>':hasThisMon?'<span class="wkFrmBadge wait">今月の記録は日付だけ</span>':''}""")
rep("if(!rec||!rec.date)return;", "if(!rec||!rec.date||rec.auto)return;")
rep("const targetSt=hasDetail?3:2;", "const targetSt=hasDetail?3:monHas(rec)?2:1;")
rep("          if(p.st<2)p.st=2;\n", "          const kt=/[◎計]/.test(mark(cl,mIdx)||'')?2.5:2;if(p.st<kt)p.st=kt;\n")
rep("{st:2,lbl:'③ 担当者会議',tab:'kaigi'", "{st:2.5,lbl:'③ 担当者会議',tab:'kaigi'")
rep("${sd.map(s=>{\n        if(s.bill){", "${sd.map((s,si)=>{\n        if(s.bill){")
_a = head.index('        return`<button type="button" class="stp${cls}" data-wst="${s.st}"')
_b = head.index('\n', _a)
head = head[:_a] + """        const pv=si?sd[si-1].st:0,nm=s.lbl.replace(/^\\S+\\s/,'');
        return`<div class="stp${cls}" data-wst="${s.st}" data-wjump="${s.tab}"${s.wym?` data-wym="${s.wym}"`:''}><button type="button" class="stpChk" data-wst-only="${s.st}" data-wprev="${pv}" aria-pressed="${reached}" aria-label="${esc(nm)}を${reached?'まだに戻す':'済にする'}" title="${reached?'まだに戻す':'済にする'}"><span>${reached?'✓':''}</span></button><button type="button" class="stpLbl" title="${esc(s.tip)}"><i>${s.lbl.replace(" ","&nbsp;").replace("・","・</i><wbr><i>")}</i></button></div>`;""" + head[_b:]
rep("""    const p=ensureProg(wkM,cid),st=+stOnly.dataset.wstOnly;
    p.st=(p.st>=st)?Math.max(0,st-1):st;
    commit();""", """    const st=+stOnly.dataset.wstOnly;
    if(getProg(wkM,cid).st>=4){toast('請求済です。変えるときは、先に「請求済」を押して戻してください');return}
    const p=ensureProg(wkM,cid);
    p.st=(p.st>=st)?+stOnly.dataset.wprev:st;
    commit();""")
rep("""    const p=ensureProg(wkM,cid),idx=+stBtn.dataset.wst;
    if(idx===4){
""", """    const idx=+stBtn.dataset.wst;
    if(idx===4){
      const p=ensureProg(wkM,cid);
""")
rep("      if((p.st||0)<idx){p.st=idx;commit();}\n", "")
rep("kTxt,stName[p.st||0],", "kTxt,p.st===2.5?'書類・会議済':p.st===2&&/[◎計]/.test(k||'')?'計画案済（会議まだ）':stName[p.st||0],")
rep('  <div class="wkList" id="wkList"></div>', '  <p class="wkHint"><span aria-hidden="true">✓</span>丸で「済」、文字で入力画面が開きます。</p>\n  <div class="wkList" id="wkList"></div>')

# 4) まとめ：今月の残りを先に出す・続きがあると分かる・これから更新の人・先月の請求の残り
rep("const doneNow=nowItems.filter(x=>x.p.st>=4).length;", """const doneNow=nowItems.filter(x=>x.p.st>=4).length;
  nowItems.sort((a,b)=>(a.p.st>=4)-(b.p.st>=4));   // 残っている人を上に
  // 先月の請求の残り（進捗を使っている月だけ）
  const pvAll=S.clients.filter(c=>c.status!=='終了').map(c=>({k:mark(c,T-1),p:getProg(T-1,c.id)})).filter(x=>x.k||x.p.extra),pvRem=pvAll.filter(x=>!(x.p.st>=4)).length;
  if(pvRem&&pvAll.some(x=>x.p.st>0))alrts.unshift({cls:'wa',ic:'📮',t:`先月（${(T-1)%12+1}月）の請求が、まだ${pvRem}件残っています`,d:`国保連への請求は、毎月10日までです。済んだ人は「請求済」を押してください。<button type="button" class="btn sm" data-gopm>先月分を開く</button>`});
  const more=(k,n)=>n>5?`<button type="button" class="opMore" data-opmore="${k}" data-n="${n-5}">${opsMore.has(k)?'閉じる ▴':`ほか${n-5}人を見る ▾`}</button>`:'';
  const cut=(k,n)=>n>5&&!opsMore.has(k)?' cut':'';""")
rep("x.n.up!=null&&x.n.up>=T&&x.n.up<=T+2)", "x.n.up!=null&&x.n.up>T&&x.n.up<=T+2)")
rep("<span class=\"cnt\">${doneNow}/${nowItems.length}完了</span></h3><div class=\"opList\">", "<span class=\"cnt\">${doneNow}/${nowItems.length}完了</span></h3><div class=\"opList${cut('now',nowItems.length)}\">")
rep("'<p class=\"empty\">今月の予定はありません</p>'}</div></div>`;", "'<p class=\"empty\">今月の予定はありません</p>'}</div>${more('now',nowItems.length)}</div>`;")
rep("<span>更新準備の目安（2か月以内）</span><span class=\"cnt\">${prepItems.length}件</span></h3><div class=\"opList\">", "<span>これから更新の人（来月・再来月）</span><span class=\"cnt\">${prepItems.length}件</span></h3><div class=\"opList${cut('up',prepItems.length)}\">")
rep("'<p class=\"empty\">直近2か月の更新予定はありません</p>'}</div></div>`;", "'<p class=\"empty\">来月・再来月に更新の人はいません</p>'}</div>${more('up',prepItems.length)}</div>`;")
rep("終期：${lab(x.n.up)}・${esc(x.c.city||'—')}", "${lab(x.n.up)}に更新・${esc(x.c.city||'—')}")
rep("${lawItems.length}件</span></h3><div class=\"opList\">", "${lawItems.length}件</span></h3><div class=\"opList${cut('law',lawItems.length)}\">")
rep("'<p class=\"empty\">現在、移行・標準期間の要注意項目はありません</p>'}</div></div>`;", "'<p class=\"empty\">現在、移行・標準期間の要注意項目はありません</p>'}</div>${more('law',lawItems.length)}</div>`;")
rep("  $('#ops').innerHTML=`${alrtHtml}<div class=\"opGrid\">", "  renderStart();\n  $('#ops').innerHTML=`${alrtHtml}<div class=\"opGrid\">")
rep("// 新設：月次進捗・個別加算ワークフロー画面\n", """const opsMore=new Set();   // まとめの一覧で「ほか◯人」を開いているもの
// はじめて使う日の案内（見本が入っているとき・利用者が1人もいないとき）
function renderStart(){
  const el=$('#startNote');if(!el)return;
  const n=S.clients.filter(c=>c.sample).length,all=S.clients.length;let off=false;try{off=!!localStorage.getItem(KEY+'-demo-off')}catch(e){}
  el.innerHTML=!all?`<div class="stNote"><b>はじめに、この2つを入れてください</b><ol><li><span>事業所の所在地と、相談支援専門員の人数を選ぶ</span><button type="button" class="btn sm" data-st="set">設定を開く</button></li><li><span>利用者を追加する（名字と支給決定の開始日だけで保存できます）</span><button type="button" class="btn sm pri" data-st="add">利用者を追加</button></li></ol><p>ほかの端末で使っていたデータは、画面の上の「読み込み」から入れられます。</p></div>`
    :n&&!off?`<div class="stNote"><b>${n===all?`いま入っている${n}人は、見本です`:`${n}人は、見本のデータです`}</b><p>名前に「（例）」が付いた人が見本です。売上や件数にも、見本の分が入っています。</p><div class="stB"><button type="button" class="btn sm pri" data-st="clear">見本を消す</button><button type="button" class="btn sm" data-st="off">このまま試す</button></div></div>`:'';
}
// 新設：月次進捗・個別加算ワークフロー画面
""")
rep('  <div class="kpis" id="kpis"></div>', '  <div id="startNote"></div>\n  <div class="kpis" id="kpis"></div>')
rep("$('#wkNowBtn').addEventListener('click',", """$('#ops').addEventListener('click',e=>{
  const m=e.target.closest('[data-opmore]');
  if(m){const k=m.dataset.opmore,on=!opsMore.has(k);on?opsMore.add(k):opsMore.delete(k);m.parentElement.querySelector('.opList').classList.toggle('cut',!on);m.textContent=on?'閉じる ▴':`ほか${m.dataset.n}人を見る ▾`;return}
  if(e.target.closest('[data-gopm]')){wkM=T-1;wkFlt='rem';wkStaff='all';renderWork();location.hash='#work'}
});
$('#startNote').addEventListener('click',e=>{const b=e.target.closest('[data-st]');if(!b)return;const a=b.dataset.st;
  if(a==='set')location.hash='#settings';
  else if(a==='add')form();
  else if(a==='clear')$('#smpBtn').click();
  else{try{localStorage.setItem(KEY+'-demo-off','1')}catch(err){}renderStart()}
});
$('#wkNowBtn').addEventListener('click',""")

# 見本データの呼び名を「見本」にそろえる（サンプル・暫定データと3通りあった）
rep('id="demoBtn">暫定データを入れる（者25・児25）<','id="demoBtn">見本を入れる（者25・児25）<')
rep("note:'暫定データ',sample:true","note:'見本',sample:true")
rep("ask('暫定データを入れますか？',`<p>初期設定の暫定データ${d.length}人","ask('見本を入れますか？',`<p>見本${d.length}人")
rep("今ある「（例）」のサンプルは入れ替わります","今ある見本（「（例）」が付いた人）は入れ替わります")
rep('id="smpBtn">サンプル・仮データを消す<','id="smpBtn">見本を消す<')
rep('設定画面の「サンプル・仮データを消す」で','設定画面の「見本を消す」で')
rep("toast('暫定データ（50人）を入れました')","toast('見本（50人）を入れました')")
rep("textContent='サンプルはありません'","textContent='見本はありません'")
rep("ask('サンプルを消しますか？'","ask('見本を消しますか？'")
rep("toast('サンプル'+n+'人を消しました')","toast('見本の'+n+'人を消しました')")

# 5) 利用者の追加：必ず要る欄が分かるように。足りない欄だけを伝えて、そこへ戻す
rep("<label>名字<input name=\"sei\" required", "<label><span>名字<em class=\"req\">必須</em></span><input name=\"sei\" required")
rep('<span class="dl">支給決定期間（開始 〜 終期は自動）</span>', '<span class="dl">支給決定期間（開始 〜 終期は自動）<em class="req">必須</em></span>')
rep("""${og('者')}${og('児')}</select></div><form id="pf" class="f">""", """${og('者')}${og('児')}</select></div>${id?'':'<p class="note fNew">「必須」の2つを入れれば保存できます。ほかの欄は、あとから足せます。</p>'}<form id="pf" class="f">""")
rep(":!rec.sei||!rec.start||!rec.end?'名字と支給決定期間を入れてください':", ":!rec.sei&&!rec.start?'名字と、支給決定期間の開始日を入れてください':!rec.sei?'名字を入れてください':!rec.start||!rec.end?'支給決定期間の開始日（年・月・日）を入れてください':")
rep("'入力に戻る',()=>{})}", """'入力に戻る',()=>{const f=$('#pf');if(!f)return;const t=!f.sei.value.trim()?f.sei:!f.start.value?f.start.closest('.pd').querySelector('select'):null;if(t){t.scrollIntoView({block:'center'});t.focus({preventScroll:true})}})}""")

# 6) 保存の画面：なぜファイルに残すのかを書く
rep("""（${esc(m.lastName)}）`:'まだ保存されていません'}</b></div>""", """（${esc(m.lastName)}）`:'まだ保存されていません'}</b></div>
      <div class="bkSub">データは、この端末の中だけにあります。端末の故障のほか、iPhone・iPadのSafariで長く開かないときにも消えることがあります。入力した日は、ファイルにも保存しておくと安心です。</div>""")

rep('<nav class="nav" id="nav">', """<style>
/* v13：使う人の目線の見直し */
#sheet .acts{z-index:3}
.opList{max-height:none;overflow:visible}
.opList.cut .opItem:nth-child(n+6){display:none}
.opMore{width:100%;min-height:40px;margin-top:4px;border:0;border-top:1px solid var(--line);background:none;color:var(--priT);font-size:13px;font-weight:700}
.opMore:hover{background:var(--priSoft)}
.alrt [data-gopm]{display:block;margin-top:8px}
.stNote{margin:0 0 16px;padding:14px 16px;border:1px solid color-mix(in srgb,var(--pri) 35%,var(--line));border-radius:14px;background:var(--priSoft);font-size:13.5px;line-height:1.6}
.stNote>b{font-size:15px}.stNote p{margin:2px 0 0}.stB{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.stNote ol{margin:8px 0;padding:0;list-style:none;display:grid;gap:8px;counter-reset:s}
.stNote li{display:flex;align-items:center;gap:10px;padding:8px 12px;border-radius:10px;background:var(--card);counter-increment:s}
.stNote li::before{content:counter(s);flex:none;width:24px;height:24px;border-radius:99px;background:var(--pri);color:#fff;font-weight:800;font-size:13px;display:grid;place-items:center}
.stNote li span{flex:1;min-width:0}.stNote li .btn{flex:none}
.wkHint{display:flex;align-items:center;gap:6px;margin:0 0 10px;font-size:13px;color:var(--sub)}
.wkHint span{flex:none;width:18px;height:18px;border-radius:99px;border:1.5px solid currentColor;display:grid;place-items:center;font-size:11px;line-height:1}
div.stp{padding:0;gap:0;align-items:stretch;overflow:hidden;cursor:pointer}
div.stp>button{border:0;background:none;color:inherit;font:inherit;min-height:38px;cursor:pointer}
div.stp>.stpChk,div.stp.p>.stpChk,div.stp.on>.stpChk{width:32px;height:auto;border-radius:0;opacity:1;background:none;padding:0 0 0 4px}
div.stp>.stpChk span{width:20px;height:20px;border-radius:99px;border:1.5px solid currentColor;display:grid;place-items:center;font-size:12px;line-height:1}
div.stp>.stpLbl{flex:0 1 auto;padding:4px 6px 4px 2px;line-height:1.25}
div.stp>.stpChk:hover span{background:color-mix(in srgb,currentColor 18%,transparent)}
div.stp>button:focus-visible{outline-offset:-3px}
.nbg[hidden]{display:none!important}
.pd .eo{min-width:0;white-space:normal}.pd .eo b{overflow-wrap:anywhere}
.wkFrmBadge.wait{background:var(--hiBg,color-mix(in srgb,var(--hi) 16%,var(--card)));color:var(--hiInk)}
.req{font-style:normal;display:inline-block;margin-left:6px;padding:1px 7px;border-radius:99px;background:color-mix(in srgb,var(--up) 12%,var(--card));color:var(--upT);font-size:11px;font-weight:800;vertical-align:1px}
.fNew{margin:0 0 10px}
@media(max-width:680px){div.stp>.stpChk,div.stp.p>.stpChk,div.stp.on>.stpChk{width:33px}div.stp>.stpLbl{padding-right:4px}.pd .eo b{font-size:13px}.stNote li{flex-wrap:wrap}.stNote li span{flex:1 1 calc(100% - 40px)}.stNote li .btn{margin-left:34px}}
@media print{.opList.cut .opItem{display:flex!important}.opMore,#startNote,.wkHint{display:none!important}}
</style>
<nav class="nav" id="nav">""")

# ---------------------------------------------------------------- v14：ほかの画面を使う人の目線で見直し（消す・戻す・印刷する・予定の月・設定・読み込み）
# 1. モニタリングの月を、台帳と様式で同じにする（年間予定表の月をそのまま様式へ渡す）
rep("service:c.service||'',careDup:+c.careDup||0\n  }));\n}", """service:c.service||'',careDup:+c.careDup||0,monPlan:monPlanOf(c)
  }));
}
// 様式側に渡すモニタリングの予定の月：年間予定表と同じ（手で動かした月も含む）。支給決定の開始から1年先まで
function monPlanOf(c){
  const s=mk(c.start);if(s==null)return null;
  const r=[];if(c.status==='終了')return r;
  for(let M=Math.max(s,T-24);M<=T+12;M++)if(mark(c,M)==='●')r.push(ymStr(M));
  return r;
}""")
crep("""function applyMainClientToCase(cs, cl, settings) {""", """// 台帳から届いたモニタリングの予定の月（利用者ごと）
function setPlan(cl) { if (cl && cl.id) (window.KS_PLAN = window.KS_PLAN || {})[cl.id] = Array.isArray(cl.monPlan) ? cl.monPlan : null; }
function applyMainClientToCase(cs, cl, settings) {
  setPlan(cl);""")
crep("""    if (!(unsaved && cs.id === S.cur)) applyMainClientToCase(cs, cl, settings);""", """    setPlan(cl);
    if (!(unsaved && cs.id === S.cur)) applyMainClientToCase(cs, cl, settings);""")
crep("""  function monSchedule(d) {
    const n = FREQ""", """  // 台帳とつながっている人は、年間予定表の月を使う（頻度と開始年月から数え直すと、台帳と月がずれるため）
  function mainPlan(d) { const c = S.cases.find(x => x.data === d), p = c && c.clientId && window.KS_PLAN && window.KS_PLAN[c.clientId]; return Array.isArray(p) ? p : null; }
  function monSchedule(d) {
    const pl = mainPlan(d);
    if (pl) {
      const e = ymOf(getPath(d, 'end.date')), now = ymOf(todayISO()), rs = (d.mons || []).filter(r => r && r.date && !r.auto);
      return pl.filter(ym => !e || ym <= e).map(ym => { const done = rs.find(r => ymOf(r.date) === ym); return { ym, done, st: done ? 'done' : ym < now ? 'late' : ym === now ? 'now' : 'plan' }; });
    }
    const n = FREQ""")
crep("""return { late, next, ended: !!getPath(d, 'end.date') };""", """const off = !!(c.mainMeta && c.mainMeta.status === '終了');
    return { late, next, ended: !!getPath(d, 'end.date') || off, off, plan: !!mainPlan(d) };""")
crep("""<td>${a.ended ? '終結' : '支援中'}</td>""", """<td>${a.off ? '終了' : a.ended ? '終結' : '支援中'}</td>""")
crep("""'<span class="muted">頻度と開始年月が未設定</span>'""", """`<span class="muted">${a.plan ? '1年以内の予定なし' : '頻度と開始年月が未設定'}</span>`""")
crep("""'モニタリングの予定と、記録がまだない月です。この画面を開いたときに確かめます(アプリを閉じている間に通知は届きません)。'""", """'モニタリングの予定と、このアプリにまだ記録がない月です。予定の月は年間予定表と同じです。開いたときに確かめます(閉じている間に通知は届きません)。'""")
crep("""'支給決定で決まった期間(標準期間)を入れます。⑤の「モニタリング期間」と同じ欄です。'""", """(mainPlan(d) ? '予定の月は年間予定表と同じです。月を変えるときは、年間予定表のマスを押します。この欄の頻度と開始年月は、⑤の「モニタリング期間」に印字されます。' : '支給決定で決まった期間(標準期間)を入れます。⑤の「モニタリング期間」と同じ欄です。')""")
crep("""'<p class="note">頻度と開始年月を入れると、予定の月と期限を出します。</p>'""", """`<p class="note">${mainPlan(d) ? '年間予定表に、1年以内のモニタリングの予定がありません。' : '頻度と開始年月を入れると、予定の月と期限を出します。'}</p>`""")

# 2. 消す・終了にする・元に戻す
rep("""let tt=null;function toast(t,ms){""", """// 知らせに「元に戻す」を付ける（押し間違いを、その場で取り消せるようにする）
function toastU(t,fn){toast(t,12000);const el=$('#toast'),b=document.createElement('button');b.type='button';b.className='tUndo';b.textContent='元に戻す';b.addEventListener('click',()=>{el.hidden=true;fn()});el.append(b)}
const FORMS_LS='keikaku_pro_forms_v1';
const formsCases=()=>S.formsStore&&Array.isArray(S.formsStore.cases)?S.formsStore.cases:[];
// 利用者を消す：台帳だけでなく、月次進捗と様式の記録もいっしょに消す。返り値を呼ぶと元に戻る
function dropClients(ids){
  const z=new Set(ids),cl=S.clients.map((c,i)=>[i,c]).filter(x=>z.has(x[1].id)),cs=formsCases().filter(c=>c&&z.has(c.clientId));
  const pg=Object.keys(S.progress||{}).filter(k=>z.has(k.slice(k.indexOf(':')+1))).map(k=>[k,S.progress[k]]);
  S.clients=S.clients.filter(c=>!z.has(c.id));
  if(cs.length)S.formsStore.cases=formsCases().filter(c=>!(c&&z.has(c.clientId)));
  pg.forEach(([k])=>delete S.progress[k]);
  try{const o=JSON.parse(localStorage.getItem(FORMS_LS)||'null');if(o&&Array.isArray(o.cases)&&o.cases.some(c=>c&&z.has(c.clientId))){o.cases=o.cases.filter(c=>!(c&&z.has(c.clientId)));localStorage.setItem(FORMS_LS,JSON.stringify(o))}}catch(e){}
  return()=>{
    cl.forEach(([i,c])=>{if(!S.clients.some(x=>x.id===c.id))S.clients.splice(Math.min(i,S.clients.length),0,c)});
    if(!S.formsStore||!Array.isArray(S.formsStore.cases))S.formsStore={cases:[],cur:'',tab:'ichiran'};
    cs.forEach(c=>{const i=S.formsStore.cases.findIndex(x=>x&&x.clientId===c.clientId);if(i>=0)S.formsStore.cases[i]=c;else S.formsStore.cases.push(c)});
    S.progress=S.progress||{};pg.forEach(([k,v])=>{S.progress[k]=v});
    commit();toast('元に戻しました')};
}
function endClient(id){const c=S.clients.find(x=>x.id===id);if(!c)return;const old=c.status;c.status='終了';closeSheet();commit();
  toastU(`「${dname(c)}」を終了にしました（記録は残っています）`,()=>{const x=S.clients.find(y=>y.id===id);if(x){x.status=old;commit();toast('元に戻しました')}})}
// 年間予定表のマスを変える前の状態を覚える
function calBak(c){const id=c.id,o=c.calOvr?{...c.calOvr}:null;return()=>{const x=S.clients.find(y=>y.id===id);if(!x)return;if(o)x.calOvr=o;else delete x.calOvr;commit();toast('元に戻しました')}}
// 台帳にいない人の様式の記録（以前の「削除」では、様式の記録が残っていた）
function orphCases(){const z=new Set(S.clients.map(c=>c.id));return formsCases().filter(c=>c&&c.clientId&&!z.has(c.clientId))}
function renderOrph(){const b=$('#orphBox');if(!b)return;const o=orphCases();b.hidden=!o.length;if(!o.length){b.innerHTML='';return}
  const nm=o.map(c=>(c.data&&c.data.initial)||(c.mainMeta&&c.mainMeta.name)||'名前なし');
  b.innerHTML=`<b>台帳から消した${o.length}人の記録が、様式に残っています</b><p>${esc(nm.slice(0,6).join('、'))}${nm.length>6?` ほか${nm.length-6}人`:''}</p><button type="button" class="btn danger" id="orphDel">この記録を消す</button>`}
let tt=null;function toast(t,ms){""")
rep("""ask('この利用者を削除しますか？',`<p>「${esc(dname(c))}」の情報と予定をすべて削除します。元に戻せません。</p>`,'削除する',()=>{S.clients=S.clients.filter(x=>x.id!==id);closeSheet();commit();toast('削除しました')},true)}""",
    """const r=formsRecSummary(id),n=Object.keys(S.progress||{}).filter(k=>k.endsWith(':'+id)).length,has=[n?`月次進捗${n}か月分`:'',r.monCount?`モニタリングの記録${r.monCount}回分`:'',r.hasPlan?'計画案':'',r.hasKaigi?'担当者会議の記録':''].filter(Boolean),on=c.status!=='終了';
    ask('この利用者を削除しますか？',`<p>「${esc(dname(c))}」の台帳・予定・月次進捗・様式の記録を消します。</p>${has.length?`<p class="delHas">いっしょに消える記録：<b>${has.join('・')}</b></p>`:''}${on?'<p class="delTip">利用が終わった人は「終了にする」を選んでください。予定と売上から外れ、記録は残ります（記録は完結の日から5年間の保存が必要です）。</p>':''}`,'削除する',()=>{const nm=dname(c),u=dropClients([id]);closeSheet();commit();toastU(`「${nm}」を削除しました`,u)},true,on?{label:'終了にする',pri:true,fn:()=>endClient(id)}:null)}""")
rep("""${alt?`<button class="btn" data-c="alt">${alt.label}</button>`:''}""", """${alt?`<button class="btn${alt.pri?' pri':''}" data-c="alt">${alt.label}</button>`:''}""")
rep("""を削除します。自分で登録した人や、編集した人は残ります。</p>`,'消す',()=>{S.clients=S.clients.filter(c=>!c.sample);commit();toast('見本の'+n+'人を消しました')},true)""",
    """を、進捗や様式の記録もいっしょに消します。自分で登録した人や、編集した人は残ります。</p>`,'消す',()=>{const u=dropClients(S.clients.filter(c=>c.sample).map(c=>c.id));commit();toastU('見本の'+n+'人を消しました',u)},true)""")
# 予定表の変更で「読み込み前に戻す」の控えを上書きしない（代わりに、その場で取り消せる）
_a = head.index("  if(calEditCtx){\n    const c=S.clients.find(x=>x.id===calEditCtx.id);")
_b = head.index("  const b=e.target.closest('button[data-c]');if(!b)return;const f=cfOk", _a)
_g = head[_a:_b]
assert _g.count('saveUndoSnap();') == 4
_g = _g.replace('saveUndoSnap();', 'const cb=calBak(c);')
_g, _n = re.subn(r"toast\((.+)\);(?=\n)", r"toastU(\1,cb);", _g)
assert _n == 5, _n
head = head[:_a] + _g + head[_b:]
# 様式側：消した人を開いて入力中だったときも、その記録を戻さない
crep("""  if (incomingStore && !unsaved) {""", """  if (incomingStore && unsaved && Array.isArray(pl.clients)) {   // 台帳で消された人の入力中の内容は、書き戻さない
    const cc = cur();
    if (cc && cc.clientId && !pl.clients.some(x => x.id === cc.clientId) && !incomingStore.cases.some(x => x.clientId === cc.clientId)) unsaved = false;
  }
  if (incomingStore && !unsaved) {""")

# 3. 読み込み：控えが端末に書けないときも戻せる／人数が減るときは知らせる／読み込んだあと、その場で戻せる
rep("""function getUndoSnap(){try{const r=JSON.parse(localStorage.getItem(BK_UNDO_KEY)||'null');return r&&r.data&&Array.isArray(r.data.clients)?r:null}catch(e){return null}}
function saveUndoSnap(){try{localStorage.setItem(BK_UNDO_KEY,JSON.stringify({at:Date.now(),data:JSON.parse(JSON.stringify(S))}))}catch(e){}}""",
    """let undoMem=null;
function getUndoSnap(){if(undoMem)return undoMem;try{const r=JSON.parse(localStorage.getItem(BK_UNDO_KEY)||'null');return r&&r.data&&Array.isArray(r.data.clients)?r:null}catch(e){return null}}
// 端末の容量が足りず控えを書けないときは、画面を閉じるまで覚えておく
function saveUndoSnap(){const o={at:Date.now(),data:JSON.parse(JSON.stringify(S))};undoMem=null;try{localStorage.setItem(BK_UNDO_KEY,JSON.stringify(o))}catch(e){undoMem=o;try{localStorage.removeItem(BK_UNDO_KEY)}catch(x){}}}
function undoLoadNow(){const snap=getUndoSnap();if(!snap){toast('戻せる直前データがありません');return}
  S=migrate({settings:{...DEF,...(snap.data.settings||{})},clients:JSON.parse(JSON.stringify(snap.data.clients)),progress:snap.data.progress?JSON.parse(JSON.stringify(snap.data.progress)):{},formsStore:snap.data.formsStore?JSON.parse(JSON.stringify(snap.data.formsStore)):{cases:[],cur:'',tab:'ichiran'},savedAt:Date.now()});
  commit();renderSet();updateBkUI();toast('読み込み前のデータに戻しました')}
// 様式に何か書いてある人の数
const wroteCnt=st=>(st&&Array.isArray(st.cases)?st.cases:[]).filter(c=>{const d=c&&c.data;return d&&((d.mons||[]).some(r=>r&&r.date&&!r.auto)||d.overview||d.policy||d.longGoal||(d.mt&&d.mt.date)||(d.pri||[]).some(p=>p&&p.need))}).length;""")
_a = head.index("'元に戻す',()=>{\n    S=migrate({settings:{...DEF,...(snap.data.settings||{})}")
_b = head.index("toast('読み込み前のデータに戻しました');\n  },true);", _a)
head = head[:_a] + "'元に戻す',undoLoadNow,true);" + head[_b + len("toast('読み込み前のデータに戻しました');\n  },true);"):]
rep("""このアプリの「保存」ボタンで保存した .json ファイルを選んでください。</p>`,'閉じる',()=>{});""", """このアプリの「保存」で作ったファイル（名前が「計画相談データ_」で始まるもの）を選んでください。今のデータは変わっていません。</p>`,'別のファイルを選ぶ',triggerLoadFile);""")
rep("""  const curPg=Object.keys(S.progress||{}).length;
  openSheet(""", """  const curPg=Object.keys(S.progress||{}).length,curFm=wroteCnt(S.formsStore),newFm=wroteCnt(d.formsStore),dn=(l,a,b,u)=>b<a?`${l}が ${a}${u} → ${b}${u}`:'';
  const less=[dn('利用者',S.clients.length,d.clients.length,'人'),dn('月次進捗',curPg,newPg,'件'),dn('様式の記録',curFm,newFm,'人分')].filter(Boolean);
  openSheet(""")
rep("""月次進捗・加算：${curPg}件<br>""", """月次進捗・加算：${curPg}件<br>様式の記録：${curFm}人分<br>""")
rep("""月次進捗・加算：<b>${newPg}件</b><br>""", """月次進捗・加算：<b>${newPg}件</b><br>様式の記録：<b>${newFm}人分</b><br>""")
rep("""    <div class="bkCmp">""", """    ${less.length?`<div class="ldLess"><b><svg class=ic aria-hidden=true><use href=#i-warn></use></svg> 今より少なくなります</b>${less.join('／')}。ファイルが合っているか確かめてください。</div>`:''}
    <div class="bkCmp">""")
_a = head.index("""    <div class="fHint"><svg class=ic aria-hidden=true><use href=#i-shield></use></svg> <b>安心機能</b>""")
_b = head.index("</div>", _a) + 6
head = head[:_a] + """    <div class="fHint"><svg class=ic aria-hidden=true><use href=#i-shield></use></svg> 読み込むと、今のデータはファイルの内容に入れ替わります。間違えたときは「元に戻す」で今のデータに戻せます。</div>""" + head[_b:]
rep("""    toast(`📂 「${fileName}」を読み込みました（${S.clients.length}人）`);""", """    toastU(`「${fileName}」を読み込みました（${S.clients.length}人）`,undoLoadNow);""")

# 4. 印刷：様式の画面では、選んでいる人の①〜⑧を出す。暗い画面でも白い紙に黒い字で刷る。台帳は紙に収まるカードで刷る
rep("""$('#prtBtn').addEventListener('click',()=>window.print());""", """$('#prtBtn').addEventListener('click',()=>{
  const fr=$('#formsFrame');
  if(!$('#v-forms').hidden){if(formsReady&&fr&&fr.contentWindow)fr.contentWindow.postMessage({type:'KS_PRINT'},'*');else toast('様式を読み込んでいます。少し待ってから、もう一度押してください');return}
  window.print();
});
{let old=null;
  addEventListener('beforeprint',()=>{if(old)return;const de=document.documentElement;old={th:de.dataset.theme};de.dataset.theme='light';if(!$('#v-people').hidden)prtPeople()});
  addEventListener('afterprint',()=>{if(!old)return;const o=old,de=document.documentElement;old=null;if(o.th)de.dataset.theme=o.th;else delete de.dataset.theme;$('#v-people').classList.remove('prtL');$('#prtPpl').innerHTML=''})}
// 台帳の印刷：いま画面に出ている人（検索・絞り込みのまま）を、1人1行の名簿にする
function prtPeople(){
  const ids=[...new Set([...document.querySelectorAll('#cards [data-id]')].map(e=>e.dataset.id))],by=Object.fromEntries(S.clients.map(c=>[c.id,c]));
  const d=v=>v?jd(v).replace(/^令和/,'R').replace(/年|月/g,'.').replace(/日/,''):'—',l=v=>v!=null?labR(v):'—';
  const rows=ids.map(i=>by[i]).filter(Boolean).map((c,i)=>{const n=nexts(c),a=ages(c.birth);return`<tr><td>${i+1}</td><td class="nm">${kana(c)?`<small>${esc(kana(c))}</small>`:''}<b>${esc(dname(c))}</b>${c.status==='終了'?'（終了）':''}</td><td>${esc(c.kind)}</td><td>${esc(c.city||'—')}</td><td>${a?a.n+'歳':'—'}</td><td>${esc((c.shienKubun||'—').replace('障害支援',''))}</td><td>${c.freq===1?'毎月':c.freq===12?'年1回':c.freq+'か月'}</td><td>${d(c.start)}〜${d(c.end)}</td><td>${l(n.mon)}</td><td>${l(n.up)}</td><td class="nm">${esc(svList(c).join('・')||'—')}</td><td>${esc(c.staffName||'—')}</td></tr>`}).join('');
  if(!rows)return;
  $('#prtPpl').innerHTML=`<p><b>利用者名簿</b>　${ids.length}人</p><table><thead><tr><th>No.</th><th>氏名</th><th>区分</th><th>市町村</th><th>年齢</th><th>支援区分</th><th>頻度</th><th>支給決定期間</th><th>次のモニタリング</th><th>次の更新</th><th>利用サービス</th><th>担当</th></tr></thead><tbody>${rows}</tbody></table>`;
  $('#v-people').classList.add('prtL');
}""")
crep("""  } else if (msg.type === 'KS_NAVIGATE') {
    const pl = msg.payload || {};""", """  } else if (msg.type === 'KS_PRINT') {   // 上の「印刷/PDF」：いま選んでいる人の様式①〜⑧
    if (window.KH) openHtmlModal({ title: `${D().initial || 'この人'}さんの様式①〜⑧を印刷`, note: '下の「印刷 / PDF保存」を押します。モニタリング・担当者会議・終結の記録は、それぞれの欄にある「PDFで見る」から出せます。', items: KH.renderAll(D(), { blank: false }), baseName: `計画相談_提出様式一式_${(D().initial || '').replace(/[\\\\/:*?"<>|.]/g, '')}`.replace(/_$/, '') });
  } else if (msg.type === 'KS_NAVIGATE') {
    const pl = msg.payload || {};""")

# 様式側で小窓（印刷・確認など）が開いている間は、枠を画面いっぱいに広げる（窓の下のボタンが画面の外に出ないように）
crep("""function syncFromMainPayload(pl) {""", """if (IN_MAIN) {
  const mds = ['modal', 'nameDlg'].map($), tell = () => postToMain('KS_MODAL', { open: mds.some(x => x && !x.hidden) }), mo = new MutationObserver(tell);
  mds.forEach(x => x && mo.observe(x, { attributes: true, attributeFilter: ['hidden'] }));
}
function syncFromMainPayload(pl) {""")
rep("""  }else if(m.type==='KS_COMMIT'){""", """  }else if(m.type==='KS_MODAL'){
    const w=$('.frmFrameWrap'),on=!!(m.payload&&m.payload.open);
    if(on&&!w.classList.contains('mdl'))w.style.minHeight=w.offsetHeight+'px';
    w.classList.toggle('mdl',on);if(!on)w.style.minHeight='';
  }else if(m.type==='KS_COMMIT'){""")

# 5. 言葉と置き場所
rep("""  <p class="note">入力した内容は、あなた専用の保存先に自動保存されます。</p>""", """  <p class="note">入力した内容は、この端末（このブラウザ）の中に自動で保存されます。ほかの端末には届きません。上の「保存」で、ときどきファイルにも残してください。</p>
  <div id="prtPpl"></div>""")
rep("""各列の見出しボタン（⇅）で昇順▲・降順▼に並び替えできます（もう一度押すと元に戻ります）。各サービス列（予備3枠含む）は均等幅で、利用者の列（No.〜利用者）を押すと詳細が開きます。""", """名前を押すと詳細が開きます。見出しの ⇅ を押すと並び替え、もう一度押すと逆の順になります。""")
rep("""  <div class="cal"><table id="calT"></table></div>
  <p class="note">左の「利用者」列を押すと台帳（編集画面）へ移り、各月のマスを押すと画面を切り替えずにそのままモニタリング等の追加・変更・移動ができます。年度計の「実績」は前月までの経過分＋今月「請求OK」分、「収入見込み」はこれから年度末までに入ってくる予定額（今月未請求分＋来月以降の予定・今後の予定がない場合は0円）です。</p>""",
    """  <p class="calHint"><span><b>件数</b>を押す：対象者だけ表示</span><span><b>月のマス</b>を押す：予定の変更</span><span><b>名前</b>を押す：台帳</span></p>
  <div class="cal"><table id="calT"></table></div>
  <p class="note">右はしの「実績」は、先月までの分と今月の請求済みの分。「収入見込み」は、今月の残りと来月から3月までの予定の分です。</p>""")
rep("""<span class="calEdLbl">様式・記録と連動（追加機能）</span>""", """<span class="calEdLbl">この人の様式・記録を開く</span>""")
rep("""`この人の様式・記録を開く`""", """`まとめ入力・様式を開く`""")
rep("""<span class="frmLbl">連動利用者：</span>""", """<span class="frmLbl">利用者：</span>""")
rep("""台帳・進捗と双方向連動""", """台帳・進捗とつながっています""", 2)
rep("""● 未確定の変更あり（「確定する」で連動）""", """● まだ確定していない入力があります""")
rep("""<h2 class="sec" style="margin-top:0">事業所体制・地域区分・体制加算（令和6年度報酬改定）</h2>""", """<div class="setJump" role="group" aria-label="設定の中を移動"><button type="button" data-jmp="#sjBiz">事業所・加算</button><button type="button" data-jmp="#sjComp">減算の点検</button><button type="button" data-jmp="#sjBk">保存・読み込み</button><button type="button" data-jmp="#sjUnit">単位・単価</button><button type="button" data-jmp="#sjPal">画面の色</button></div>
  <h2 class="sec" id="sjBiz" style="margin-top:0">事業所の情報と体制加算</h2>""")
rep("""<h2 class="sec">運営基準・減算リスク自己点検（令和6・7年度義務化）</h2>""", """<h2 class="sec" id="sjComp">減算にならないための点検（BCP・虐待防止・情報公表）</h2>""")
rep("""'✅ 義務化3項目すべて適合（運営基準減算なし）'""", """'3つとも「できている」として計算しています。できていないものがあれば、上で変えてください。'""")
_a = head.index('  <div class="palSet">'); _b = head.index('  <div class="setJump"', _a)
_pal = head[_a:_b]; head = head[:_a] + head[_b:]
_a = head.index('  <h2 class="sec">報酬単位・単価の詳細設定</h2>'); _b = head.index('  <h2 class="sec">大切なデータの保存・読み込み（バックアップ）</h2>', _a)
_unit = head[_a:_b]; head = head[:_a] + head[_b:]
rep('  <h2 class="sec">大切なデータの保存・読み込み（バックアップ）</h2>\n  <div class="form">\n', '  <h2 class="sec" id="sjBk">データの保存・読み込み</h2>\n  <div class="form">\n    <div id="orphBox" class="ldLess" hidden></div>\n')
rep('    <p class="note" id="syncMsg" style="margin:0"></p>\n  </div>\n', '    <p class="note" id="syncMsg" style="margin:0"></p>\n  </div>\n' + _unit.replace('<h2 class="sec">', '<h2 class="sec" id="sjUnit">') + _pal.replace('<div class="palSet">', '<div class="palSet" id="sjPal">'))
rep("""  const undoBtn=$('#setUndoLoadBtn'),snap=getUndoSnap();""", """  renderOrph();
  const undoBtn=$('#setUndoLoadBtn'),snap=getUndoSnap();""")
rep("""$('#setUndoLoadBtn').addEventListener('click',confirmUndoLoad);""", """$('#setUndoLoadBtn').addEventListener('click',confirmUndoLoad);
document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('[data-jmp]');if(b){const h=$(b.dataset.jmp);if(h)h.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth',block:'start'})}});
$('#orphBox').addEventListener('click',e=>{if(!e.target.closest('#orphDel'))return;const o=orphCases();if(!o.length)return;
  ask('台帳にいない人の記録を消しますか？',`<p>${o.length}人分の様式・モニタリング・担当者会議の記録を消します。必要なものは、先に「保存」でファイルに残してください（記録は完結の日から5年間の保存が必要です）。</p>`,'消す',()=>{const u=dropClients(o.map(c=>c.clientId));commit();toastU(o.length+'人分の記録を消しました',u)},true)});""")
rep(""" 税金・社会保険の支払い（どこに・いつ・いくら）へ</button></p>""", """ 税金・社会保険の支払いへ</button><button type="button" class="btn sm" data-jmp="#advSec">収益アップ・法令のアドバイスへ</button></p>""")
rep("""<h2 class="sec">収益アップ＆法令対策アドバイス（自動診断）</h2>""", """<h2 class="sec" id="advSec">収益アップ＆法令対策アドバイス（自動診断）</h2>""")
rep("""計画相談・障害児相談 関係法令・報酬早見表</h2>""", """法令・報酬の早見表</h2>""")

# 5b. 年間予定表：月の件数を押すと、その対象者だけを表示する
rep("""  const mc=(k)=>C.map(c=>`<td class="${ev(c.M)}">${c[k]}</td>`).join('');""", """  if(calFlt&&!R.ms.includes(calFlt.M))calFlt=null;
  const fi=calFlt?R.ms.indexOf(calFlt.M):-1,hit=r=>!calFlt||(calFlt.k==='p'?!!r.mks[fi]:cls(r.mks[fi])===calFlt.k);
  const cfC=(k,M,n)=>{const on=!!calFlt&&calFlt.k===k&&calFlt.M===M;return`<td class="${ev(M)} cf">${n||on?`<button type="button" class="cfB${on?' on':''}" data-cfk="${k}" data-cfm="${M}" aria-pressed="${on}" aria-label="${ml(M)}の${CF_NM[k]} ${n}人。${on?'押すと全員に戻す':'押すとこの人だけを表示'}">${n}</button>`:n}</td>`};
  const mc=(k)=>C.map(c=>cfC(k,c.M,c[k])).join('');""")
rep("""${C.map(c=>`<td class="${ev(c.M)}">${c.p+c.m}</td>`).join('')}""", """${C.map(c=>cfC('p',c.M,c.p+c.m)).join('')}""")
rep(""".sort((a,b)=>ci(a.r.c)-ci(b.r.c)||a.o-b.o).map(x=>x.r);if(!g.length)return'';let no=0;const top=!first;first=false;
    return g.map((r,i)=>{no++;const cs=""", """.sort((a,b)=>ci(a.r.c)-ci(b.r.c)||a.o-b.o).map((x,i)=>{noOf.set(x.r,i+1);return x.r}).filter(hit);if(!g.length)return'';const top=!first;first=false;
    return g.map((r,i)=>{const no=noOf.get(r),cs=""")
rep("""  let first=true;
  const ci=c=>""", """  let first=true;const noOf=new Map();
  const ci=c=>""")
rep("""(typeof calSimRows==='function'?calSimRows(R,ckf,C,ev,E):'')""", """(typeof calSimRows==='function'&&!calFlt?calSimRows(R,ckf,C,ev,E):'')""")
rep("""  $('#calT').innerHTML=hdr(TOT_ACT,TOT_REM,TOT)+b;""", """  $('#calT').innerHTML=hdr(TOT_ACT,TOT_REM,TOT)+b;
  const fb=$('#calFltBar');fb.hidden=!calFlt;
  if(calFlt){const n=FR.filter(r=>r.c.status!=='終了'&&hit(r)).length;fb.innerHTML=`<span><b>${ml(calFlt.M)}の${CF_NM[calFlt.k]}：${n}人</b>${n?'だけを表示しています':'（対象の人はいません）'}</span><button type="button" class="btn sm" data-cfoff="1">すべて表示</button>`}else fb.innerHTML='';""")
rep("""let calFY=null;""", """let calFY=null,calFlt=null;
const CF_NM={m:'モニタリング',u:'更新',n:'新規',p:'対象者'};
function setCalFlt(f){const k=f&&[f.k,f.M].join();calFlt=f&&calFlt&&[calFlt.k,calFlt.M].join()===k?null:f;renderCal(calc());$('.cal').scrollTop=0;
  const t=f&&$(`#calT [data-cfk="${f.k}"][data-cfm="${f.M}"]`);if(t)t.focus({preventScroll:true})}
$('#calT').addEventListener('click',e=>{const b=e.target.closest('[data-cfk]');if(b)setCalFlt({k:b.dataset.cfk,M:+b.dataset.cfm})});
$('#calFltBar').addEventListener('click',e=>{if(e.target.closest('[data-cfoff]'))setCalFlt(null)});""")
rep("""<b>名前</b>を押す：台帳</span></p>""", """<b>名前</b>を押す：台帳</span></p>
  <div class="calFlt" id="calFltBar" role="status" hidden></div>""")

# 6. 見た目
rep('<nav class="nav" id="nav">', """<style>
/* v14：ほかの画面の見直し（消す・戻す・印刷・設定・読み込み） */
.toast{display:flex;align-items:center;gap:12px}
.tUndo{flex:none;border:0;border-radius:99px;min-height:36px;padding:4px 14px;background:light-dark(#fff,#1d2733);color:light-dark(#1f2937,#fff);font:inherit;font-weight:800;cursor:pointer}
.delHas{margin:8px 0;padding:9px 12px;border-radius:10px;background:color-mix(in srgb,var(--up) 9%,var(--card))}
.delTip{margin:8px 0;padding:9px 12px;border-radius:10px;background:var(--priSoft);font-size:13.5px;line-height:1.6}
.ldLess{margin:10px 0;padding:10px 12px;border-radius:12px;background:var(--hiBg,color-mix(in srgb,var(--hi) 16%,var(--card)));color:var(--hiInk);font-size:13.5px;line-height:1.6}
.ldLess>b{display:block}.ldLess[hidden]{display:none}.ldLess p{margin:2px 0 8px}
.setJump{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 16px}
.setJump button{min-height:38px;padding:4px 14px;border:1px solid var(--line);border-radius:99px;background:var(--card);color:var(--priT);font-size:13.5px;font-weight:700}
.setJump button:hover{background:var(--priSoft)}
#v-settings .palSet{margin:26px 0 0}
#sjBiz,#sjComp,#sjBk,#sjUnit,#sjPal,#advSec{scroll-margin-top:130px}
.txJump{display:flex;flex-wrap:wrap;gap:8px}
.frmFrameWrap.mdl #formsFrame{position:fixed;inset:0;width:100%;height:100vh;height:100dvh;min-height:0;z-index:60}
.bkCard b:not(:first-child){display:inline;margin:0}
.cal tr.calSum td.cf{padding:0}
.cfB{display:grid;place-items:center;width:100%;min-height:36px;padding:0;border:0;border-radius:9px;background:none;color:var(--priT);font:inherit;font-weight:800;text-decoration:underline dashed 1px;text-underline-offset:4px;cursor:pointer;touch-action:manipulation}
.cfB:hover{background:var(--priSoft)}.cfB.on{background:var(--pri);color:#fff;text-decoration:none}
.cfB:focus-visible{outline:2.5px solid var(--pri);outline-offset:-3px}
.calFlt{display:flex;align-items:center;justify-content:space-between;gap:10px;margin:0 0 10px;padding:8px 10px 8px 14px;border-radius:12px;background:var(--priSoft);color:var(--ink);font-size:14px;line-height:1.5}.calFlt[hidden]{display:none}.calFlt .btn{flex:none}
#prtPpl{display:none}
.calHint{display:flex;flex-wrap:wrap;gap:0 16px;margin:0 0 10px;font-size:13px;line-height:1.6;color:var(--sub)}.calHint b{color:var(--ink)}
@media(min-width:861px){.cal{max-height:calc(100dvh - 266px)}}
@media(min-width:861px) and (max-width:1365px){
  .cal table{min-width:0;font-size:13px}
  .cal .rw{grid-template-columns:1.9rem 4.7rem 1.5rem minmax(5.6rem,1fr) .7rem;column-gap:3px}
  .cal th:nth-child(n+2):nth-child(-n+13),.cal td:nth-child(n+2):nth-child(-n+13){min-width:0}
  .cal .tc{min-width:0}.cal th.tc{font-size:11px;padding:8px 3px}
  .cal th.yt,.cal td.yt{min-width:0}.cal td.yt{padding:6px 7px}.cal td.yt,.cal thead tr.r2 th b{font-size:12px}
}
@media(max-width:600px){
  #sjBiz,#sjComp,#sjBk,#sjUnit,#sjPal,#advSec,#txSec,#v-home h2.sec,.secRow{scroll-margin-top:160px}
  #sheet .lawTbl{font-size:12px}#sheet .lawTbl th,#sheet .lawTbl td{padding:6px 4px}#sheet .lawTbl th{white-space:normal}#sheet .lawTbl td{overflow-wrap:anywhere}#sheet .lawTbl td.r{white-space:normal}
  #sheet .lawTbl td:first-child{min-width:4.6em}
  .advHeroBot .ahSumTbl th,.advHeroBot .ahSumTbl td{padding-left:2px;padding-right:2px}.advHeroBot .ahSumTbl th.gsep,.advHeroBot .ahSumTbl td.gsep{padding-left:4px}
  .setJump button{flex:1 1 auto;min-height:42px}
}
@page{margin:10mm}
@page yoko{size:A4 landscape;margin:8mm}
:root:has(#v-calendar:not([hidden])) body,:root:has(#v-people.prtL:not([hidden])) body{page:yoko}
@media print{
  *{-webkit-print-color-adjust:exact;print-color-adjust:exact}
  .panel,.cal,.ptw,.ct,.capCard,.opCard{break-inside:auto}
  .opGrid{grid-template-columns:1fr 1fr!important;align-items:start}
  .bar,.opItem,.kpi,.card,.advCard,.txCard,.wkCard,tr{break-inside:avoid}
  h2.sec{break-after:avoid}
  .calFlt .btn,#v-home>.note,.calHint,.setJump,.txJump,.fySegBar .seg,.toast,#v-people>.note,#v-calendar>.note{display:none!important}
  .cal{border:0;border-radius:0;max-height:none!important;overflow:visible!important}
  .cal table{min-width:0!important;width:100%;font-size:9.5px}
  .cal thead{position:static;display:table-header-group}
  .cal thead tr:first-child th:first-child,.cal td:first-child{position:static;padding-left:3px;padding-right:3px}
  .cal th,.cal td{padding:1.5px 1px!important;min-width:0!important;font-size:9.5px!important}
  .cal td.yt{padding-right:4px!important}
  .cal .rw{grid-template-columns:1.3rem 3.9rem 1.2rem minmax(5rem,1fr);column-gap:2px}
  .cal .rw .go{display:none}.cal .rw span,.cal .rw .cy,.cal .rw .nm{font-size:9.5px!important}
  .cfB{min-height:0;color:inherit!important;background:none!important;text-decoration:none;font-size:9.5px}
  .cal .dot{width:15px;height:15px;font-size:8.5px;box-shadow:none}
  #bars .bar{grid-template-columns:2.4rem minmax(60px,1fr) 5.6rem repeat(3,2.6rem) 2.6rem repeat(2,2.1rem) 2.6rem;column-gap:4px;padding:4px 6px;font-size:12px}
  #v-people.prtL>:not(#prtPpl){display:none!important}#v-people.prtL #prtPpl{display:block}
  #prtPpl p{margin:0 0 6px;font-size:13px}#prtPpl table{width:100%;border-collapse:collapse;font-size:10.5px;color:#000}
  #prtPpl th,#prtPpl td{padding:3px 5px;border:1px solid #999;text-align:center;white-space:nowrap}#prtPpl th{background:#eee}
  #prtPpl .nm{text-align:left;white-space:normal}#prtPpl .nm small{display:block;font-size:8px;line-height:1.1;color:#444}
}
</style>
<nav class="nav" id="nav">""")

crep("\nloadLocal();\nrenderAll();\ntakeSnap();\n", CORE_LDG + "\nloadLocal();\nrenderAll();\ntakeSnap();\n")
bjson['core.html'] = base64.b64encode(gzip.compress(core.encode('utf-8'), mtime=0)).decode('ascii')
bundle = json.dumps(bjson, ensure_ascii=False, separators=(',', ':')) + bundle[bpos:]

open(dst, 'w', encoding='utf-8').write(head + sep + bundle)
print('ok', len(head + sep + bundle))
