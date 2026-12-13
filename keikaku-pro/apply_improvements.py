#!/usr/bin/env python3
"""計画相談 管理PRO（外側アプリ）に法令・報酬の修正と機能改善を当てる。
使い方: python3 -I apply_improvements.py <入力html> <出力html>
埋め込みバンドル（最終の <script type=application/json>）には触れない。"""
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

open(dst, 'w', encoding='utf-8').write(head + sep + bundle)
print('ok', len(head + sep + bundle))
