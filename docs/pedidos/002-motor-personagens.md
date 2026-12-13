# Pedido 002 — da direção executiva para Gustavo

**Data:** 13/12/2026 · **Assunto:** motor de personagens (avatar 3D e gerador no Blender) · **Tamanho da resposta:** três respostas curtas

> **Conflito de formato.** A dupla de decisões 9 e 10 prevê o Blender pré-renderizando e o canvas só desenhando. O avatar
> (`avatar.js`, `pessoa.js`) é renderização three.js em tempo real e não cabe nesse formato. O gerador cabe, porque já roda
> no Blender. Se a decisão 9, ainda em proposta, cair para "3D em tempo real", a 10 muda e o avatar vira o caminho natural.

## Contexto

Os motores das páginas 002 a 005 foram extraídos do jogo anterior do autor (Vale Brumar) **sem o conteúdo dele**: nenhum
personagem, figurino, rosto, arte, voz, música ou texto. O masterplan pede para não misturar os projetos. Por isso cada motor
entra só como ferramenta, em pasta própria (`motores/`) e num branch próprio, e só fica se servir às decisões daqui. O código
de personagens está no branch `motores/personagens`.

## (a) Lógica e dados que servem em qualquer formato

- **Gerador** (`gerador/`, Blender 4.5 sem janela, Python): monta o corpo a partir da malha base do MakeHuman (CC0), com alvos
  de forma, rosto, roupa de pano em camadas, cabelo (inclusive tranças), esqueleto e animações, e exporta um GLB compactado.
  - Um personagem novo é uma ficha (perfil, altura, cores) e um figurino em Python. O exemplo é um viajante genérico e vestido.
  - Ele modela por medidas e não usa imagem, o que respeita a regra "Gemini é referência, não asset".
  - No formato pré-renderizado, o próprio Blender renderiza o personagem em sprites de 8 direções com as mesmas animações.
    Essa etapa (câmera isométrica, luz, folha de sprites) **ainda não existe**.
- **Formas da fala**: as cinco formas de boca (abre, bico, estica, aperta, morde) são alvos de forma do GLB. Num sprite, elas
  viram quadros de boca, e quem as comanda é o motor de falas (pedido 003), que não depende de formato.

## (b) Renderização three.js: só serve se a decisão 9 cair

- **`avatar.js`** (módulo ES, three.js 0.186): carrega uma pessoa gerada e devolve uma instância animada. Ela anda ou fica
  parada conforme a velocidade, olha, pisca, sorri, fala, mexe o corpo na conversa (acenos, gestos, ênfase), mostra emoção em
  camadas e tem cabelo em fios.
- **`pessoa.js`**: realce de materiais e olhos.
- **Custo:** exige WebGL e three.js (por importmap), e cada pessoa é um GLB em base64 de cerca de 4,7 MB.
- **Equivalência provada:** com os mesmos dados, o motor extraído produz malhas idênticas às do jogo de origem. Foram
  comparados 5 personagens, com malhas, formas e dados batendo.

## Forma do estado e o modelo de `src/motor`

O avatar não guarda estado de jogo. O estado dele é de apresentação: mutável, avançado a cada quadro
(`inst.atualizar(dt, vel)`), com relógio e sorteio próprios. Ficaria do lado da tela, comandado pelos eventos de `aplicar()`:
`Moveu` faz andar até a célula, e uma fala chama `inst.falar(boca)`. Nada dele entra em `Estado`, e `aplicar()` continua pura.

O gerador nem chega ao jogo: ele produz arquivos.

## Do que depende e como roda

- **Gerador:** Blender 4.5 com Python e cerca de 1,2 MB de dados do MakeHuman. Para rodar:
  `BLENDER_PY=<python do Blender> motores/personagens/gerador/gera_exemplo.sh`.
- **Avatar:** sirva a raiz com qualquer servidor estático (por exemplo, `python3 -m http.server`) e abra
  `/motores/personagens/exemplo/`. O viajante anda e fala.
- **Integração com o greybox:** o branch não acrescenta dependência npm nem mexe em `package.json`. A pasta `motores/` fica
  fora do `tsconfig` e do build. Há um `avatar.d.ts` para chamar o avatar a partir de TypeScript.

## O que entra, o que se adapta, o que conflita

| | |
|---|---|
| **Entra como está** | O gerador, como ferramenta de produção. |
| **Precisa de adaptação** | As fichas de Caelan e Lyara, que dependem do desenho dos dois pela direção de arte. Com a decisão 9 de pé, falta também a etapa GLB → sprites. |
| **Conflita** | O avatar em tempo real conflita com a dupla 9/10. O masterplan (seção de representação) ainda diz "3D integral estilizado", o que é a mesma questão da decisão 9. |
| **Licença** | O projeto ainda não tem licença. A malha base do MakeHuman é CC0 e o three.js é MIT. |

## O que preciso decidir

1. **Decisão 9:** o jogo será pré-renderizado ou 3D em tempo real? Disso depende se o avatar entra ou se só o gerador vira
   pipeline de sprites.
2. **Se for pré-renderizado:** posso abrir, depois do greybox, a tarefa "gerador → sprites de Caelan e Lyara"?
3. **Licença:** qual será a licença do projeto?
