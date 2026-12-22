#!/usr/bin/env python3
"""改善版の 計画相談 管理PRO から、GitHub Pages で公開する版（index.html）を作る。

使い方: python3 -I build_pages.py 計画相談_管理アプリ_改善版.html index.html

公開版で変えること
- 研修の様式PDF（pdfs/f1〜f8）を抜く。PDFを作るときは、アプリが「手元の入力フォーム付きPDFを選ぶ」画面を出す。
- 中の様式アプリの保存名を keikaku_soudan_v1 → keikaku_pro_forms_v1 に変える。
  同じサイトの「計画相談 様式アプリ」（/8303/keikaku/）と保存データがぶつからないようにするため。
- 検索エンジンに載せない（robots noindex）。
- ホーム画面に追加すると、アドレスバーなしの全画面アプリとして開く（manifest・apple-mobile-web-app-capable）。
  ブラウザで開いているときは、そのやり方を1度だけ案内する。
"""
import base64
import gzip
import json
import sys

src, dst = sys.argv[1], sys.argv[2]
html = open(src, encoding='utf-8').read()
marker = '<script type="application/json" id="ksEmbeddedBundle">'
head, sep, rest = html.partition(marker)
assert sep, 'bundle marker not found'
body, end, tail = rest.partition('</script>')
assert end, 'bundle end not found'
bundle = json.loads(body)

removed = [k for k in bundle if k.startswith('pdfs/')]
assert removed, 'no embedded PDFs found'
for k in removed:
    del bundle[k]

core = gzip.decompress(base64.b64decode(bundle['core.html'])).decode('utf-8')
old_key = "const LS = 'keikaku_soudan_v1';"
assert core.count(old_key) == 1, 'forms storage key not found'
core = core.replace(old_key, "const LS = 'keikaku_pro_forms_v1';")
bundle['core.html'] = base64.b64encode(gzip.compress(core.encode('utf-8'), mtime=0)).decode('ascii')

viewport = '<meta name="viewport" content="width=device-width,initial-scale=1">'
assert head.count(viewport) == 1
APP_META = """
<meta name="robots" content="noindex,nofollow">
<link rel="manifest" href="manifest.webmanifest">
<meta name="theme-color" content="#0f3d7a">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="計画相談PRO">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">
<link rel="icon" type="image/png" sizes="192x192" href="icons/icon-192.png">"""
head = head.replace(viewport, viewport + APP_META)

# ブラウザで開いているとき（ホーム画面から開いていないとき）だけ、全画面で使う方法を1度案内する
A2HS = r"""
<style>
#a2hs{position:relative;margin:10px max(3.5vw,14px) 0;padding:6px 14px;border-radius:12px;background:var(--priSoft);border:1px solid color-mix(in srgb,var(--pri) 35%,var(--line));color:var(--ink);font-size:13.5px;line-height:1.6}
#a2hs b{color:var(--pri)}#a2hs button{position:absolute;top:6px;right:8px;min-height:36px;padding:0 14px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:var(--ink);font-weight:700}
#a2hs summary{cursor:pointer;list-style:none;min-height:36px;padding-right:78px;display:flex;align-items:center;gap:6px;font-weight:700}#a2hs summary::-webkit-details-marker{display:none}
#a2hs summary::after{content:'▾';color:var(--pri)}#a2hs details[open] summary::after{content:'▴'}#a2hs p{margin:6px 0 8px}#a2hs p small{font-size:12px;color:var(--sub)}
@media print{#a2hs{display:none}}
</style>
<script>
(function(){
  var KEY='keikaku-pro-a2hs-off';
  var standalone=window.navigator.standalone===true||(window.matchMedia&&matchMedia('(display-mode: standalone)').matches);
  try{if(standalone||localStorage.getItem(KEY))return}catch(e){if(standalone)return}
  var ios=/iPhone|iPad|iPod/.test(navigator.userAgent)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1);
  var how=ios?'アドレスバー右の<b>共有ボタン</b>（四角と上向き矢印）→<b>「ホーム画面に追加」</b>':'ブラウザのメニュー（⋮）→<b>「ホーム画面に追加」</b>または<b>「アプリをインストール」</b>';
  function show(){
    var top=document.querySelector('.topWrap');if(!top||document.getElementById('a2hs'))return;
    var d=document.createElement('div');d.id='a2hs';d.setAttribute('role','note');
    d.innerHTML='<details><summary>📱 全画面アプリとして使う方法</summary><p>'+how+'。ホーム画面のアイコンから開いてください。</p><p><small>※ホーム画面のアプリとブラウザではデータの保存場所が別です。先にこの画面の「💾 保存」で書き出し、ホーム画面のアプリで「📂 読み込み」してください。</small></p></details><button type="button">閉じる</button>';
    d.querySelector('button').onclick=function(){d.remove();try{localStorage.setItem(KEY,'1')}catch(e){}};
    top.insertAdjacentElement('afterend',d);
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',show);else show();
})();
</script>"""
assert head.count('</head>') <= 1


out = head + sep + json.dumps(bundle, ensure_ascii=False, separators=(',', ':')) + end + tail
assert out.count('</body>') == 1
out = out.replace('</body>', A2HS + '\n</body>')
open(dst, 'w', encoding='utf-8').write(out)
print('ok', len(out), 'removed:', ', '.join(removed))
