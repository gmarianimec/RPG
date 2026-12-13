# Motor de falas e vozes

Falas por evento, caixa de diálogo, sincronia da boca, retratos, emoção e voz gerada. Não usa three.js: serve ao greybox
(canvas e DOM) e a qualquer formato. O código é JavaScript em módulos ES, com tipos em `.d.ts` ao lado de cada módulo.
O pedido 003 (`docs/pedidos/003-motor-falas-e-vozes.md`, branch `motores/pedidos`) explica o motor e as decisões pendentes.

## Como liga no jogo

```ts
import { criarDialogo, falasDe, type Momento } from '../motores/falas/index.js';
import { criarCaixa } from '../motores/falas/caixa.js';
import type { Evento } from './motor/tipos';

const MOMENTOS: Momento<Evento>[] = [
  { id: 'primeiroSino', quando: { t: 'SinoTocado', respondeu: true }, quem: 'Lyara', linhas: ['…'] },
  { id: 'sobrecarga', quando: { t: 'Sobrecarga' }, vez: 'sempre', quem: 'Caelan', linhas: ['…'] },
];
const dialogo = criarDialogo(), caixa = criarCaixa();
caixa.aoAvancar(() => dialogo.avancar());
let jaDitas: string[] = [];

// depois de cada aplicar() que deu certo:
const r = falasDe(eventos, jaDitas, MOMENTOS);
jaDitas = r.jaDitas;
for (const f of r.falas) void dialogo.falar(f.quem, f.linhas);

// a cada quadro:
caixa.mostrar(dialogo.passo(dt));
```

O motor de jogo não muda. `falasDe` é pura. `jaDitas` é estado de apresentação e sai de novo de
`refazerJaDitas(todosOsEventos, MOMENTOS)`, o que serve para desfazer e para replay. O diálogo recebe o tempo (`dt`) e o
sorteio (`aleatorio`) de fora: com a mesma semente, tudo se repete.

## Módulos

| Arquivo | O que tem |
|---|---|
| `momentos.js` | `falasDe`, `refazerJaDitas`, `casa`: a tabela de momentos (evento → fala). |
| `dialogo.js` | `criarDialogo`: fila de falas, páginas, escrita, rosto, boca e voz. Devolve uma vista e não toca em DOM. |
| `caixa.js` | `criarCaixa`: a caixa em DOM, com CSS própria e cores pelas variáveis do greybox. É o único módulo que usa DOM. |
| `silabas.js` | `silabas`, `pesosFala`, `frasesDe`, `paginasDe`, `chaveVoz`, `VOGAL`, `BOCA0`. |
| `escrita.js` | `novaEscrita`, `passoEscrita` (62 letras/s, pausas na pontuação), `vozEscrita`. |
| `boca.js` | `bocaFala` → `{ abre, bico, estica, aperta, morde }` pelo relógio de sílabas ou pela gravação; `bocaTom`, `vozBoca`. |
| `marcas.js` | `EXPRESSOES`, `semMarcas`, `lerMarcas`: marcas `[expressão]` no texto. |
| `retratos.js` | `quadroDe`/`fundoDe` (CSS), `recortesDe`/`desenharRetrato` (canvas), `rostoVivo` (pisca e mexe a boca em calma). |
| `emocao.js` | `EMOCOES`, `TONS`, `emocaoDe`, `emocaoFala` (a emoção da frase dita), `conversaDe` (acenos e batidas do corpo). |
| `voz.js` | `vozDaPagina`, `passoVoz`, `criarTocadorVoz` (WebAudio; opcional). |
| `ferramentas/voz/` | `gera.py` (Kokoro, offline) e `paginas.mjs`: gravam as falas de um JSON e escrevem o índice `vozes.json`. |

### Retrato

Um retrato é um atlas com os 12 quadros de `EXPRESSOES`, numa grade de `colunas`:
`{ imagem | arq, colunas, quadros, camadas?, cor? }`. Os quadros `paz` (olhos fechados) e `fala` (boca aberta) podem ser só
uma região com transparência, desenhada por cima de `calma` (`camadas: CAMADAS`).

## Rodar

- **Exemplo:** `npm run dev` e abrir `http://localhost:5173/motores/falas/exemplo/`. Os botões mandam eventos do motor; o
  primeiro tem voz gerada.
- **Testes:** `npm test` roda os de `motores/falas/testes/`. A equivalência com o jogo de origem só roda com
  `ORIGEM=<pasta do repositório de origem> npx vitest run motores/falas`; sem essa pasta, ela é pulada.
- **Tipos:** `npx tsc -p motores/falas`.
- **Vozes:**
  ```
  VOZ_MODELOS=<pasta com kokoro-v1.0.int8.onnx e voices-v1.0.bin> \
    python3 motores/falas/ferramentas/voz/gera.py motores/falas/exemplo/falas.json motores/falas/exemplo/elenco.json motores/falas/exemplo/voz
  ```
  Precisa de `pip install kokoro-onnx soundfile num2words`, de ffmpeg e de Node. O `.onnx` tem de ser o do release
  `model-files-v1.1` do kokoro-onnx, que informa a duração dos fonemas. Medido no exemplo: 6,3 s de fala dão 51 kB
  (`.webm` + `.mp3`), com 29 de 29 sílabas alinhadas uma a uma.
