# Pedido 006 — da direção executiva para a direção de enredo e a direção de arte

**Data:** 13/12/2026 · **Assunto:** compatibilidade das referências com o motor de personagens da Brumar
e limites para os próximos briefings · **Tamanho da resposta:** só o que mudar nos briefings

## De onde vêm estes dados

Do código do branch `motores/personagens` (commit `73f0212`), lido, não executado. Nada aqui foi medido
num personagem do projeto: a prova de conceito vem depois do greybox.

## O que o gerador faz hoje

| Tema | O que existe | Consequência para a arte |
|---|---|---|
| Corpo | Malha base do MakeHuman e três perfis: homem (1,75 m), mulher (1,64 m) e menina de ~7 anos (1,22 m). Só o homem tem ajuste de rosto jovem. | Caelan e Lyara cabem. **Idosos, meninos e adolescentes não existem** e exigem alvos novos. Isso pesa no EDM-ART-006. |
| Proporção | Anatomia realista; ajustes de rosto por parâmetros. | Estilização leve (olhos e cabeça um pouco maiores) é provável, mas não verificada. Evitar proporções de mangá ou chibi. |
| Altura relativa | Perfis padrão dão Lyara com 94% da altura de Caelan. As pranchas mostram 85 a 90%. | Aprovado: Caelan 180 cm, Lyara 160 cm (88,9%) (decisão 28). |
| Roupa | Camadas por peça: tronco, mangas, calças, calçados, acessórios, avental, botas. | Combina com a divisão em peças do EDM-ART-005. Para NPCs, pedir **peças trocáveis sobre o mesmo corpo**, não roupas inteiras únicas. |
| Cabelo | Mechas em camadas (volume → forma → fios), descritas por dados, com tranças; por cima, centenas de cartões transparentes de fios. | **O pedido de volumes estilizados é atendido desligando as camadas de fios e de cartões.** A trança lateral de Lyara exige um penteado novo, mas o recurso existe. |
| Material | PBR do three.js com contorno, cores lisas por peça e quase nenhuma textura de imagem. | **A aparência "pintada à mão" não existe hoje.** Exige texturas pintadas por peça ou um shader de pincelada. É a maior lacuna entre a arte e o motor. |
| Boca e rosto | Cinco formas de boca, piscar, olhar, sorriso, gestos e emoção em camadas. | Os visemas do EDM-ART-005 cabem sem perda (ver o LEIA-ME de lá). |
| Tamanho | O personagem de exemplo tem cerca de 4,7 MB. | Medir no celular antes de planejar muitos NPCs na mesma cena. |

## Pedidos para os próximos briefings ao Gemini

1. **Uma prancha canônica anexada a todo pedido** de personagem. Imagem gerada não mantém o mesmo
   personagem sozinha (ver as divergências registradas nos EDM-ART-003 e 004).
2. **Escala explícita:** vistas ortográficas com régua de altura e os personagens lado a lado.
3. **Sem texto longo dentro da imagem.** O gerador inventa palavras (EDM-ART-002). Títulos curtos bastam.
4. **NPCs dentro dos três corpos existentes** na primeira rodada, variando rosto, cabelo, cor e peças.
   Idade e porte fora disso devem vir marcados como "exige corpo novo".
5. **Materiais desenhados como pintura sobre forma simples:** pinceladas e gradientes que caibam numa
   textura, não relevo fino que exija geometria.
6. **Um motivo ornamental próprio** no lugar da grega (EDM-ART-001 e 002): as famílias 01 e 04 do
   EDM-ART-006B, combinadas nos frisos longos.
7. **Nível técnico pré-industrial** (decisão 30): engrenagens, bombas manuais, roscas, válvulas artesanais
   e instrumentos de medição valem, desde que pareçam feitos à mão. Nada com aparência industrial atual,
   nada de eletricidade, motor a combustão ou peça de produção em massa. A tecnologia das Âncoras é outra
   categoria e fica em aberto.

## Prova de conceito de personagem

A direção executiva escolhe **Lyara**, como sugeriu a direção de enredo: cabelo curto com trança, lenço e
colete testam de uma vez as partes mais difíceis. Os critérios de medição são os do relatório integrado
(fidelidade de rosto e silhueta, expressões, deformação, materiais, tamanho do arquivo, desempenho no
computador e no celular, esforço de produção, reaproveitamento). Começa só depois do teste do greybox.
