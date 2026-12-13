#!/usr/bin/env python3
"""改善版の 計画相談 管理PRO から、GitHub Pages で公開する版（index.html）を作る。

使い方: python3 -I build_pages.py 計画相談_管理アプリ_改善版.html index.html

公開版で変えること
- 研修の様式PDF（pdfs/f1〜f8）を抜く。PDFを作るときは、アプリが「手元の入力フォーム付きPDFを選ぶ」画面を出す。
- 中の様式アプリの保存名を keikaku_soudan_v1 → keikaku_pro_forms_v1 に変える。
  同じサイトの「計画相談 様式アプリ」（/8303/keikaku/）と保存データがぶつからないようにするため。
- 検索エンジンに載せない（robots noindex）。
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
head = head.replace(viewport, viewport + '\n<meta name="robots" content="noindex,nofollow">')

out = head + sep + json.dumps(bundle, ensure_ascii=False, separators=(',', ':')) + end + tail
open(dst, 'w', encoding='utf-8').write(out)
print('ok', len(out), 'removed:', ', '.join(removed))
