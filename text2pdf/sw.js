/* Text2PDF Studio Pro：ホーム画面から開いたときや圏外のときも使えるようにする仕組み（Service Worker）
   ・ページ（index.html）は、いつも新しいものを先に取りに行く。圏外のときや、3秒待っても返事がないときは、前に開いたものを出す
   ・部品（lib/ や ../keikaku/ の PDF 部品・予備の字体）は、しまってあるものをすぐ出して、うらで新しくする
   ・Google Fonts の字体は、一度とったものをしまっておく（PDF を作るときにも使う）
   ・文章や設定は、ここでは扱わない（ブラウザの別の保存場所にある）
   ・同じドメインに別のアプリもあるので、"text2pdf-" で始まるものだけを片づける */
"use strict";
const CACHE="text2pdf-v1";
const FONTS="text2pdf-fonts-v1";
const SCOPE=self.registration.scope;
const SHARED=new URL("../keikaku/",SCOPE).href;   // keikaku と共用の PDF 部品（lib/）と予備の字体（fonts/）
const SHELL=["./","manifest.webmanifest","icon.svg","icon-180.png","icon-192.png","icon-512.png",
  "lib/woff2.js","lib/mammoth.browser.min.js",
  "../keikaku/lib/pdf-lib.min.js","../keikaku/lib/fontkit.umd.min.js","../keikaku/fonts/jp.ttf"];
const WAIT=3000;
const MAX_FONTS=500;

self.addEventListener("install",e=>{
  e.waitUntil((async()=>{
    const c=await caches.open(CACHE);
    await Promise.all(SHELL.map(async u=>{
      try{const r=await fetch(u,{cache:"no-cache"});if(r.ok)await c.put(u,r)}catch(err){}
    }));
    await self.skipWaiting();
  })());
});
self.addEventListener("activate",e=>{
  e.waitUntil((async()=>{
    for(const k of await caches.keys())if(k.startsWith("text2pdf-")&&k!==CACHE&&k!==FONTS)await caches.delete(k);
    await self.clients.claim();
  })());
});

const save=(e,c,key,r)=>e.waitUntil(c.put(key,r).catch(()=>{}));
const ok=r=>r&&r.ok&&r.status===200&&(r.type==="basic"||r.type==="cors"||r.type==="default");
const offline=()=>new Response(`<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Text2PDF Studio Pro</title><body style="font-family:sans-serif;line-height:1.9;padding:40px 20px;max-width:30em;margin:auto"><h1 style="font-size:1.2rem">いまは、このページを開けません</h1><p>通信できる所で、もう一度ためしてください。</p><p><a href="${SCOPE}">アプリを開く</a></p></body></html>`,{status:503,headers:{"content-type":"text/html;charset=utf-8"}});

/* ページ：新しいものが先。だめなら、前に開いたもの */
async function page(e,u){
  const c=await caches.open(CACHE),key=u.origin+u.pathname.replace(/index\.html$/,""),old=await c.match(key);
  const net=fetch(u.origin+u.pathname,{cache:"no-cache",credentials:"same-origin"}).then(r=>{
    if(r.redirected)return Response.redirect(r.url,302);
    if(r.ok)save(e,c,key,r.clone());
    return r;
  });
  if(!old)return net.catch(offline);
  e.waitUntil(net.catch(()=>{}));
  try{
    const r=await Promise.race([net,new Promise(res=>setTimeout(res,WAIT))]);
    if(r&&r.status<500)return r;
  }catch(err){}
  return old;
}
/* 部品・画像：しまってあるものをすぐ出して、うらで新しくする */
async function asset(e,q,name=CACHE){
  const c=await caches.open(name),old=await c.match(q,{ignoreVary:true});
  const net=fetch(q).then(r=>{if(ok(r))save(e,c,q.url,r.clone());return r});
  if(!old)return net;
  e.waitUntil(net.catch(()=>{}));
  return old;
}
/* Google Fonts の字体ファイル：アドレスごとに中身が決まっているので、1回とったらずっと使う */
async function font(e,q){
  const c=await caches.open(FONTS),old=await c.match(q.url,{ignoreVary:true});
  if(old)return old;
  const r=await fetch(q);
  if(ok(r)){
    e.waitUntil((async()=>{
      try{
        await c.put(q.url,r.clone());
        const keys=await c.keys();
        if(keys.length>MAX_FONTS)for(const k of keys.slice(0,keys.length-MAX_FONTS))await c.delete(k);
      }catch(err){}
    })());
  }
  return r;
}
self.addEventListener("fetch",e=>{
  const q=e.request;
  if(q.method!=="GET"||q.headers.has("range"))return;
  const u=new URL(q.url);
  if(u.href.startsWith(SCOPE)){
    e.respondWith(q.mode==="navigate"?page(e,u):asset(e,q));
    return;
  }
  if(u.href.startsWith(SHARED+"lib/")||u.href.startsWith(SHARED+"fonts/")){e.respondWith(asset(e,q));return}
  if(u.hostname==="fonts.gstatic.com"){e.respondWith(font(e,q));return}
  if(u.hostname==="fonts.googleapis.com"){e.respondWith(asset(e,q,FONTS));return}
});
