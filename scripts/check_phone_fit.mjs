// Phone fit check: no page may scroll sideways.
//   node scripts/check_phone_fit.mjs [root=.] [report.json] [width=390]
// Opens every .html file under root (except .git and node_modules) in Chromium at the given width and fails if
// the page is wider than the screen. Root-absolute links (/sd-kit/, /ux-kit/, /ui/) resolve as the gateway serves
// them. Design boards fixed at 1440 px would be exempt; this repo has none. Uses the preinstalled Playwright.
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = path.resolve(process.argv[2]||'.'); const out = process.argv[3]||''; const W = +(process.argv[4]||390);
const types = {'.html':'text/html','.css':'text/css','.js':'text/javascript','.mjs':'text/javascript','.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.woff2':'font/woff2','.woff':'font/woff','.json':'application/json'};
// Root-absolute links (/sd-kit/, /ux-kit/, /ui/) resolve as the gateway serves them: repo root, then docs/, then signalforge/.
const mounts=[root, path.join(root,'docs'), path.join(root,'signalforge')];
function resolve(p){ for(const m of mounts){ let f=path.join(m,p); if(!f.startsWith(root)) continue; try{ const st=fs.statSync(f); if(st.isDirectory()){ f=path.join(f,'index.html'); fs.statSync(f);} return f; }catch{} } return null; }
const srv = http.createServer((q,s)=>{ const f=resolve(decodeURIComponent(q.url.split('?')[0])); if(!f){s.writeHead(404);return s.end();} s.writeHead(200,{'content-type':types[path.extname(f)]||'application/octet-stream'}); fs.createReadStream(f).pipe(s); });
await new Promise(r=>srv.listen(0,'127.0.0.1',r)); const port=srv.address().port;
const files=[]; (function walk(d){ for(const e of fs.readdirSync(d,{withFileTypes:true})){ if(e.name==='.git'||e.name==='node_modules') continue; const p=path.join(d,e.name); if(e.isDirectory()) walk(p); else if(e.name.endsWith('.html')) files.push(path.relative(root,p)); } })(root);
files.sort();
const b=await chromium.launch(); const ctx=await b.newContext({viewport:{width:W,height:844}, deviceScaleFactor:1});
await ctx.route(/^https?:\/\/(?!127\.0\.0\.1)/, r=>r.abort());
const res=[]; let i=0;
async function one(f){ const pg=await ctx.newPage(); let r={page:f};
  try{ await pg.goto(`http://127.0.0.1:${port}/${f.split(path.sep).join('/')}`,{waitUntil:'load',timeout:20000}); await pg.waitForTimeout(250);
    Object.assign(r, await pg.evaluate(()=>{ const de=document.documentElement; const sw=Math.max(de.scrollWidth, document.body?document.body.scrollWidth:0); const fixed=[...document.querySelectorAll('meta[name="viewport"]')].map(m=>m.content).join(' ');
      let culprits=[]; if(sw>innerWidth+1){ for(const el of document.querySelectorAll('body *')){ const rc=el.getBoundingClientRect(); if(rc.right>innerWidth+1 && rc.width>0){ culprits.push((el.tagName.toLowerCase()+(el.className&&typeof el.className==='string'?'.'+el.className.trim().split(/\s+/)[0]:''))); if(culprits.length>4) break; } } }
      return {sw, w:innerWidth, over: sw>innerWidth+1, viewport:fixed, culprits}; }));
  }catch(e){ r.error=String(e).slice(0,120); } await pg.close(); res.push(r); }
const Q=[...files]; await Promise.all(Array.from({length:6},async()=>{ while(Q.length){ await one(Q.shift()); } }));
await b.close(); srv.close();
res.sort((a,b)=>a.page<b.page?-1:1);
if(out) fs.writeFileSync(out, JSON.stringify(res,null,1));
const over=res.filter(r=>r.over); console.log(`pages ${res.length} overflowing@${W} ${over.length} errors ${res.filter(r=>r.error).length}`);
for(const r of over) console.log(`  [OVER] ${r.page} ${r.sw}px ${r.culprits.join(' ')}`);
process.exit(over.length||res.some(r=>r.error)?1:0);
