# Motor de personagens

Avatar 3D em tempo real (three.js) e gerador de personagens no Blender. Foi extraído do jogo anterior do autor sem o conteúdo
dele: nenhum personagem, figurino, rosto ou arte. O exemplo é um viajante genérico e vestido, feito para cá. Para o conflito
com as decisões 9 e 10 e o que cada parte serve, veja o pedido 002 (`docs/pedidos/002-motor-personagens.md`, branch
`motores/pedidos`).

| Parte | Serve a qualquer formato? |
|---|---|
| `gerador/` (Blender 4.5 + Python) | Sim. No formato pré-renderizado, o próprio Blender renderiza os sprites (a etapa de sprites ainda não existe). |
| `avatar.js`, `pessoa.js`, `carregar.js`, `aos_poucos.js` | Não: renderização three.js em tempo real. Só servem se a decisão 9 cair. |

Nada aqui entra no build do greybox: a pasta fica fora do `tsconfig` e não acrescenta dependência ao `package.json`.

## Avatar

```js
import { carregarMotores } from './motores/personagens/carregar.js';   // monta window.THREE e carrega o pessoa.js
await carregarMotores(['pessoa']);
const { carregarPessoa } = await import('./motores/personagens/avatar.js');
const inst = await carregarPessoa('viajante', null, './motores/personagens/exemplo/');   // <base><nome>.txt = GLB em base64
cena.add(inst.root);
// a cada quadro:
inst.falar({ abre, bico, estica, aperta, morde });   // ou um número 0..1
inst.olharPara(pontoDoMundo);
inst.atualizar(dt, velocidade);                       // m/s: parado, andar, correr
```

Precisa de `three` e `three/addons/` no importmap (three@0.186.1). Os tipos estão em `avatar.d.ts`, sem depender dos tipos do
three. Outros métodos: `sorrir`, `conversa`, `emocao`, `postura`, `gesto`, e o cabelo em fios (`prepararFios`, `fiosAgora`).
`configurarRostos({ perfis, referencia, bocaRef, dentesFrente, manterRoupa })` liga ajustes de rosto medidos à mão.
`rosto_referencia.js` traz um perfil numérico de referência, desligado por padrão.

## Gerador

```
BLENDER_PY=<python do Blender 4.5 com bpy> motores/personagens/gerador/gera_exemplo.sh [saída.txt]
```

Gera o viajante em `exemplo/viajante.txt`.

- **Personagem novo:** copie o `gera_exemplo.sh` e mude a ficha (perfil `homem`/`mulher`/`menina`, altura, cores de pele,
  cabelo e olhos, ajustes de rosto `rf_*`). O figurino é um `figurino_<papel>.py` em `gerador/scripts/`, montado com as peças
  de `figurino_comum*.py` e `camadas/`, como no `figurino_exemplo.py`. O cabelo aceita tranças (lista `trancas` no penteado).
- **Base:** a malha base e os alvos são do MakeHuman (CC0).

## Rodar

- **Exemplo:** sirva a raiz do repositório com qualquer servidor estático (por exemplo, `python3 -m http.server`) e abra
  `/motores/personagens/exemplo/`. O viajante anda em volta, para, olha para a câmera e fala; com `?falar`, começa falando.
- **Equivalência com o jogo de origem:** com os mesmos dados, as malhas, formas e dados batem.
  ```
  ORIGEM=<pasta do jogo de origem> NODE_PATH=<node_modules com playwright> node motores/personagens/testes/equivalencia.cjs [nomes…]
  ```
  `TRES=<pacote three@0.186.1 local>` evita baixar o three do CDN. Os GLBs são lidos de `ORIGEM/pessoa/` e nunca copiados.
  Com `SEM_CONFIG=1` roda o controle negativo: sem `configurarRostos`, um personagem com perfil de rosto precisa dar diferente.
