# Registro dos testes de jogo

Cada entrada guarda o que o jogador disse ou o relatório que enviou, sem interpretação. Este registro é a
evidência para a pergunta 1 de `docs/decisoes.md` ("o jogador entende sem explicação longa?").

| Data | Jogador | Versão | O que aconteceu |
|---|---|---|---|
| 13/12/2026 | Gustavo | 1ª publicação, sem dicas | "Não entendi." Não chegou a jogar. |
| 13/12/2026 | Gustavo | 2ª publicação, com dicas em três níveis | "Não sei jogar essa greybox." A introdução e as dicas não bastaram para começar. A direção executiva explicou os controles e as regras por escrito, sem dar a sequência da solução. |
| 14/12/2026 | Gustavo | 2ª publicação | Primeira partida completa. Fim por colisão, 227 ações, 15 trocas, nenhuma dica, nenhum objetivo. As quatro passagens terminaram destruídas; como a colisão só destrói as abertas, ele abriu a, b e c e jogou em sobrecarga (deriva 4× e depois 8×). Leitura: os sinos, as alavancas e a abertura de passagens foram entendidos sem ajuda. Não ficou claro que as passagens levam a câmaras fechadas onde estão os objetivos, nem o custo de abrir uma terceira passagem. |

A partir de 14/12/2026 o relatório também registra:
- em que ação cada passagem abriu;
- o máximo de passagens abertas ao mesmo tempo;
- quando começou a sobrecarga;
- cada travessia;
- o que foi selado;
- quantas vezes o jogador desfez.

### 14/12/2026 — respostas do produtor depois da 1ª partida

- "Atravessei, mas pouco teve utilidade." Quem atravessava não percebia que tinha entrado num lugar com objetivo.
- Percebeu a sobrecarga e a barra de deriva, e mesmo assim seguiu com as três passagens abertas.

Mudança (3ª publicação, decisão 33):
- as câmaras dos objetivos ficam tingidas e com o nome do objetivo no mapa;
- ao entrar numa câmara, uma linha descreve o lugar;
- a mensagem de sobrecarga diz quanto a deriva acelera e até quando;
- a introdução diz que cada objetivo fica numa área colorida.

A sequência da solução continua escondida.

### 14/12/2026 — 2ª partida do produtor (3ª publicação, câmaras marcadas)

Relatório: colisão, 251 ações, 22 trocas, **nenhuma dica**. Famílias 12/12, conhecimento sim, suprimentos não.
Abriu b@138 e c@202; sobrecarga a partir da ação 202; 6 travessias; **não selou nada**; não desfez.

Leitura da direção executiva:
- **A marcação das câmaras funcionou.** Passou de nenhum objetivo para dois, sem dica.
- **A colisão veio de não selar.** Até a ação 202 a deriva subia 1 por ação. Ao abrir c com b ainda aberta
  (a evacuação já tinha terminado por volta da ação 190), a deriva passou a subir 4 por ação e estourou cerca de
  50 ações depois. Ele já tinha o conhecimento na ação ~214. Selando b ali, sobravam cerca de 150 ações para
  estabilizar. E com três passagens abertas a Âncora recusa a estabilização de qualquer jeito.
- **Em duas partidas, selar nunca foi usado.** A pergunta 3 ("o limite gera dilema?") ainda não tem resposta,
  porque o jogador não chegou a ver selar como opção.
- Foram 138 ações até a primeira passagem aberta: exploração longa, mas dentro do orçamento.
