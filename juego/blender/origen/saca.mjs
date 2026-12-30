// Saca personajes de Armaduras-glb con el «Para juego web» del propio estudio. node saca.mjs salida quien...
import http from 'node:http';import fs from 'node:fs';import path from 'node:path';import {createRequire} from 'node:module';
const {chromium}=createRequire(import.meta.url)('playwright');
const repo='/home/user/narcimarquez-eng/armaduras-glb',three='/tmp/claude-0/s/372183264599/scratchpad/th/node_modules/three';
const PAG='public/assets/aistudio/Parametric_Character_Outfitter___Wardrobe_Studio__10__fc55dc6c.html';
const T={'.html':'text/html','.js':'text/javascript','.json':'application/json','.glb':'model/gltf-binary','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.css':'text/css'};
const [,,out,...q]=process.argv;const G=JSON.parse(fs.readFileSync(new URL('./gente.json',import.meta.url)));
const srv=http.createServer((a,r)=>{const f=path.join(repo,decodeURIComponent(a.url.split('?')[0]));if(!f.startsWith(repo+path.sep)||!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.writeHead(404);return r.end()}r.writeHead(200,{'Content-Type':T[path.extname(f)]||'application/octet-stream'});r.end(fs.readFileSync(f))});
await new Promise(k=>srv.listen(0,'127.0.0.1',k));const nav=await chromium.launch();
await Promise.all(q.map(async n=>{const p=await nav.newPage({viewport:{width:420,height:640}});p.on('pageerror',e=>console.log(n,'ERR',e.message.slice(0,150)));
await p.route(/^https:/,r=>{const m=r.request().url().match(/npm\/three@[\d.]+\/(.*)$/);if(/meshopt_simplifier/.test(r.request().url()))return r.fulfill({path:three+'/../meshoptimizer/meshopt_simplifier.js',contentType:'text/javascript',headers:{'access-control-allow-origin':'*'}});return r.fulfill(m?{path:path.join(three,m[1]),contentType:'text/javascript',headers:{'access-control-allow-origin':'*'}}:{contentType:'text/javascript',body:'window.lucide={createIcons(){}};window.tailwind={};'})});
await p.goto(`http://127.0.0.1:${srv.address().port}/${PAG}`,{waitUntil:'load',timeout:120000});await p.waitForFunction(()=>window.__sencillo&&window.__sencillo.E.peinada&&window.__motor.listo,null,{timeout:90000});
const g=G[n];await p.evaluate(async g=>{const M=__motor,S=__sencillo,w=ms=>new Promise(k=>setTimeout(k,ms));M.ponerPersona(g.persona);await M.cargarPeinado(M.corte);const pr=M.VILLAGER_PROFESSIONS.find(o=>o.id===g.ropa);S.vestirAldeano({...pr,outfit:{...pr.outfit,...g.prendas}});for(let i=0;i<40&&(i<6||M.faltanBlender());i++)await w(300)},g);
await p.screenshot({path:`${out}/${n}.png`});const [d]=await Promise.all([p.waitForEvent('download',{timeout:90000}),p.evaluate(a=>__motor.exportLightweightGLB(false,a,!a),!!g.alta)]);await d.saveAs(`${out}/${n}.glb`);console.log(n,fs.statSync(`${out}/${n}.glb`).size);await p.close()}));await nav.close();srv.close();
