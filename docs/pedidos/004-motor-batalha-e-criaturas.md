# Pedido 004 — da direção executiva para Gustavo

**Data:** 13/12/2026 · **Assunto:** motor de batalha e criaturas · **Tamanho da resposta:** duas respostas curtas

> **Conflito de formato.** A batalha e as criaturas são renderização three.js em tempo real: a luta acontece no próprio
> cenário 3D, com câmera de cinema, partículas e modelos esculpidos por código. Nada disso cabe na dupla 9/10 (Blender
> pré-renderiza, canvas desenha). Se a decisão 9 cair para "3D em tempo real", essa parte volta a ter uso.
>
> **Conflito de conteúdo, maior que o de formato.** O masterplan diz que o jogo não exige criaturas colecionáveis e
> propõe combate por turnos com ordem visível, sinergias, posicionamento e intenção inimiga. A decisão 4 põe o Entrelaçamento
> antes de qualquer especificação de combate. Este motor é o contrário: captura, equipe de criaturas, tipos e evolução.

## Contexto

A extração deste motor **foi interrompida** por ordem sua, antes de virar branch. O que já existe fica no projeto de extração
(`rpg-motores`, fora deste repositório) e não foi commitado: a batalha com tipos, golpes, espécies e textos movidos para
configuração, e o HUD separado num módulo. As criaturas não foram extraídas. Esta página descreve o que o motor é, para a
decisão de trazer ou não.

## O que o motor faz hoje

- **`batalha.js`** (99 KB): batalha por turnos contra uma criatura encontrada no mapa. Tem tabela de tipos, golpes com
  precisão e estados, XP e níveis, evolução, cápsulas de captura, troca de equipe, fuga, IA simples, som sintetizado e música
  opcional. O estado é mutável, salvo em `localStorage`, e usa `Math.random()` em todo lado.
- **`batalha_atb.js`** (34 KB): modo opcional de tempo ativo. As barras enchem pela velocidade, e há três sub-modos: o tempo
  corre com o menu aberto, o tempo para enquanto você escolhe, ou a escolha entra numa fila. O núcleo (`NUCLEO`: taxa de
  enchimento, avanço, quem age, gasto) já é **puro**, e um simulador de equilíbrio usa as mesmas funções.
- **`criaturas.js`** (173 KB): um kit de peças de modelagem por código (metaballs fundidas numa malha lisa, material de pele
  com contorno, olhos com íris pintada, folhas, chamas, cristais, asas) e, em cima dele, o catálogo de espécies do jogo de
  origem, que não viria.

## (a) Lógica e dados que servem em qualquer formato

- **O `NUCLEO` do tempo ativo:** algumas funções puras, fáceis de portar para TypeScript dentro de `src/motor`. Mesmo assim, a
  mecânica é outra: o masterplan pede ordem de turnos **visível e prevista**, no estilo de "quem age a seguir", e não barras de
  tempo. O núcleo serve de referência de números; não entra pronto.
- **A matemática de dano e de vantagem de tipo:** é curta, mas serve a um sistema de tipos de criatura que o masterplan não pede.
- **Nada do controlador da batalha** entra no modelo de `src/motor` sem ser reescrito: ele é mutável, assíncrono (espera
  animações), sorteia sem semente e mistura regra com tela. Virar um redutor `aplicar(estado, comando)` com eventos
  significa reescrever, não adaptar.

## (b) Renderização three.js: só serve se a decisão 9 cair

O palco da luta no cenário, a câmera, os efeitos de golpe e o kit de criaturas. No 3D em tempo real, o kit poderia modelar
fauna e adversários por código. No pré-renderizado, esses modelos precisariam ser renderizados fora do Blender, a partir do
three.js num navegador sem janela, o que é um segundo pipeline de arte. Não recomendo.

## Do que depende

three.js e WebGL, DOM próprio (HUD com CSS), WebAudio e `localStorage`. Não roda no greybox.

## O que entra, o que se adapta, o que conflita

| | |
|---|---|
| **Entra como está** | Nada. |
| **Precisa de adaptação** | Os números do `NUCLEO`, como referência, quando houver especificação de combate. |
| **Conflita** | Captura, espécies, tipos e evolução conflitam com o masterplan. A batalha 3D no cenário conflita com a dupla 9/10. A precedência do combate conflita com a decisão 4. |

## Recomendação

Não trazer este motor agora. Quando o combate for especificado (depois do greybox, pela decisão 4), escrevê-lo em `src/motor`
como redutor com testes, desde o começo na forma de turnos com ordem visível. Do motor antigo, aproveitar só ideias e números.

## O que preciso decidir

1. Você concorda em deixar batalha e criaturas fora do projeto por enquanto?
2. O adversário do trecho, que o pedido 001 pergunta à direção de enredo, muda essa recomendação?
