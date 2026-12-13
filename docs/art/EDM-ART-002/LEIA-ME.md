# EDM-ART-002 — Kit arquitetônico ancestral modular e propriedades das passagens

**Origem:** estudos gerados pelo Gemini (apoio à direção de arte). **Recebido em:** 13/12/2026.
**Estado:** três pranchas aprovadas pela direção de enredo como referência conceitual (decisão 16).
Não são assets, nem prova de geometria, escala ou viabilidade em engine. Imagens em 1024×576.

| Arquivo | Conteúdo |
|---|---|
| `folha-1-kit-modular.jpg` | 01 pilar estrutural, 02 arco modular, 03 bloco de alvenaria, 04 painel ornamental, 05 porta ancestral. Vistas frontal, lateral, superior e 3/4, subpeças e montagem. |
| `folha-2-kit-modular.jpg` | 06 sino de comunicação e suporte, 07 mecanismo de acionamento, 08 canal hidráulico, 09 plataforma de operação, 10 núcleo de uma Âncora. |
| `propriedades-das-passagens.jpg` | Matriz de estados em três eixos independentes (conectividade, estabilidade, integridade física) e dois casos específicos. |

## Parecer da direção de enredo (resumo)

- As três pranchas estão aprovadas como referências conceituais.
- Para validar o pipeline no Blender, bastam três componentes: **pilar** (modularidade e
  reutilização), **sino** (modelagem, animação e interação) e **arco** (composição modular e travessia).
  Os dez não precisam ser produzidos agora.
- A modelagem não bloqueia o greybox. Dimensões, topologia, materiais, desempenho e implementação
  são da direção executiva.
- A independência entre conectividade, estabilidade e integridade física é proposta conceitual,
  sujeita a validação técnica.

## Observações da direção executiva

- **Os textos em inglês da prancha de propriedades estão corrompidos** (palavras inventadas pelo
  gerador de imagem). Valem os títulos dos estados, não as descrições.
- **A matriz corresponde ao motor do greybox, com uma diferença.** Hoje:

  | Eixo da prancha | No greybox |
  |---|---|
  | Conectividade: fechada, comunicação, travessia | Passagem `fechada`; sino (só sinal); passagem `aberta` |
  | Estabilidade: estável, instável, em colapso | A deriva, que é **uma só para a região**, não por passagem |
  | Integridade: intacta, danificada, destruída | Só `destruida`, e só na colisão |
  | Selada permanentemente e intacta | `selada` |

  No greybox os três eixos não são independentes: abrir passagens acelera a deriva, e a deriva no
  máximo destrói o que está aberto. Torná-los independentes por passagem muda as regras do enigma;
  fica pendente do motivo narrativo e de um exemplo pedidos à direção de enredo.
- **O kit é bom para modelar por código:** peças com subpeças explícitas e montagem mostrada.
  O mecanismo de acionamento (07) é a alavanca do greybox, e o núcleo da Âncora (10) já tem forma clara.
- A observação sobre o ornamento em grega do EDM-ART-001 vale também aqui.
