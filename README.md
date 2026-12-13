# Entre Dois Mundos

RPG narrativo em dois mundos sobrepostos. Estado: **pré-produção**, com um greybox jogável do núcleo.

## Rodar

```bash
npm install
npm run dev      # jogo em http://localhost:5173
npm test         # regras do motor
npm run build    # confere tipos e gera dist/
```

## O que existe

**Greybox "A Estação"** — um enigma de 10 a 15 minutos, sem arte, que testa a hipótese central do
masterplan: o Entrelaçamento diverte? Dois personagens, duas grades com as mesmas coordenadas,
sinos que destravam portões no outro mundo, passagens que abrem com os dois lados armados, uma
Âncora que sustenta duas conexões e um relógio de deriva. Não dá para ter tudo.

| Pasta | Conteúdo |
|---|---|
| `src/motor/` | Regras. Função pura `aplicar(estado, comando)`; sem tela, sem relógio. |
| `src/motor/mapas.ts` | Os dois mundos em ASCII, com a legenda. |
| `src/motor/ajuste.ts` | Números de balanceamento. |
| `src/ui/`, `src/main.ts` | Tela em canvas, som sintetizado, entrada. |
| `testes/` | Leis do universo como testes, roteiros de partida e calibração. |
| `docs/` | Masterplan, registro de decisões e pedidos entre as direções. |

## Como as leis viraram regra

| Lei do masterplan | No motor |
|---|---|
| V — Correspondência | Mesma célula (x, y) nas duas grades. |
| VII — Exclusividade | Não se atravessa para uma célula ocupada. |
| VIII — Irreversibilidade | Passagem selada ou destruída não reabre. |
| IX — Interdependência | Passagem só abre com o lado de cada mundo armado; estabilizar exige um em cada mundo. |
| X — Limitação | O sino só destrava um portão no outro mundo; não move matéria. |
