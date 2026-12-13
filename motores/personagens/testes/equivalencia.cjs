/* Equivalência dos personagens: o mesmo GLB carregado pelo avatar.js do jogo de origem e pelo deste projeto (configurado com os
   mesmos dados de rosto) tem de dar as mesmas malhas, formas e materiais. Os GLBs são lidos de ORIGEM/pessoa/ (não são copiados).
   ORIGEM=<pasta do jogo de origem> TRES=<pacote three local> node motores/personagens/testes/equivalencia.cjs [nome...]
   (Playwright: NODE_PATH=<pasta node_modules com playwright>) */
const { abrir } = require('./navegador.cjs');
const NOMES = process.argv.slice(2).length ? process.argv.slice(2) : ['protagonista', 'protagonista_f', 'npc_grumete_a'];   /* outros: pelos argumentos (os nomes dos .txt de ORIGEM/pessoa/) */
async function lado(qual, nome){ const { pagina, erros, fechar } = await abrir('/motores/personagens/testes/vazia.html');
  const res = await pagina.evaluate(async ({ qual, nome, semConfig }) => {
    const { instalarThree, carregarMotores } = await import('/motores/personagens/carregar.js'); const { assinatura } = await import('/motores/personagens/testes/assinatura.js');
    let A;
    if(qual === 'origem'){ instalarThree(); await new Promise((ok, erro) => { const s = document.createElement('script'); s.src = '/origem/pessoa.js'; s.onload = ok; s.onerror = erro; document.head.appendChild(s); });
      A = await import('/origem/avatar.js'); }
    else { await carregarMotores(['pessoa']); A = await import('/motores/personagens/avatar.js'); const R = await import('/motores/personagens/rosto_referencia.js'); if(!semConfig)
      A.configurarRostos({ perfis:{ protagonista_f:R.ROSTO_REFERENCIA }, referencia:R.ROSTO_REFERENCIA, bocaRef:R.BOCA_REFERENCIA, dentesFrente:{ npc_grumete_a:{ baixo:-1.5 } },
        manterRoupa:n => /^(protagonista|npc_)/.test(n) }); }
    const t0 = performance.now(), inst = await A.carregarPessoa(nome, null, '/origem/pessoa/');
    for(let i = 0; i < 3; i++) inst.atualizar(1/60, 0);
    return { ass:assinatura(inst.root), ud:Object.keys(inst.root.userData).sort(), ms:Math.round(performance.now() - t0) };
  }, { qual, nome, semConfig:!!process.env.SEM_CONFIG });
  await fechar(); return { ...res, erros }; }
(async () => { const { compara } = await import('./assinatura.js'); let falhas = 0;
  for(const nome of NOMES){ const a = await lado('origem', nome), b = await lado('motor', nome), d = compara(a.ass, b.ass);
    if(JSON.stringify(a.ud) !== JSON.stringify(b.ud)) d.push('userData: ' + a.ud + ' ≠ ' + b.ud);
    const nf = a.ass.reduce((s, e) => s + (e.f ? e.f.length : 0), 0);
    console.log((d.length ? 'DIFERENTE' : 'igual    ') + ' ' + nome.padEnd(16) + ' malhas ' + a.ass.length + ', formas ' + nf + ', origem ' + a.ms + ' ms, motor ' + b.ms + ' ms' + (a.erros.length + b.erros.length ? ' · erros: ' + a.erros.concat(b.erros).join(' | ').slice(0, 300) : ''));
    for(const x of d.slice(0, 6)) console.log('   ' + x); if(d.length) falhas++; }
  process.exit(falhas ? 1 : 0); })();
