/* Servidor de arquivos e navegador sem tela para os testes (Playwright + Chromium com SwiftShader).
   Raízes servidas: /  → a raiz do repositório; /origem/ → a pasta do jogo de onde os motores saíram (variável ORIGEM; só nos testes de
   equivalência, nunca copiada para cá). O three.js do CDN (importmap) pode vir de uma cópia local: TRES=<pasta do pacote three@0.186.1>.
   Uso: const { abrir } = require('./navegador.cjs'); const { pagina, erros, fechar } = await abrir('/motores/personagens/testes/vazia.html'); */
const { chromium } = require('playwright'); const http = require('http'), fs = require('fs'), path = require('path');
const RAIZ = path.resolve(__dirname, '../../..'), ORIGEM = process.env.ORIGEM || null, TRES = process.env.TRES || null;
const TIPOS = { '.js':'text/javascript', '.mjs':'text/javascript', '.html':'text/html', '.json':'application/json', '.txt':'text/plain', '.webm':'audio/webm', '.mp3':'audio/mpeg', '.glb':'model/gltf-binary', '.css':'text/css', '.png':'image/png', '.jpg':'image/jpeg' };
function servidor(){ return new Promise(ok => { const srv = http.createServer((q, r) => { let f = decodeURIComponent(q.url.split('?')[0]); if(f === '/') f = '/index.html';
    let p = f.startsWith('/origem/') ? (ORIGEM ? path.join(ORIGEM, f.slice(8)) : null) : path.join(RAIZ, f);
    if(!p || !fs.existsSync(p) || fs.statSync(p).isDirectory()){ r.statusCode = 404; return r.end(); }
    r.setHeader('content-type', TIPOS[path.extname(p)] || 'application/octet-stream'); r.setHeader('content-length', fs.statSync(p).size); fs.createReadStream(p).pipe(r); }).listen(0, () => ok(srv)); }); }
async function abrir(url, { largura = 1000, altura = 700, espera = 'load' } = {}){
  const srv = await servidor(), b = await chromium.launch({ args:['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const pagina = await (await b.newContext({ viewport:{ width:largura, height:altura } })).newPage(), erros = [];
  pagina.on('pageerror', e => erros.push('ERRO ' + e.message)); pagina.on('console', m => { if(m.type() === 'error') erros.push(m.text().slice(0, 300)); });
  if(TRES) await pagina.route('https://cdn.jsdelivr.net/npm/three@0.186.1/**', r => { const f = path.join(TRES, r.request().url().split('three@0.186.1/')[1]); r.fulfill({ body:fs.readFileSync(f), contentType:'text/javascript' }); });
  const base = 'http://localhost:' + srv.address().port;
  await pagina.goto(base + url, { waitUntil:espera });
  return { pagina, erros, base, fechar:async () => { await b.close(); srv.close(); } }; }
module.exports = { abrir, RAIZ };
