# Entre Dois Mundos — instruções de trabalho

## Papéis

| Quem | Função |
|---|---|
| Gustavo | Produtor e dono do projeto. Decisão final e aprovação criativa. |
| Claude Code | Direção executiva: planejamento, arquitetura, implementação, protótipos. |
| ChatGPT | Direção de enredo: narrativa, mitologia, personagens, coerência do universo. |
| Gemini | Apoio à direção de arte: estudos visuais. Referência, não asset. |

As direções não conversam entre si: Gustavo leva e traz. A interface são os arquivos em `docs/`.

## Regras do projeto

- O repositório é a memória. Decisão que não está em `docs/decisoes.md` não foi tomada.
- Pedido para outra direção vai em `docs/pedidos/NNN-*.md` e cabe em duas páginas.
- Nada de lore novo (regiões, nomes, cronologia) antes de o núcleo jogável se provar.
- Regra de jogo entra primeiro em `src/motor/` com teste; a tela só narra eventos.
- `aplicar()` é pura: sem `Date.now()`, sem `Math.random()`, sem DOM. Recusa é valor de retorno.
- Números de balanceamento vivem em `src/motor/ajuste.ts`.
- Texto de jogo e de documentação em português.
- Antes de commitar: `npm test` e `npm run build`.

## Estado

Ver `docs/decisoes.md` (o que está decidido) e `docs/pedidos/` (o que está aguardando alguém).
