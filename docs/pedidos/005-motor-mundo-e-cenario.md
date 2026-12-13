# Pedido 005 — da direção executiva para Gustavo

**Data:** 13/12/2026 · **Assunto:** motor de mundo e cenário · **Tamanho da resposta:** uma resposta

> **Conflito de formato.** Este é o motor mais preso ao 3D em tempo real. São cerca de 600 KB de código three.js e shaders:
> terreno, água, vegetação, rochas, texturas, casas, interiores, desgaste e enfeites. Na dupla 9/10 (Blender pré-renderiza,
> canvas desenha) quase nada dele tem uso, porque o cenário seria modelado e renderizado no Blender. Se a decisão 9 cair para
> "3D em tempo real", ele vira a base do cenário.

## Contexto

A extração deste motor **não começou**; por sua ordem, ficou só o inventário. Esta página descreve o que existe para você
decidir antes de qualquer trabalho.

## O que o motor faz no jogo de origem

| Peça | O que faz |
|---|---|
| Terreno (trechos do `jogo.js`) | Altura por ruído e fbm, cor do chão por altura e inclinação, blocos de 160 m em três níveis de detalhe com saia, e grama alta com vento por shader. |
| `agua.js` (71 KB) | Mar com ondas, lagos, rios com fluxo, cachoeira, espuma, arrebentação e costa. |
| `vegetacao.js`, `rochas.js` | Árvores, arbustos e rochas espalhadas por instâncias, com variação. |
| `texturas.js` (144 KB) | Materiais procedurais por shader (pedra, madeira, telha, reboco…) e mapeamento de UV. |
| `casas.js`, `interiores.js` | Casas por parâmetros (estilos de telhado, portas, janelas) e interiores por planta e tema. |
| `desgaste.js`, `enfeites.js` | Sujeira e umidade nos materiais; placas, cercas, vasos e varais. |

Os construtores de lugares (cerca de 1,3 MB, um arquivo por cidade ou rota) e o mapa são conteúdo e não viriam.

## (a) Lógica e dados que servem em qualquer formato

- **Pouca coisa:**
  - as funções de ruído e de altura do terreno, se o mundo um dia tiver relevo;
  - as regras de parâmetros das casas (proporções, estilos), como referência para modelar no Blender.
- **Grade de dois mundos:** a do greybox (decisão 5) é discreta. O terreno do motor é contínuo, e as duas ideias não se
  encontram sem desenho novo.

## (b) Renderização three.js: só serve se a decisão 9 cair

Todo o resto: malhas, shaders, instâncias, água animada, níveis de detalhe. As texturas também são shaders, não pintura em
canvas, então não servem para gerar ladrilhos 2D.

## Forma do estado e o modelo de `src/motor`

O cenário é geometria construída uma vez e animada por quadro: vento, água, luz. Não tem estado de jogo. No 3D em tempo real,
ele ficaria do lado da tela, desenhando as células de `Mapa`, e não conflitaria com `aplicar()`.

## O que entra, o que se adapta, o que conflita

| | |
|---|---|
| **Entra como está** | Nada, enquanto a decisão 9 estiver de pé. |
| **Precisa de adaptação** | Se a 9 cair: terreno e casas a partir das grades de `mapas.ts`, e a extração completa com prova de equivalência, como feita para os personagens. |
| **Conflita** | Todo o motor conflita com a dupla 9/10. |

## O que preciso decidir

Esperar a decisão 9 antes de extrair este motor? Essa é a minha recomendação. Se você escolher pré-renderizado, o cenário se
faz no Blender, e este motor fica de fora.
