/* ナレジ 朗読カード：圏外でも開けるようにする仕組み（Service Worker）
   ・ページは、いつも新しいものを先に取りに行く。圏外のときや、3秒待っても返事がないときは、前に開いたものを出す
   ・カード・声・APIキーは、ここでは扱わない（端末の中の、別の保存場所にある）
   ・Gemini や同期（Apps Script）の通信には、さわらない
   ・同じドメインに別のアプリもあるので、"narreji-" で始まるものだけを片づける */
"use strict";
const CACHE="narreji-v1";
const SHELL=["./","manifest.webmanifest","icon.svg","icon-180.png","icon-192.png","icon-512.png"];
const LIB=new URL("lib/",self.registration.scope).href;   // PDFを読む部品（フォルダに番号がついているので、中身は変わらない）
const WAIT=3000;

self.addEventListener("install",e=>{
  e.waitUntil((async()=>{
    const c=await caches.open(CACHE);
    // どれか1つに失敗しても、ほかは入れておく
    await Promise.all(SHELL.map(async u=>{
      try{const r=await fetch(u,{cache:"no-cache"});if(r.ok)await c.put(u,r)}catch(err){}
    }));
    await self.skipWaiting();
  })());
});
self.addEventListener("activate",e=>{
  e.waitUntil((async()=>{
    for(const k of await caches.keys())if(k.startsWith("narreji-")&&k!==CACHE)await caches.delete(k);
    await self.clients.claim();
  })());
});

const save=(e,c,key,r)=>e.waitUntil(c.put(key,r).catch(()=>{}));
const offline=()=>new Response(`<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ナレジ</title><body style="font-family:sans-serif;line-height:1.9;padding:40px 20px;max-width:30em;margin:auto"><h1 style="font-size:1.2rem">いまは、このページを開けません</h1><p>通信できる所で、もう一度ためしてください。</p><p><a href="${self.registration.scope}">アプリを開く</a></p></body></html>`,{status:503,headers:{"content-type":"text/html;charset=utf-8"}});

/* ページ：新しいものが先。だめなら、前に開いたもの */
async function page(e,u){
  const c=await caches.open(CACHE),key=u.origin+u.pathname.replace(/index\.html$/,""),old=await c.match(key);
  const net=fetch(u.href,{cache:"no-cache",credentials:"same-origin"}).then(r=>{
    if(r.redirected)return Response.redirect(r.url,302);
    if(r.ok)save(e,c,key,r.clone());
    return r;
  });
  if(!old)return net.catch(offline);
  e.waitUntil(net.catch(()=>{}));               // おそく届いたものも、次のためにしまっておく
  try{
    const r=await Promise.race([net,new Promise(ok=>setTimeout(ok,WAIT))]);
    if(r&&r.status<500)return r;
  }catch(err){}
  return old;
}
/* 画像など：しまってあるものをすぐ出して、うらで新しくする */
async function asset(e,q){
  const c=await caches.open(CACHE),old=await c.match(q,{ignoreSearch:true});
  const net=fetch(q).then(r=>{if(r.ok&&r.status===200)save(e,c,q,r.clone());return r});
  if(!old)return net;
  e.waitUntil(net.catch(()=>{}));
  return old;
}
/* PDFを読む部品：1回とったら、ずっと使う */
async function lib(e,q){
  const c=await caches.open(CACHE),old=await c.match(q.url);
  if(old)return old;
  const r=await fetch(q);
  if(r.ok&&r.status===200)save(e,c,q.url,r.clone());
  return r;
}
self.addEventListener("fetch",e=>{
  const q=e.request;
  if(q.method!=="GET"||q.headers.has("range"))return;
  const u=new URL(q.url);
  if(!u.href.startsWith(self.registration.scope))return;
  if(u.href.startsWith(LIB)){e.respondWith(lib(e,q));return}
  e.respondWith(q.mode==="navigate"?page(e,u):asset(e,q));
});
