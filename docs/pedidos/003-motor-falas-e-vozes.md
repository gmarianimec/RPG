# Pedido 003 — da direção executiva para Gustavo

**Data:** 13/12/2026 · **Assunto:** motor de falas e vozes (falas por evento, sincronia de boca, retratos, voz gerada) · **Tamanho da resposta:** três respostas curtas

> **Conflito de formato: nenhum.** Este motor não usa three.js. Ele serve ao canvas e ao pré-renderizado (decisões 9 e 10)
> do mesmo jeito que serviria ao 3D. A única parte presa a um formato é o comando da boca de um avatar 3D, que é opcional.

## Contexto

O pedido 001 prevê até 40 falas no protótipo, marcadas pelos momentos do motor (primeiro sino, sobrecarga, cada desfecho).
O código está no branch `motores/falas`, em `motores/falas/`: JavaScript em módulos ES, com tipos (`.d.ts`) para o TypeScript
do projeto. A origem e a regra de não trazer conteúdo são as mesmas do pedido 002.

## (a) Lógica e dados que servem em qualquer formato

- **Falas por evento.** As falas são uma tabela de momentos. Cada momento junta um padrão de evento de `src/motor`
  (`{ t: 'SinoTocado', respondeu: true }`), uma condição de vez (só a primeira, ou sempre) e as linhas de quem fala.
  `falasDe(eventos, jaDitas)` escolhe o que dizer a partir dos eventos que `aplicar()` devolveu. Um teste no Vitest joga uma
  partida pelo motor do greybox e confere a fala escolhida.
- **Escrita e páginas.** O texto aparece a 62 letras/s, com pausa na vírgula e no ponto; texto longo vira páginas. Uma marca
  `[surpresa]` no texto troca a expressão quando a escrita chega nela.
- **Sincronia da boca.** O texto é dividido em sílabas do português (ditongos, `qu`/`gu`, dígrafos). Cada sílaba tem um ataque
  (m/b/p fecham os lábios, f/v mordem, s/z/ch esticam) e uma vogal (a abre, o/u fazem bico, e/i esticam). O resultado são
  cinco formas `{abre, bico, estica, aperta, morde}` entre 0 e 1. Com voz gravada, a boca e a escrita seguem o relógio do áudio.
- **Retratos.** Atlas de 12 expressões (calma, sorriso, riso, surpresa, tristeza, raiva, receio, firmeza, dúvida, vergonha,
  paz, fala). O rosto em calma pisca e mexe a boca. O motor devolve o quadro do atlas: a tela desenha com `drawImage` no canvas
  ou usa como fundo CSS.
- **Emoção.** Tabelas de expressão e tom por frase. Ajustam a velocidade e as pausas da voz gerada e, se houver, o avatar.
- **Pipeline de voz** (`ferramentas/voz/`, Python + Kokoro-ONNX, offline). Lê um JSON de falas e um elenco (voz, velocidade,
  tom) e grava cada página. Depois alinha as sílabas do texto aos fonemas do modelo e escreve `.webm` (Opus) e `.mp3`, mais um
  índice `{arquivo, duração, tempos por sílaba, envelope}`.
- **Tocador de voz** (WebAudio, opcional). Sem ele, ou sem gravação, a boca segue o relógio de sílabas.

## (b) Renderização three.js: só serve se a decisão 9 cair

Só a ligação com o avatar 3D: `inst.falar(boca)`, `inst.conversa(ev)` e `inst.emocao(o)` recebem o que este motor calcula.
Essa ligação não está no branch.

## Forma do estado e o modelo de `src/motor`

As falas são **eventos do motor**: o motor de falas só escuta. Ele não tem estado de jogo; não lê nem muda `Estado`. O que ele
guarda é estado de apresentação, na tela: a fila do que está tocando, a página, a letra atual, o relógio da boca e o conjunto
de momentos já ditos. Esse conjunto pode ser refeito a partir dos eventos da partida, o que serve para replay e para desfazer.

As funções não tocam em DOM, relógio nem `Math.random()`: o tempo chega como `dt` e o sorteio como `aleatorio`, injetado. Com
a mesma semente, o resultado se repete. A diferença para `aplicar()` é que elas mutam o próprio estado de apresentação em vez
de devolver um novo.

## Do que depende e como roda

- **No jogo:** só o navegador.
- **Na produção:** Python 3, `kokoro-onnx`, `soundfile`, `num2words`, ffmpeg e Node, mais os modelos do Kokoro, que ficam fora
  do repositório.
- **No projeto:** o branch não acrescenta dependência npm. Os testes em `motores/falas/testes/` rodam no `npm test`.
- **Exemplo:** `npm run dev` e abrir `http://localhost:5173/motores/falas/exemplo/`. Um rosto desenhado em canvas fala texto
  genérico, com a boca sincronizada, troca de expressão por marca e uma frase com voz gerada pelo pipeline.

## O que entra, o que se adapta, o que conflita

| | |
|---|---|
| **Entra como está** | Falas por evento, sílabas, boca, escrita, páginas, marcas, emoção e o tocador de voz. |
| **Precisa de adaptação** | A tabela de momentos depende das falas do pedido 001. A caixa de diálogo de exemplo precisa da paleta e da fonte de `estilo.css`. |
| **Retratos** | Na origem, os atlas eram recortados de artes geradas. Aqui isso conflita com a regra "Gemini é referência, não asset", então o atlas precisa de outra fonte: desenho próprio ou render do gerador (pedido 002), o que combina com a decisão 9. Até lá, o exemplo desenha um rosto em código. |
| **Voz** | A voz é sintetizada (Kokoro, licença Apache 2.0, roda offline). Serve para protótipo; para o produto final, a qualidade é decisão sua. Medido no exemplo: 6,3 s de fala dão 51 kB entre `.webm` e `.mp3` (~8 kB/s), com todas as sílabas alinhadas. 40 falas de ~4 s dariam ~1,3 MB, ou ~0,5 MB só com `.webm`. |
| **Decisões 4, 9 e 10** | Nenhum conflito. |

## O que preciso decidir

1. **Voz:** as falas do pedido 001 terão voz sintetizada no protótipo, ou ficam só em texto?
2. **Retratos:** virão de desenho próprio, do render do gerador, ou o protótipo fica sem eles?
3. **Caixa de diálogo:** ela fica sobre o mapa ou no painel lateral do greybox?
