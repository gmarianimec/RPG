# ENTRE DOIS MUNDOS
## Masterplan de concepção — Game Vision, World Bible, Narrative Bible e Game Design Document

**Versão:** 1.0 — consolidação do material desenvolvido até 12/12/2026  
**Autor do projeto:** Gustavo Mariani  
**Título de trabalho:** Entre Dois Mundos (provisório)  
**Estado:** pré-produção conceitual; sem protótipo executado em engine ou validação com jogadores  
**Finalidade:** transferência de contexto para outra IA ou colaborador, permitindo continuidade sem reiniciar o processo criativo.

---

## 0. Como interpretar este documento

Este material consolida a evolução do projeto, não é uma transcrição integral da conversa. Em caso de conflito entre versões, prevalece a direção mais recente. Nenhum sistema foi implementado ou testado em uma engine até o momento. As sabatinas realizadas foram revisões editoriais sob diferentes perspectivas, não avaliações de agentes independentes, pesquisas de mercado ou playtests.

### Classificação das decisões

- **[D] Direção aprovada:** escolha explicitamente acolhida pelo autor ou núcleo narrativo que ele aprovou.
- **[B] Base de trabalho:** desenvolvimento proposto e utilizado nas etapas seguintes; sujeito a refinamento, sem pressupor aprovação individual de cada detalhe.
- **[H] Hipótese:** ideia, nome, sistema, escopo ou solução ainda não validada.
- **[P] Pendente:** questão relevante ainda aberta.

O objetivo é preservar o conceito central, mas não blindar propostas secundárias contra críticas. Não confundir avanço de documentação com progresso de implementação. Evitar ampliar o escopo antes de validar a experiência jogável. Não presumir que este projeto seja o mesmo RPG de coleção de criaturas Brumar, discutido em outras ocasiões: o conceito atual nasceu de uma folha em branco e não exige criaturas colecionáveis.

## 1. Resumo executivo / pitch

**[D] Dois mundos, uma história esquecida e uma decisão que a humanidade precisa enfrentar novamente.**

Há milhares de anos, dois grandes grupos de povos habitavam um único mundo. Séculos de conflitos os levaram à iminência da destruição mútua. Após tentativas de conciliação, seus líderes aceitaram uma solução extrema: dividir a própria realidade em dois domínios que ocupam espaços correspondentes, mas não interagem normalmente. A decisão encerrou a guerra e preservou a sobrevivência das civilizações, ao custo da separação de famílias, territórios e culturas. Seus descendentes desenvolveram sociedades independentes e transformaram os acontecimentos ancestrais em mitos e tradições religiosas.

A aventura começa quando um jovem de uma pequena comunidade encontra uma ponte de pedra que inexplicavelmente surgiu sobre um rio. Ao atravessá-la, encontra uma jovem de outra realidade, para quem aquela ponte sempre existiu. Juntos, descobrem que a fronteira entre os mundos está enfraquecendo e que a convergência ameaça cidades, ecossistemas e populações. Enquanto diferentes forças políticas defendem os interesses de seus povos, os protagonistas exploram ambas as realidades, constroem relações e investigam a origem compartilhada. Convencidos de que podem evitar o erro dos ancestrais, descobrem uma verdade perturbadora: aqueles que dividiram o mundo também tentaram preservar a coexistência e enfrentaram um dilema semelhante.

No desfecho, os protagonistas compreendem que, embora a convivência entre os povos seja possível, a convergência física descontrolada ameaça a existência de ambos. Precisam repetir parcialmente a decisão ancestral, separando novamente as realidades, mas preservando parte das conexões, da memória histórica e das relações que construíram. A vitória tem perdas irreversíveis, inclusive lugares queridos e a separação dos protagonistas. Na cena final, ambos retornam à ponte onde se conheceram, cada um em seu mundo. Não podem se ver, mas um sinal transmitido por sinos ancestrais permite reconhecer a presença do outro. Não sabemos se algum dia voltarão a se encontrar. A história se repete, mas não exatamente da mesma forma.

### Identidade em uma frase

Descobrir dois mundos extraordinários, aprender a amar ambos e compreender que nem tudo poderá ser preservado.

### Tema central

**A história pode se repetir sem que o futuro precise ser igual ao passado.**

A obra investiga como pessoas de gerações distintas enfrentam dilemas semelhantes, por que decisões históricas que parecem equivocadas podem ter sido sacrifícios necessários e de que forma conhecimento e cooperação podem reduzir as consequências de escolhas inevitáveis.

### O diferencial esperado

O jogador aprende a aproximar os mundos através das próprias mecânicas do jogo. No final, utiliza o que aprendeu para separá-los sem destruir completamente seus vínculos. O sistema de jogo deve preparar o desfecho emocional, em vez de existir paralelamente ao roteiro.

---

# PARTE I — GAME VISION

## 2. Referências e aprendizados

A direção criativa solicitada pelo autor é uma combinação de **Chrono, Final Fantasy e O Senhor dos Anéis**, preservando aprendizados de Zelda e Pokémon quando contribuírem para o projeto. Não copiar personagens, universos, símbolos ou sistemas integralmente.

| Referência | Aprendizado incorporado |
|---|---|
| O Senhor dos Anéis | Mundo que existe antes e depois do protagonista; história, mitologia, idiomas, culturas, conflitos e consequências permanentes; importância de indivíduos comuns; esperança sem eliminar o sofrimento. |
| Chrono Trigger | Ritmo compacto, baixa dependência de grinding, consequências observáveis, sinergia entre personagens, habilidades combinadas, batalhas contextualizadas e missões secundárias significativas. |
| Chrono Cross | Realidades distintas, identidade, relações causais e questionamentos existenciais; evitar repetir o multiverso de versões alternativas de pessoas. |
| Final Fantasy VI | Elenco relevante, antagonismo, transformação do mundo e construção de civilizações. |
| Final Fantasy VII | Integração entre lei fundamental do universo, sociedade, política, economia e conflito; personalização e liberdade estratégica. |
| Final Fantasy IX | Identidade cultural, direção artística e personagens com dilemas existenciais. |
| Final Fantasy X | Relações emocionais, sacrifício, combate por turnos com ordem visível e progressão que valoriza funções complementares. |
| Zelda | Exploração por curiosidade, progressão qualitativa, regras consistentes, soluções alternativas, reutilização de regiões e interação ambiental. |
| Pokémon | Aprendizado acessível, composição de equipe, afinidades e satisfação da progressão; não implica captura de criaturas neste jogo. |

As análises anteriores dessas franquias inspiraram os princípios de design; não são estudos causais de sucesso comercial e não devem ser tratadas como evidência estatística.

## 3. Experiência emocional

A hierarquia proposta é qualitativa, não uma medição psicológica:

1. Curiosidade: existe algo que ainda não compreendo.
2. Encantamento: desejo conhecer e permanecer neste mundo.
3. Pertencimento: importo-me com essas pessoas e lugares.
4. Inquietação: talvez a realidade não seja aquilo que parece.
5. Melancolia e esperança: nem tudo poderá ser preservado, mas a jornada terá significado.

A narrativa não deve ser permanentemente sombria. A tragédia precisa ser precedida por felicidade, convivência, descoberta e humor. O contraste entre o cotidiano e a perda é fundamental.

### Pilares de design [B]

- **Profundidade histórica:** o mundo tem uma história independente da aventura.
- **Envolvimento emocional:** personagens e relações dão significado ao conflito.
- **Causalidade:** ações anteriores produzem consequências perceptíveis.
- **Descoberta:** a curiosidade desbloqueia conhecimento e novas capacidades.
- **Profundidade estratégica:** cooperação e complementaridade são mais relevantes que força individual isolada.

Toda nova proposta deve contribuir para pelo menos um pilar, preferencialmente mais de um. Uma mecânica pode ser interessante isoladamente e ainda assim não pertencer ao jogo.

## 4. Formato e escopo do produto

| Dimensão | Direção atual |
|---|---|
| Gênero | RPG narrativo de fantasia épica, aventura e exploração |
| Plataforma/engine | Não definida |
| Modo | Single-player; dois protagonistas controláveis [B] |
| Representação | **3D integral estilizado**: personagens e cenários tridimensionais [B]; substitui a proposta anterior de pixel art/HD-2D |
| Arte | 3D pictórico, texturas com aparência pintada à mão, não fotorrealista |
| Câmera | Exploração elevada em três quartos, rotação controlada; enquadramentos próximos e cinematográficos quando apropriado |
| Mundo | Semiaberto, regiões delimitadas e interconectadas; não exigir um mundo aberto gigantesco |
| Combate | Turnos com ordem dinâmica, sinergias, posicionamento e intenção inimiga [H] |
| Progressão | Novas capacidades, conhecimento, especializações e evolução de atributos [H] |
| Campanha | Duração total não definida; referências anteriores de 25–35 h de campanha eram genéricas, não compromisso deste projeto |
| Final | Desfecho central agridoce, com perdas permanentes; variações de epílogo ainda abertas |

A escolha do 3D foi feita por seu potencial de imersão, expressividade e representação da convergência, apesar do maior custo de produção. Não existe ainda evidência de que a qualidade visual desejada seja viável com os recursos disponíveis.

### O que evitar

Mapas vazios, conteúdo repetitivo, grinding obrigatório, exposição excessiva de mitologia, personagens que só servem ao roteiro, antagonistas sem motivação, mundos moralmente binários, magia capaz de solucionar qualquer problema, finais que anulam as perdas, sistemas excessivos e exploração reduzida a alternar mapas para contornar obstáculos.

---

# PARTE II — WORLD BIBLE

## 5. Cosmologia e natureza da realidade

### 5.1. O mundo primordial

[B] Originalmente existia um único mundo. Nesse universo, o espaço possui uma propriedade natural extraordinária: pode ser dobrado, conectado e separado. Os antigos não criaram essa propriedade; aprenderam a utilizá-la.

As **Passagens** conectavam regiões distantes. Uma pessoa poderia atravessar uma estrutura localizada em uma cidade e sair em outro território, sem percorrer a distância geográfica entre eles. Elas favoreceram comércio, conhecimento, deslocamento e prosperidade. Também alteraram o equilíbrio de poder entre os povos.

A natureza última dessa propriedade pode permanecer misteriosa. O funcionamento observável deve ser simples, consistente e previsível. Evitar explicações pseudocientíficas ou recorrer novamente a uma “ressonância” abstrata que explique tudo.

### 5.2. O que foi dividido

[B] A matéria não foi duplicada; o espaço foi reorganizado. Os dois domínios receberam partes distintas do patrimônio material, dos territórios e da população do mundo original. Não existem versões alternativas da mesma pessoa, nem cópias da mesma construção criadas pela Ruptura.

A divisão exigiu concessões, deslocamentos populacionais e abandono de territórios ancestrais. Cada mundo passou a se desenvolver independentemente, em domínios espaciais separados, com regiões que possuem correspondência entre si.

**[P]** Ainda é necessário detalhar como a reorganização criou dois domínios habitáveis sem duplicação de matéria, como se estabelece sua correspondência espacial e o que ocorre com a matéria deslocada em colisões. Não inventar uma resposta complicada apenas para fechar o documento. A lei ficcional deve ser suficiente para prever as consequências que aparecem no jogo.

### 5.3. As dez leis fundamentais — Constituição do Universo v1.0

| Lei | Regra de trabalho |
|---|---|
| I — Dualidade | Existem dois mundos derivados de uma realidade primordial. Não utilizar infinitos universos como recurso narrativo. |
| II — Singularidade | Cada indivíduo possui uma única existência. A morte é irreversível; não há substituição por outra versão da pessoa. |
| III — Temporalidade | O tempo transcorre simultaneamente nos dois mundos. Não há viagem temporal ou alteração do passado. |
| IV — Conservação | Passagens transportam matéria; não criam cópias. |
| V — Correspondência | Determinados territórios possuem conexões espaciais entre os domínios. |
| VI — Travessia | A passagem de matéria exige uma conexão suficientemente aberta e estável. |
| VII — Exclusividade | Durante uma colisão, duas estruturas materiais não podem ocupar a mesma posição física. |
| VIII — Irreversibilidade | Fechar uma passagem não recupera aquilo que já foi destruído. |
| IX — Interdependência | A estabilidade da separação depende do funcionamento coordenado das Âncoras nos dois mundos. |
| X — Limitação | Estruturas correspondentes podem transmitir sinais limitados mesmo quando uma passagem material está fechada. |

As leis são regras ficcionais de trabalho, não uma teoria física real. Uma exceção só é admissível se derivar de regra estabelecida, tiver custo e for antecipada pelo jogo.

## 6. História ancestral: a Grande Ruptura

### 6.1. Causa da guerra

[B] O controle das Passagens provocou disputas comerciais e territoriais e agravou conflitos históricos relacionados a terras, recursos e segurança. Fronteiras e barreiras naturais já não ofereciam a mesma proteção. Ao longo de gerações, formaram-se duas grandes coalizões, ambas desconfiadas de que a outra pudesse utilizar as Passagens para exercer domínio.

O dilema é de segurança: nenhum lado deseja abrir mão unilateralmente do controle enquanto o adversário ainda o detém. Ações interpretadas como defensivas por uma coalizão parecem ofensivas à outra. A destruição das estruturas não resolveria definitivamente o problema, pois a propriedade natural das Passagens permite seu restabelecimento.

Não foi uma guerra inevitável desde a origem, nem uma luta entre povos bons e maus. O agravamento das hostilidades tornou a paz cada vez mais difícil. Escassez de recursos e disputas por territórios culturalmente importantes podem atuar como agravantes.

### 6.2. Os viajantes ancestrais

[B] Dois indivíduos provenientes das coalizões adversárias conheceram-se durante a guerra, desenvolveram uma relação profunda, estabeleceram alianças, enfrentaram forças interessadas na continuidade do conflito e buscaram uma solução de coexistência.

Descobriram que a mesma propriedade natural que conecta espaços permite isolá-los da realidade comum. Diante do fracasso das tentativas de paz duradoura, apresentaram a separação da realidade como alternativa extrema às lideranças sobreviventes.

A Ruptura foi uma decisão negociada por lideranças, possibilitada pelos viajantes; não uma escolha unilateral feita por dois aventureiros em nome de toda a humanidade. Não presumir consentimento universal: houve vítimas, oposição e deslocamentos.

Para realizar a separação, construíram uma rede de estruturas denominadas provisoriamente **Âncoras**. Os dois viajantes permaneceram em lados diferentes e nunca mais se encontraram. Com o passar dos séculos, cada sociedade preservou a memória de um deles, distorcendo ou esquecendo a história do outro.

**[P]** Os nomes, personalidades, biografias, relação exata entre os viajantes, eventos decisivos da guerra, conteúdo do acordo e razão operacional para o último recurso ainda precisam de desenvolvimento. O dilema de segurança é uma causa plausível, mas não prova sozinho que todas as alternativas menos extremas eram inviáveis.

### 6.3. Cronologia de trabalho

| Era | Acontecimento |
|---|---|
| I — Origens | Formação das civilizações e descoberta das propriedades do espaço. |
| II — Passagens | Prosperidade, comércio e intercâmbio cultural. |
| III — Disputas | Competição por territórios, recursos e controle das conexões. |
| IV — Grande Guerra | Formação das coalizões, hostilidades prolongadas e tentativas fracassadas de paz. |
| V — Grande Ruptura | Os viajantes viabilizam a separação da realidade. |
| VI — Esquecimento | Desenvolvimento independente; história transforma-se em mitologia. |
| VII — Vestígios | Degradação das Âncoras; fenômenos raros geram lendas. |
| VIII — Convergência | Aventura principal; redescoberta da origem comum. |
| IX — Segunda Ruptura | Nova separação preserva canais limitados de contato. |
| X — Reencontro | Futuro possível, não garantido; fora do período principal do jogo. |

Nenhuma data absoluta, duração exata da guerra ou quantidade de milênios foi consolidada.

## 7. Âncoras, Passagens e convergência

### 7.1. Âncoras [B]

Estruturas ancestrais que fixam a separação espacial. Cada uma possui uma estrutura correspondente no outro mundo. Não são fontes infinitas de energia, nem artefatos capazes de qualquer feitiço.

Funções específicas:

- **Separar:** impedir interação física entre os domínios.
- **Conectar:** viabilizar travessias localizadas e controladas.
- **Estabilizar:** impedir que uma conexão se amplie até uma colisão.

As Âncoras formam uma rede interdependente. A falha de uma aumenta a carga suportada pelas demais. A quantidade, localização, capacidade, fonte de manutenção e regras operacionais detalhadas estão em aberto. O modelo de seis Âncoras anteriormente desenhado era apenas ilustrativo.

| Estado | Consequência | Intervenção conceitual |
|---|---|---|
| Degradada | Sons e manifestações temporárias | Reparação local |
| Rompida | Passagens involuntárias e sobreposição | Intervenção coordenada em ambos os mundos |
| Colisão consolidada | Deslocamentos e destruição física | Estabilizar; não recuperar automaticamente o que foi perdido |

### 7.2. Por que agora?

[B] As instruções originais de manutenção perderam-se ou fragmentaram-se com o isolamento. Procedimentos tornaram-se rituais religiosos; instruções foram reinterpretadas como textos sagrados; algumas estruturas foram abandonadas, soterradas ou destruídas. O sistema permaneceu funcional apesar da degradação acumulada por séculos.

[H] Pouco antes do início do jogo, uma enchente danifica um antigo santuário nos Vales de Auren, que abrigava uma Âncora essencial. O dano desencadeia uma reação em cadeia. A ponte encontrada por Caelan é sintoma da crise, não sua causa.

A causa mais recente da convergência é a degradação das Âncoras, não a reativação de uma rede industrial de ressonância. Reativação ou intervenções imprudentes podem agravar localmente o fenômeno, mas não devem substituir a causa estabelecida sem revisão.

### 7.3. Quatro estágios

| Estágio | Fenômeno | Papel emocional e mecânico |
|---|---|---|
| I — Vestígios | Sons, sombras e manifestações breves; sem interação material relevante | Curiosidade e mistério |
| II — Passagens | Conexões localizadas permitem trânsito de pessoas e objetos | Descoberta e exploração |
| III — Sobreposição | Estruturas dos domínios interagem fisicamente; deslocamentos e alterações ambientais | Inquietação, possibilidades e risco |
| IV — Colisão | Interação destrutiva persistente; perdas materiais irreversíveis | Consequência, urgência e sacrifício |

Os estágios podem variar de região para região. A relação entre avanço narrativo e progressão da instabilidade será definida em design; não existe ainda um cronômetro global obrigatório.

### 7.4. Comunicação limitada

Estruturas ancestrais correspondentes podem transmitir pequenas vibrações/sinais quando não existe abertura suficiente para passagem material. A regra será ensinada cedo, através de sinos e enigmas de comunicação remota. Não permitir ataques físicos, teletransporte ou transporte de objetos através de uma conexão fechada.

[P] Limites de transmissão, alcance, codificação e condição de funcionamento ainda precisam ser definidos. Se pulsos podem ser codificados, comunicação simbólica mais sofisticada é potencialmente possível; não impor artificialmente uma proibição absoluta sem uma razão. O importante para o final é impedir reencontro físico nas condições conhecidas, não negar toda possibilidade futura de diálogo.

### 7.5. Por que não basta reunir os mundos?

Os dois domínios desenvolveram cidades, populações, ecossistemas e relevos próprios. Uma região agrícola pode corresponder a uma cordilheira densamente ocupada na outra realidade. A convergência descontrolada não restaura o mundo primordial: faz estruturas incompatíveis disputar o mesmo espaço.

O jogador pode estabilizar regiões, coordenar evacuações e impedir certas colisões. Nas condições da crise, não há tempo nem capacidade para reorganizar integralmente os dois mundos. A nova separação é necessária para evitar uma destruição maior, ainda que os povos consigam estabelecer paz.

[P] Demonstrar ao jogador por que reparar convencionalmente toda a rede ou adotar uma reunificação gradual não é viável antes do colapso. A irreversibilidade de danos já ocorridos, sozinha, não prova que um reparo global seja impossível. A solução precisa ser mostrada em testes, fracassos e limitações antes do clímax.

## 8. Os dois mundos

Todos os nomes próprios desta seção são provisórios. As diferenças culturais decorrem de condições materiais e históricas; não são atributos biológicos, morais ou universais dos habitantes. Os mundos devem ser igualmente fascinantes e possuir diversidade interna.

### 8.1. Visão comparativa

| Dimensão | Elyndor — continuidade | Vaelora — transformação |
|---|---|---|
| Geografia | Grandes rios, vales férteis, florestas e planícies | Montanhas, desfiladeiros, mares interiores e arquipélagos |
| Economia | Agricultura, artesanato, comércio terrestre e fluvial | Navegação, mineração, engenharia e comércio marítimo |
| Organização | Reinos, cidades antigas e comunidades autônomas | Cidades-estado, ligas comerciais e confederações |
| Conhecimento em destaque | Medicina, botânica, história, construção e conservação | Astronomia, navegação, mecânica, matemática e hidráulica |
| Tendência cultural | Preservação, vínculo territorial e continuidade | Adaptação, experimentação e valorização do conhecimento |
| Virtude / fragilidade | Estabilidade / resistência à mudança | Adaptabilidade / subestimação de consequências |
| Atmosfera | Pertencimento, conforto, nostalgia | Movimento, descoberta, encantamento |

### 8.2. Elyndor

Sociedades desenvolvidas em grandes bacias hidrográficas. A fertilidade dos solos e a disponibilidade de água e florestas permitiram comunidades relativamente estáveis, com cidades construídas sobre fundações antigas e rotas comerciais seguindo rios. Instituições religiosas preservam parte da história e dos conhecimentos. O vínculo com a terra ancestral é importante: abandonar uma comunidade pode significar perder parte da própria identidade.

Contradições: poder hereditário, distribuição desigual da prosperidade, disputas territoriais, desconfiança de estrangeiros e instituições que preservam conhecimentos enquanto limitam determinadas investigações. Não reduzir Elyndor a um mundo rural ou conservador: criar centros científicos inovadores, cidades cosmopolitas e grupos que questionam tradições.

| Região | Características e função narrativa |
|---|---|
| Vales de Auren | Região agrícola, moinhos, rios, estradas antigas e pequenas comunidades; origem de Caelan; conforto e pertencimento. |
| Floresta de Elaris | Floresta milenar, ruínas pré-históricas aos registros locais, conhecimento medicinal e tradições próprias; encantamento e mistério. |
| Valthera | Capital do maior reino, comércio, religião e disputas entre aristocracia, comerciantes e instituições; grandiosidade e política. |
| Terras de Orven | Fronteira, fortalezas abandonadas, comunidades autônomas e conflitos históricos; isolamento e inquietação. |

### 8.3. Vaelora

Condições montanhosas e territórios fragmentados dificultaram grandes sociedades agrícolas, estimulando engenharia, irrigação, navegação e intercâmbio comercial. Cidades construídas em diferentes níveis adaptam-se ao relevo. Engenheiros, artesãos, navegadores e estudiosos possuem prestígio. Em muitos centros urbanos, a capacidade de transformação é valorizada.

Contradições: desigualdade entre centros comerciais e regiões extrativas, apropriação institucional de conhecimento, riscos impostos a populações vulneráveis e competição econômica. Incluir comunidades conservadoras, tradições marítimas antigas e grupos que rejeitam tecnologias. Não equiparar desenvolvimento técnico a superioridade moral.

| Região | Características e função narrativa |
|---|---|
| Arvenna | Cidade construída em terraços, próxima de uma Passagem ancestral; aquedutos, canais, oficinas, mercados e jardins; origem de Lyara. |
| Arquipélago de Saren | Ilhas comercialmente independentes, pescadores, navegadores e mercadores; liberdade e aventura. |
| Thalassar | Centro científico e político, observatórios, bibliotecas e estudos das Passagens; inteligência e ambição. |
| Cordilheira de Kharan | Mineração e recursos materiais; comunidades em condições difíceis; resistência e conflito social. |

### 8.4. Correspondência geográfica [H]

| Elyndor | Vaelora | Possibilidade narrativa/mecânica |
|---|---|---|
| Vales de Auren | Arvenna | Origens dos protagonistas e primeira travessia; comparação de usos da água. |
| Floresta de Elaris | Arquipélago de Saren | Ecossistemas incompatíveis e possibilidades de exploração. |
| Terras de Orven | Cordilheira de Kharan | Ruínas, disputas por recursos e conflitos regionais. |
| Valthera | Thalassar | Confronto político e intelectual entre grandes centros de poder. |

Não existe mapa definitivo, escala estabelecida, coordenadas ou geometria aprovada. O esboço anterior servia para ilustrar a correspondência, não para fixar a distribuição dos continentes. Nem toda montanha ou rio possui equivalente exato.

### 8.5. Forças políticas provisórias

| Instituição | Origem | Interesse inicial |
|---|---|---|
| Coroa de Valthera | Elyndor | Preservação dos territórios e estabilidade política. |
| Ordem dos Guardiões | Elyndor | Restauração das fronteiras ancestrais. |
| Comunidades Livres de Orven | Elyndor | Defesa da autonomia regional. |
| Conselho de Thalassar | Vaelora | Compreensão e controle das Passagens. |
| Liga Marítima de Saren | Vaelora | Novas oportunidades comerciais. |
| Federação de Kharan | Vaelora | Defesa dos recursos e dos interesses regionais. |
| Os Peregrinos | Ambos | Cooperação entre as realidades. |

Essas forças não representam posições homogêneas de todos os habitantes. Há dissidentes e alianças transversais. A existência, liderança e trajetória concreta dos Peregrinos ainda não foram definidas.

## 9. Religião, mitologia e construção cultural

### 9.1. Tradição dos Guardiões — Elyndor

Segundo a tradição dominante, uma figura conhecida como **O Guardião** teria salvado seu mundo de forças externas e estabelecido fronteiras que jamais deveriam ser violadas. A tradição valoriza a vida, a memória dos antepassados e a proteção de lugares sagrados. Alguns templos foram construídos sobre Âncoras; determinados rituais conservam parte da manutenção ancestral sem que seu propósito seja plenamente conhecido.

### 9.2. Tradição da Travessia — Vaelora

Uma figura conhecida como **A Navegante** teria conduzido seu povo através de uma era de destruição, descobrindo um lugar onde a civilização poderia ser reconstruída. A narrativa valoriza conhecimento, coragem, exploração e adaptação. Estruturas antigas são interpretadas como instrumentos deixados pela Navegante, e certas instituições defendem sua investigação.

### 9.3. Três versões da história

| Acontecimento | Elyndor acredita | Vaelora acredita | Verdade dos autores |
|---|---|---|---|
| Origem | Seu mundo foi protegido por uma entidade/figura divina | Seu mundo foi descoberto ou conquistado pelos ancestrais | Ambos derivam de uma realidade comum. |
| Guerra | Resistência a forças invasoras | Resistência a forças opressoras | Ambos os lados cometeram injustiças; não eram blocos morais homogêneos. |
| Herói | Guardião, salvador e protetor | Navegante, fundadora e libertadora | Os dois viajantes agiram juntos. |
| Ruptura | Proteção sobrenatural | Conquista extraordinária dos antigos | Acordo desesperado de paz. |
| Cerimônias | Proteção contra forças externas | Preservação da ordem natural | Remanescentes da operação e manutenção das Âncoras. |

Os heróis não eram deuses, nem reencarnações dos protagonistas atuais. Eram pessoas que se tornaram extraordinárias pelas circunstâncias.

Evidências de origem comum: raízes linguísticas, símbolos, histórias infantis, expressões, melodias, ruínas e mecanismos complementares. A cultura deve possuir conteúdo independente da Grande Ruptura; nem toda festa, tradição ou arquitetura precisa ser uma pista do mistério.

[P] Criar famílias linguísticas coerentes e revisar nomes genéricos de fantasia (Elyndor, Vaelora, Caelan, Lyara e demais topônimos). Desenvolver costumes originais, diversidade de povos, economia, calendário, ritos funerários, culinária, conflitos próprios e história após a separação.

---

# PARTE III — NARRATIVE BIBLE

## 10. Personagens

### 10.1. Caelan [B/H]

- Nome provisório, protagonista de Elyndor; jovem dos Vales de Auren.
- Trabalha com conservação/inspeção de caminhos, pontes e estruturas locais.
- Desejo inicial: construir uma vida estável e preservar os vínculos com sua comunidade.
- Maior medo: perder pessoas, lugares e a identidade associada ao lar.
- Virtude inicial: lealdade; defeito: resistência ao desconhecido.
- Convicção inicial: algumas coisas devem permanecer como são.
- Aprendizado final: aceitar mudanças e perdas que não pode impedir.
- Especialidade mecânica de trabalho: estruturas, exploração, proteção e controle de adversários.
- Hipótese para evitar arquétipo: deseja partir e conhecer o mundo, mas sente obrigação moral de permanecer com a família/comunidade.
- Hipótese recente: o moinho da aldeia pertence à sua família e representa parte de sua infância. Pode introduzir tarefas, vizinhos e vínculos antes de sofrer os efeitos da convergência.

### 10.2. Lyara [B/H]

- Nome provisório, segunda protagonista de igual importância, natural de Arvenna (Vaelora).
- Jovem aprendiz de engenharia, interessada em mecanismos e Passagens ancestrais.
- Desejo inicial: explorar, descobrir e realizar seu potencial.
- Maior medo: ser impedida de desenvolver suas capacidades.
- Virtude inicial: curiosidade; defeito: impulsividade.
- Convicção inicial: sempre existe uma solução melhor.
- Aprendizado final: aceitar limitações e compreender que nem tudo pode ser resolvido como deseja.
- Especialidade mecânica de trabalho: investigação, mecanismos, estabilização de conexões, ataques técnicos e suporte.
- Hipótese para evitar arquétipo: apesar da curiosidade e do desejo de inovação, possui vínculo profundamente conservador com a família e suas tradições.

Ambos podem aprender novas capacidades ao longo da jornada. Não são escolhidos por nascimento, profecia, linhagem divina ou reencarnação. A capacidade de agir deriva de conhecimentos, mobilidade, alianças e experiências, e deve ser acessível em princípio a outros indivíduos.

### 10.3. Relação central

Caelan e Lyara se encontram na primeira travessia. Cada um reconhece seu próprio mundo e estranha a paisagem do outro. Desenvolvem confiança, humor, divergências e admiração, através de convivência e desafios compartilhados.

A relação é o centro emocional da aventura; pode se tornar romântica, mas isso não foi decidido. Deve funcionar como relação humana mesmo sem a cosmologia. Evitar que cada um exista apenas como representante de uma filosofia cultural.

Sua separação final deve ser consequência de responsabilidades voluntariamente assumidas, e não de uma proibição mágica ligada ao mundo de nascimento. Antes do fechamento definitivo, poderiam ficar juntos, mas isso implicaria abandonar pessoas ou compromissos essenciais. Precisamos construir essa escolha de modo convincente e eliminar alternativas óbvias (por exemplo, substituição de ambos por outros operadores ou reunião depois do fechamento).

### 10.4. Companheiros possíveis [H]

| Papel preliminar | Origem provável | Motivação / conflito |
|---|---|---|
| Guardião religioso | Elyndor | Proteger tradições; descobrir que elas preservam apenas parte da verdade. |
| Militar | Vaelora | Proteger seu povo; questionar ordens e lealdade. |
| Historiadora | Elyndor | Reconstruir a história; lidar com consequências da verdade. |
| Sobrevivente de convergência | Região afetada | Encontrar pertencimento após perda da identidade territorial. |

Esses papéis são sementes anteriores, não elenco fechado. Alguns companheiros podem abandonar temporária ou permanentemente o grupo por discordâncias legítimas. Quantidade de personagens jogáveis e composição final da equipe ainda abertas. O protótipo trabalha com dois.

### 10.5. Antagonismo [H]

Direção preferencial após a última sabatina: um antagonista que compreende antes dos protagonistas que uma nova separação será necessária. Pode ser pesquisador, dirigente ou responsável por uma infraestrutura crítica, respeitado por parte da população. Considera um desperdício investir na aproximação entre os povos e na preservação de conexões, diante da urgência da crise.

Sua tese: os antigos já tentaram coexistir; quanto mais tempo se perde procurando uma solução perfeita, maior será a destruição.

Ele está parcialmente correto sobre a necessidade da separação, mas erra ao considerar irrelevante a maneira como ela será realizada. Pode aceitar sacrificar territórios e interesses de populações em nome de um resultado imediato e seguro. O jogador deve compreender seus motivos, sem ser obrigado a concordar com seus métodos.

Uma proposta anterior enfatizava um dirigente que buscava controlar seletivamente a convergência em favor de sua própria civilização. Pode inspirar uma facção secundária, mas não é a versão preferencial atual do antagonista central.

Não há nome, biografia, aparência, vínculo pessoal ou trajetória concreta aprovados. A oposição pode existir nos dois mundos. Derrotar o antagonista não resolve automaticamente a incompatibilidade física entre eles.

## 11. Estrutura narrativa provisória

### Abertura — A Ponte dos Sinos

O jogador conhece a rotina de uma pequena aldeia de Elyndor. Pessoas, caminhos, o moinho, o comércio e a paisagem devem tornar o lugar familiar. Há uma antiga lenda sobre sinos ouvidos na floresta, apesar de não haver edifício que os explique.

Após uma tempestade/enchente, Caelan encontra uma ponte de pedra sobre um rio. Ela é antiga, desgastada e possui inscrições desconhecidas, embora não estivesse ali antes. Ao atravessar, encontra Lyara. Para ela, a ponte sempre existiu; o caminho do outro lado é que não deveria estar ali. O encontro começa como mistério, não como missão para salvar o universo.

**Nota de consistência:** a ponte que aparece pertence a Vaelora e se torna acessível pela Passagem. Não presumir duas cópias da mesma ponte. Se o final exigir dois pontos de acesso ou dois sinos, devem ser estruturas distintas e correspondentes, conforme a lei de singularidade/conservação. A cenografia exata ainda está em aberto.

### Cinco atos [H]

| Ato | Faixa indicativa | Desenvolvimento |
|---|---|---|
| I — O mundo conhecido | 0–10% | Cotidiano, vínculo com o lar, vestígios e primeira travessia. |
| II — O outro lado | 10–30% | Encantamento, exploração de Vaelora, relações, aprendizado e formação do grupo. |
| III — A origem da Ruptura | 30–60% | Investigar ruínas e mitologias, descobrir a origem comum, conhecer interesses políticos. |
| IV — A impossibilidade da escolha | 60–85% | Aceleração da convergência, perdas concretas, conflitos de lealdade e verdade sobre os viajantes. |
| V — O mundo que permanecerá | 85–100% | Entender a necessidade da separação, construir solução parcial, confronto final, sacrifícios e epílogo. |

As faixas são aproximações conceituais, não cronograma ou estrutura definitiva. A primeira descoberta do outro mundo deve ocorrer relativamente cedo, idealmente na primeira hora, sem sacrificar o vínculo inicial com o lar.

### Sequência de revelações

1. O sobrenatural não é mera superstição: existe outra realidade habitada.
2. Os mundos não existiram sempre separadamente: têm uma origem comum.
3. O Guardião e a Navegante não protagonizaram duas aventuras diferentes: viveram uma mesma jornada.
4. Ambos tentaram preservar a coexistência e acabaram aceitando a necessidade da separação. O jogador está repetindo o dilema que inicialmente acreditava poder evitar.

A quarta revelação deve ser a mais importante. Não depender exclusivamente da surpresa sobre a identidade dos heróis, que jogadores experientes podem antecipar.

### Arco filosófico

Admiração pelos ancestrais → questionamento de suas decisões → convicção de encontrar solução superior → descoberta de que tentaram algo semelhante → aceitação da necessidade de repetir parte de sua escolha → compreensão de que é possível mudar suas consequências.

### Ritmo e missões secundárias

Alternar tranquilidade, humor, descoberta, mistério, conflito e tragédia. Retornar a lugares anteriormente conhecidos para observar transformações. Usar missões secundárias para aprofundar personagens, revelar contradições históricas e modificar condições locais, não para inflar a duração.

Hipótese de evento intermediário: uma intervenção aparentemente benéfica em uma Âncora permite salvar pessoas, mas sobrecarrega parte da rede, produzindo consequências posteriores. Esse acontecimento deve respeitar as regras operacionais e não pressupõe a antiga explicação de ressonância.

## 12. Desfecho [D/B]

A convivência entre os povos pode ser conquistada, mas a sobreposição física descontrolada não pode ser mantida. O problema político original foi parcialmente superado; o problema físico criado pela história não desaparece.

| Primeira Ruptura | Segunda Ruptura |
|---|---|
| Separação para encerrar a guerra e impedir contato hostil. | Separação para impedir colisão destrutiva. |
| Forte desconfiança, isolamento deliberado e perdas. | Cooperação mais ampla, mitigação de perdas, sem garantia de consenso universal. |
| Conhecimento fragmentado e esquecimento. | Preservação deliberada da história compartilhada. |
| Contato residual não organizado ou praticamente inexistente. | Canais limitados de sinais deliberadamente preservados. |
| Reencontro inviável nas condições conhecidas. | Reencontro físico incerto, esperança aberta. |

A solução final deve ser conquistada através de conhecimentos, alianças, habilidades e testes desenvolvidos durante a aventura. Não introduzir poder novo de última hora, ressuscitar mortos ou restaurar tudo ao estado original. O protagonista não decide sozinho o destino das sociedades; atua como mediador e executor em uma solução coletivamente construída.

Possíveis custos: cidades destruídas, territórios perdidos, populações deslocadas, tradições transformadas, personagens que não sobrevivem e o lar de Caelan irreconhecível. Mortes e locais específicos não estão definidos.

### Cena final

Caelan e Lyara retornam aos arredores da ponte onde se conheceram, cada um em seu mundo. A conexão material está fechada. Um deles toca um sino ancestral. Após alguns segundos, ouve um sinal distante em resposta. Ambos reconhecem a presença do outro sem poder vê-lo ou atravessar. O tema musical retorna em arranjo melancólico. A tela escurece.

Não afirmar que a comunicação se torna impossível para sempre nem prometer reencontro. A mensagem não é fatalismo absoluto ou triunfo perfeito: a geração atual preservou algo que a anterior não conseguiu preservar.

---

# PARTE IV — GAME DESIGN DOCUMENT (CONCEITUAL)

## 13. A mecânica central: Entrelaçamento [H]

Nome de trabalho: **Entrelaçamento**. O jogador controla personagens que podem atuar juntos em um domínio ou separados entre os dois, cooperando mediante as propriedades das Passagens e das Âncoras.

A hipótese é combinar manipulação de fronteiras e cooperação remota, em vez de depender apenas de troca de cenário. A mecânica precisa ser divertida por si mesma, não apenas interessante como metáfora narrativa.

| Operação | Aplicação |
|---|---|
| Perceber | Observar vestígios, estruturas, perigos e caminhos do outro mundo em pontos de contato. |
| Comunicar | Transmitir sinais simples entre estruturas correspondentes. |
| Atravessar | Deslocar personagens e objetos por conexões materiais estáveis. |
| Estabilizar | Controlar uma conexão ameaçada, usando as capacidades locais da rede. |
| Selar | Fechar uma conexão perigosa, possivelmente perdendo acesso a áreas ou recursos. |

A percepção não é uma capacidade universal de ver através de qualquer parede; deve depender da condição local de contato. A comunicação não transfere matéria nem permite ataques diretos. As operações obedecem às mesmas leis ficcionais na narrativa e no gameplay.

### 13.1. Configurações de controle

- Juntos em Elyndor: exploração tradicional e combate em equipe.
- Juntos em Vaelora: descoberta de ambientes e culturas diferentes.
- Separados: alternância de controle entre Caelan e Lyara, cooperação remota e estado compartilhado do mundo.
- Áreas de convergência: interação física entre estruturas provenientes dos dois domínios.

Single-player, sem exigir multiplayer. Alternar personagens não reverte o tempo nem desfaz ações anteriores. Controle, câmera, cadência de alternância, estado de personagens fora da tela e passagem do tempo durante as trocas estão pendentes.

### 13.2. Exemplo de enigma — Estação de abastecimento ancestral

Uma estação construída antes da Ruptura foi dividida entre os domínios. Caelan encontra uma ponte móvel sem acesso ao mecanismo de acionamento. Lyara encontra o mecanismo correspondente em Vaelora. O jogador envia um sinal por um sino, alterna para Lyara, aciona o mecanismo e retorna a Caelan para estabilizar uma conexão e atravessar.

O exemplo original foi apresentado como demonstração interativa simplificada na conversa, não como código executável ou protótipo de engine. A sequência ensina ação independente, comunicação e estabilização. **Lacuna:** explicar se a atuação remota apenas sinaliza/aciona um mecanismo local correspondente ou se depende de uma conexão material aberta, para não violar a lei de transmissão limitada.

A ordem fixa desse enigma funciona como tutorial. Enigmas posteriores precisam oferecer decisões reais, soluções alternativas e combinações de regras, evitando repetir sempre a mesma sequência.

### 13.3. Capacidade local das conexões

[H] Cada conjunto regional de Âncoras possui capacidade limitada de manter Passagens materiais abertas. Exemplo didático: três conexões possíveis, mas somente duas permanecem abertas com segurança.

| Conexão | Benefício |
|---|---|
| Comercial | Transporte de alimentos e recursos. |
| Residencial | Evacuação de famílias ameaçadas. |
| Arqueológica | Acesso a ruínas e conhecimento. |

Com três conexões abertas, a rede entra em sobrecarga. O jogador pode alternar conexões, aceitar riscos ou priorizar uma atividade. Normalmente as decisões podem ser reversíveis; em situações críticas, deterioração e urgência podem tornar a escolha permanente.

[P] Verificar se existe um trade-off real. Se puder abrir e fechar livremente sem custo, risco ou limite temporal, não haverá decisão interessante. Não transformar o jogo inteiro em gestão de infraestrutura: usar a mecânica quando contribuir para exploração, combate ou narrativa. Capacidade e custos ainda não foram balanceados.

## 14. Core loop proposto

**Explorar → Investigar → Cooperar → Transformar → Evoluir → Desbloquear → Explorar novamente.**

| Etapa | Experiência |
|---|---|
| Explorar | Observar o mundo e seguir a curiosidade. |
| Investigar | Compreender problemas, vestígios e condições locais. |
| Cooperar | Escolher personagem, habilidade, caminho e condição de conexão. |
| Transformar | Superar obstáculos ou batalhas; observar consequências. |
| Evoluir | Adquirir conhecimento, habilidades, experiência e relações. |
| Desbloquear | Acessar novas regiões, soluções e usos de locais conhecidos. |

Escalas indicativas: 30 segundos para observar/decidir/agir; cinco minutos para um desafio; 30 minutos para investigar e transformar uma região; aproximadamente duas horas para uma revelação maior. São referências, não requisitos rígidos.

### Princípios de exploração

Mundo semiaberto de regiões densas; curiosidade ambiental em vez de excesso de marcadores; caminhos alternativos; capacidades novas que dão significado a lugares conhecidos; exploração narrativa e sistêmica combinadas. Recompensas podem ser conhecimento, encontros, possibilidades ou mudanças no mundo, não somente moedas e equipamento.

## 15. Sistema de combate — hipótese V0.1

Base proposta: combate por turnos em ambientes 3D, com encontros visíveis (sem encontros aleatórios obrigatórios), inspirado no CTB de Final Fantasy X e na sinergia de Chrono Trigger. Ainda não existe especificação implementável completa.

| Pilar | Função |
|---|---|
| Ordem dinâmica de ações | Permitir antecipar movimentos, manipular turnos e planejar sequências. |
| Intenção inimiga | Tornar ameaças compreensíveis e permitir respostas estratégicas. |
| Posicionamento | Alcance, proteção, ataques em área, obstáculos e potencialmente elevação. |
| Técnicas combinadas | Valorizar a composição da equipe e ações complementares. |
| Entrelaçamento | Utilizar conexões entre mundos quando presentes na arena. |

### 15.1. Três modalidades

| Modalidade | Funcionamento |
|---|---|
| Convencional | Personagens e adversários na mesma realidade. Maioria dos encontros; estratégia clássica e sinergias. |
| Paralela | Protagonistas enfrentam ameaças em domínios diferentes, compartilhando sinais e operando mecanismos correspondentes. |
| Convergência | Uma conexão material aberta permite interação física, introduzindo oportunidades e riscos adicionais. |

Não exigir mecânica dimensional em toda batalha. Ela deve ser significativa quando utilizada, não um ritual obrigatório para vencer qualquer inimigo.

### 15.2. Chefe conceitual — Guardião de uma Âncora

Um guardião protege uma Âncora danificada. Sua proteção depende de um mecanismo no outro mundo. Caelan resiste aos ataques enquanto Lyara alcança e opera o mecanismo correspondente. Uma janela de vulnerabilidade permite atacar. Alternativamente, o jogador estabiliza uma conexão material, reúne os protagonistas e concentra forças contra o guardião, consumindo capacidade local da rede.

[P] Definir como a armadura é afetada sem violar a limitação de transferência de energia/matéria. A solução pode exigir uma conexão aberta ou mecanismos locais acionados por sinal; não está determinada. Testar se as alternativas possuem custos e vantagens distintos, em vez de uma solução sempre superior.

### 15.3. Próximo trabalho obrigatório de combate

Ainda faltam atributos, fórmula de dano, ordem/velocidade de ações, custos, recursos, defesa, estados, afinidades, movimentação, alcance, IA inimiga, balanceamento, interface, recompensa, condições de derrota, tamanho de equipe e regras precisas de técnicas combinadas. Não introduzir simultaneamente todos os sistemas de referência. Estabelecer um núcleo simples e ampliar somente se o protótipo demonstrar necessidade.

## 16. Progressão [H]

A progressão deve ser qualitativa e quantitativa. Não se limitar a aumentos numéricos de força e vida; habilidades e conhecimento abrem possibilidades novas no combate e na exploração.

| Fase | Capacidades propostas |
|---|---|
| I — Descoberta | Perceber manifestações do outro mundo. |
| II — Contato | Transmitir sinais e utilizar Passagens existentes. |
| III — Cooperação | Resolver problemas com personagens em realidades distintas. |
| IV — Domínio | Controlar conexões, combinar técnicas e explorar novas aplicações. |
| V — Responsabilidade | Estabilizar regiões, priorizar ou selar conexões. |

O jogo começa ensinando a abrir caminhos e termina ensinando a fechar caminhos quando necessário. Evolução dos personagens, aprendizado do jogador e conflito narrativo devem se reforçar.

Não existe árvore de habilidades, sistema de classes, nível máximo, economia de equipamentos ou sistema elemental aprovado. As referências a Materia, Sphere Grid e Double Techs representam aprendizados, não implementação literal.

## 17. Protótipo inicial — A Ponte dos Sinos

Escopo de teste, não campanha definitiva. O objetivo é verificar a experiência lúdica antes de construir oito regiões, dezenas de personagens e horas de história.

| Conteúdo | Escopo inicial |
|---|---:|
| Mundos | 2 |
| Regiões correspondentes | 1 par |
| Protagonistas jogáveis | 2 |
| Mecânica exclusiva | 1 (Entrelaçamento) |
| Habilidades iniciais por personagem | 4 (referência de escopo) |
| Enigmas ambientais | 3 |
| Batalhas distintas | Cerca de 3, incluindo modalidades relevantes |
| Chefe | 1 |
| Decisão com consequência posterior | 1 |
| Duração | 20–30 minutos |

Sequência de trabalho, aproximadamente 25 minutos:

| Trecho | Duração indicativa | Objetivo |
|---|---:|---|
| Aldeia | 4 min | Controles, comunidade, vínculo inicial. |
| Ponte impossível | 4 min | Encontrar Lyara, descobrir outra realidade. |
| Estação ancestral | 6 min | Enigmas de cooperação entre protagonistas. |
| Guardião | 6 min | Combate convencional e interação entre os mundos. |
| Primeira escolha | 5 min | Estabilizar conexões e observar consequência. |

A abertura narrativa completa da campanha poderá ser mais longa; o tempo acima vale para o protótipo comprimido. Usar geometria simples (greybox) primeiro; não depender de arte definitiva para testar as mecânicas. Posteriormente, produzir um vertical slice com acabamento representativo do produto.

### Critérios de validação com jogadores

- Compreensão: o jogador entende os domínios, conexões e sinais sem explicações longas?
- Curiosidade: deseja explorar a outra realidade espontaneamente?
- Estratégia: existem decisões distintas, com trade-offs legíveis?
- Variedade: alternância e cooperação não se tornam burocráticas?
- Emoção: começa a se importar com ambos os personagens e seus mundos?
- Originalidade: a mecânica identifica o jogo em uma demonstração curta?
- Continuidade: deseja continuar ao terminar o protótipo?

Testar também duração, frequência de troca de personagem, legibilidade da interface, frustração, quantidade de ações sem decisão, repetição de enigmas e custo de produção de duas regiões correspondentes. Não há resultados de testes neste momento.

---

# PARTE V — DIREÇÃO ARTÍSTICA E MUSICAL

## 18. Direção visual

A proposta inicial era HD-2D/pixel art, por viabilidade de produção. Após questionamento do autor, a direção passou a ser **3D pictórico estilizado**. Cenários e personagens integralmente tridimensionais, materiais estilizados com aparência pintada à mão, iluminação natural suave, composição de fantasia épica, profundidade atmosférica, escala consistente e ausência de fotorrealismo como objetivo.

Referências de linguagem, não modelos a copiar: Dragon Quest XI (personagens e riqueza ambiental), Ni no Kuni II (encantamento e estilização), Kena: Bridge of Spirits (vegetação e iluminação), Fantasian (composição de cenários), Final Fantasy IX (identidade arquitetônica), O Senhor dos Anéis (sensação de antiguidade). A estética deverá ser original.

### Câmeras

| Contexto | Proposta |
|---|---|
| Exploração | Câmera elevada em três quartos, rotação controlada, boa leitura do terreno e dos elementos interativos. |
| Contemplação | Enquadramento mais próximo ao personagem em pontos selecionados, para escala e paisagem. |
| Narrativa | Câmera cinematográfica para relações, expressões faciais e eventos. |
| Combate | Dinâmica, preservando leitura de ameaças e posicionamento. |

Não é necessário oferecer câmera livre completa em todos os locais. A possibilidade de alternar enquadramentos deve ser validada em engine e não depende de cenários diferentes para cada câmera.

## 19. Estudos visuais recebidos do Gemini

Três imagens foram compartilhadas até esta consolidação. Elas são **referências conceituais**, não modelos 3D, capturas verificadas de uma engine, assets de produção ou prova de geometria consistente. O pacote complementar contém os arquivos originais para inspeção por outra IA. As descrições abaixo permitem compreender o contexto mesmo sem as imagens.

### Estudo 1 — Aldeia de Elyndor, câmera elevada

![Estudo 1 — Aldeia de Elyndor](referencias_visuais/01_elyndor_aldeia.jpeg)

Aldeia ribeirinha com moinho hidráulico, roda d'água, ponte em arco de pedra, embarcações pequenas, cais, caminhos, cercas, hortas, construções em pedra e madeira, telhados de palha e árvores de grande porte. Pequenos monumentos de pedra com inscrições sugerem uma origem anterior à comunidade atual. Paleta de verdes, marrons, beges e azuis suaves. Iluminação natural e composição acolhedora.

Preservar atmosfera, materiais, relação funcional com o rio, escala e caminhos legíveis. A arquitetura é ainda bastante próxima da fantasia medieval europeia; desenvolver uma linguagem própria. A imagem parece uma ilustração isométrica pintada, sem comprovação de tridimensionalidade real.

### Estudo 2 — Elyndor, junto ao moinho

![Estudo 2 — Elyndor, junto ao moinho](referencias_visuais/02_elyndor_moinho.jpeg)

Enquadramento mais próximo e baixo, mantendo moinho, ponte de pedra, rio, casas e monumentos reconhecíveis. Mostra o valor de diferentes câmeras para contemplação, narrativa e exploração. A correspondência visual é razoável, mas não equivale a uma reconstrução 3D rigorosamente idêntica. Hipótese narrativa associada: moinho da família de Caelan, importante para o vínculo inicial com a aldeia e para o impacto de uma perda posterior.

### Estudo 3 — Arvenna, Vaelora, ao nível do personagem

![Estudo 3 — Arvenna, Vaelora](referencias_visuais/03_vaelora_arvenna.jpeg)

Cidade em terraços entre grandes paredões rochosos, com aquedutos, canais, escadarias, pontes, fachadas em pedra clara, telhas de terracota, oficinas de engenharia artesanal, mecanismos hidráulicos, mercado e observatório com estrutura metálica. Protagonistas conceituais em primeiro plano. Paleta de terracota, bege, turquesa e vegetação pontual. Atmosfera luminosa e dinâmica.

A diferenciação entre Elyndor e Vaelora funciona: a água organiza a comunidade rural em Elyndor e é distribuída/controlada por obras hidráulicas em Vaelora. Arvenna parece um pouco mais realista que as imagens de Elyndor; harmonizar materiais, personagens, vegetação e iluminação. A influência mediterrânea está evidente; desenvolver traços arquitetônicos próprios. Os personagens mostrados não são designs aprovados de Caelan e Lyara.

### Comparação visual consolidada

| Elemento | Elyndor | Vaelora |
|---|---|---|
| Materiais | Madeira, pedra escura, palha | Pedra clara, cerâmica, bronze e madeira |
| Composição | Horizontal, orgânica, ribeirinha | Vertical, terraços e desfiladeiros |
| Água | Agricultura, moinho e transporte local | Aquedutos, canais e engenharia |
| Paleta | Verde, marrom e azul suave | Terracota, bege e turquesa |
| Atmosfera | Acolhimento e contemplação | Vitalidade e descoberta |

## 20. Briefing artístico pendente — a convergência

Última tarefa proposta para o Gemini, ainda sem resultado recebido nesta conversa. Enviar as três referências visuais e o seguinte briefing:

> Atue como diretor de arte responsável pelo principal diferencial visual e narrativo deste RPG: a convergência física entre dois mundos. Utilize as imagens anexadas de Elyndor e Arvenna como referências obrigatórias de arquitetura, materiais, iluminação, proporções e identidade cultural. Esses mundos ocupam espaços correspondentes em realidades distintas. Uma antiga barreira que os mantém separados está perdendo estabilidade.
>
> Desenvolva quatro imagens do mesmo local, mantendo posição de câmera, enquadramento, geometria inicial e escala:
>
> 1. **Estágio I — Vestígios:** pequenas manifestações visuais de construções pertencentes à outra realidade, quase imperceptíveis.
> 2. **Estágio II — Passagem:** uma conexão localizada permite observar e atravessar para o outro mundo.
> 3. **Estágio III — Sobreposição:** construções, vegetação, canais e estruturas provenientes das duas realidades começam a interagir fisicamente.
> 4. **Estágio IV — Colisão:** a coexistência física torna-se impossível; grandes estruturas deslocam outras, terrenos se deformam e edificações sofrem danos permanentes.
>
> A convergência não deve parecer uma explosão mágica convencional, portal genérico, invasão demoníaca ou fenômeno digital. O objetivo é transmitir a beleza perturbadora de dois mundos igualmente legítimos tentando ocupar o mesmo espaço. Preserve a estética 3D pictórica estilizada, com materiais pintados à mão, iluminação natural e aparência compatível com uma engine de jogos. Priorize originalidade, consistência espacial, impacto emocional e legibilidade para gameplay.

### Estudos seguintes (não realizados)

- Arquitetura primordial: criar uma linguagem formal ancestral reconhecível nos dois mundos.
- Âncoras correspondentes: santuário e observatório/estação, duas estruturas distintas com elementos construtivos de origem compartilhada.
- Personagens: silhuetas, expressões, materiais, roupas, proporções e diversidade cultural.
- Interface de exploração e combate: apenas após definir regras de interação e batalha.
- Teste real de um pequeno trecho da aldeia em engine 3D; usar Blender ou outro fluxo de produção compatível, sem engine ou pipeline já escolhidos.

Evitar gerar dezenas de regiões antes de estabelecer a linguagem da convergência e comprovar viabilidade de produção. Não confundir consistência de imagens geradas com geometria, rigging, animação ou navegação realmente implementados.

## 21. Direção musical

[B] A música deverá contribuir para narrativa, identidade cultural e revelações, usando leitmotivs reconhecíveis.

| Elyndor | Vaelora |
|---|---|
| Cordas, flautas, harpas e corais; ritmo contemplativo e orgânico | Percussão, sopros e cordas dedilhadas; ritmo dinâmico e exploratório |
| Tema ancestral do Guardião | Tema ancestral da Navegante |

Os dois temas ancestrais seriam compostos desde o início de modo que funcionem juntos em contraponto. O jogador os ouve separadamente durante a aventura. Quando se revela que os heróis protagonizaram a mesma jornada, as duas melodias passam a formar uma composição conjunta. Na cena final, retornam em um arranjo melancólico. O princípio é transformar a música em pista narrativa, não apenas ambientação.

Não existem composições, partituras, gravações ou instrumentos definitivos. Os sinos terão função mecânica e narrativa, além da identidade sonora.

---

# PARTE VI — SABATINAS, RISCOS E CONTROLE DE DECISÕES

## 22. Histórico de decisões criativas

| Decisão | Estado atual |
|---|---|
| Referências principais: Chrono, Final Fantasy e Tolkien | [D] Direção solicitada. |
| Premissa D — mundos ocupando o mesmo espaço | [D] Preferida pelo autor entre cinco propostas iniciais. |
| Dois mundos finitos, de origem comum, não infinitas versões alternativas | [B] Consolidado como base de trabalho. |
| Ressonância tecnológica como causa central | **Superada.** O autor considerou confusa; não retomar como explicação genérica. |
| Separação ancestral como tentativa de paz em uma guerra | [D] Direção bem recebida, com revisão posterior do mecanismo histórico. |
| Repetição integral e inevitável do passado | **Revisada.** O autor sugeriu final intermediário, não repetição perfeita nem final plenamente feliz. |
| Segunda Ruptura, perdas reais, comunicação limitada e final aberto | [D] Resumo de três parágrafos explicitamente aprovado. |
| Passagens naturais, Âncoras e falha progressiva | [B] Constituição v1.0; detalhes físicos e operacionais pendentes. |
| Elyndor/Vaelora e Caelan/Lyara | [B/H] Nomes e conceitos provisórios. |
| Entrelaçamento e combate por turnos | [H] Propostas para teste. |
| HD-2D como formato | **Substituído.** A pergunta do autor motivou a revisão para 3D. |
| 3D pictórico estilizado, regiões delimitadas e câmera controlada | [B] Direção artística atual, não validação técnica. |
| Três imagens do Gemini | [B] Referências visuais recebidas, não assets finais. |

## 23. Resultados das sabatinas

A primeira rodada teve 90 perguntas agrupadas em dez áreas (originalidade, cosmologia, história, antropologia, conflito, personagens, emoção, jogabilidade, estrutura e desfecho). A revisão seguinte voltou a examinar as mesmas dependências após construção dos mundos. Não houve agentes de IA independentes disponíveis; os pareceres foram análises editoriais simulando especialidades diferentes.

A sabatina geral anterior à Constituição v1.0 apresentou as seguintes notas subjetivas de maturidade:

| Dimensão | Nota editorial anterior (0–10) | Fragilidade principal |
|---|---:|---|
| Originalidade | 7,5 | Mundos paralelos e civilização ancestral são tropos conhecidos. |
| Cosmologia | 5,5 | Matéria, espaço, passagem e comunicação insuficientemente definidos. |
| História ancestral | 6,5 | Justificativa da guerra e legitimidade da Ruptura. |
| Convergência | 6,5 | Falha das Âncoras e impossibilidade de simples reparo. |
| Construção dos mundos | 6,5 | Simetria cultural e arquitetura genéricas. |
| Mitologia e revelações | 8 | Risco de o plot twist ser antecipado. |
| Personagens e emoção | 6 | Protagonistas ainda arquetípicos. |
| Antagonismo | 5 | Falta de personagem de oposição desenvolvido. |
| Jogabilidade | 4 | Core loop não validado. |
| Desfecho | 8,5 | Justificar separação pessoal e comunicação final. |

Média aritmética aproximada: 6,4/10. Após a Constituição, nova avaliação editorial apontou cosmologia 8, história ancestral 8,5, convergência 8,5, mitologia 8,5, originalidade 8, desfecho 9 e identidade mecânica 5,5. As notas são registros históricos de julgamento criativo, não medidas de qualidade real; não atualizar artificialmente por mera expansão do documento.

## 24. Lacunas e riscos ainda abertos — prioridades

| Prioridade | Questão | Critério de fechamento |
|---|---|---|
| Crítica | Reorganização espacial sem duplicação de matéria | Explicação simples e consistente, incluindo habitabilidade, correspondência e conservação. |
| Crítica | Regras operacionais das Âncoras | Entender manutenção, capacidade, sobrecarga, transmissão, limites e por que reparo global não é alternativa imediata. |
| Crítica | Entrelaçamento divertido | Teste jogável com decisões distintas, não apenas sequência de troca de personagens. |
| Alta | Combate por turnos | Definir regras executáveis, balanceamento inicial e integração coerente com as conexões. |
| Alta | Guerra ancestral | Mostrar interesses concretos, tentativas de paz, impossibilidade prática de alternativas e negociação. |
| Alta | Separação de Caelan e Lyara | Construir escolhas, responsabilidades e limitações que eliminem soluções narrativas óbvias. |
| Alta | Sinais através de fronteira fechada | Especificar o que pode ser transmitido e ensinar a regra antes do final. |
| Alta | Antagonista | Transformar tese filosófica em pessoa com vínculos, perdas, defeitos e ações. |
| Alta | Viabilidade 3D | Produzir pequeno cenário real, navegável, representativo da qualidade pretendida. |
| Média | Diversidade interna dos mundos | Evitar culturas reduzidas a preservação versus transformação. |
| Média | Consistência artística | Harmonizar estilização, materiais, escala, arquitetura e personagens entre mundos. |
| Média | Nomes, línguas e costumes | Criar coerência linguística e visual própria. |
| Média | Revelações | Evitar antecipação excessiva e exposição artificial; distribuir pistas justas. |
| Média | Escopo e conteúdo | Definir orçamento, equipe, plataformas, tecnologias e duração só após teste do núcleo. |

### Questões que uma nova sabatina deve atacar

1. Se a propriedade natural permite reorganizar o espaço, por que não reorganizar gradualmente as áreas em conflito agora?
2. Se reparar uma Âncora resolve instabilidade local, qual limitação impede reparar a rede completa a tempo?
3. O que diferencia um sinal simples de transferência física de energia? Os exemplos de mecanismos e armaduras respeitam essa distinção?
4. Por que o protagonista e a engenheira são necessários ao desfecho, se outras pessoas poderiam em princípio aprender as mesmas técnicas?
5. Como os dois mundos podem ter estruturas correspondentes sem criar cópias da matéria original?
6. Por que os heróis ancestrais não preservaram comunicação deliberadamente? Como o contato residual se distingue da comunicação estabelecida na Segunda Ruptura?
7. O que o jogador faz repetidamente que é genuinamente divertido? O que permanece interessante após vinte horas?
8. Se a troca de protagonista é livre, quando existe um custo de oportunidade real? Se é restrita, como evitar frustração?
9. O jogador entende a intenção inimiga e os efeitos de posicionamento em 3D sem excesso de menus?
10. As civilizações continuam interessantes sem o protagonista, sem a convergência e sem depender de exposição histórica?
11. A relação de Caelan e Lyara é convincente mesmo se removermos a mitologia?
12. O antagonista possui uma alternativa prática e plausível? O que torna seus métodos inaceitáveis?
13. A vitória modifica suficientemente o futuro para que a jornada tenha significado, sem anular as perdas?
14. Os estudos visuais podem ser convertidos em geometria real, materiais e iluminação de tempo real com os recursos disponíveis?

## 25. Roadmap atualizado

| Ordem | Entrega | Estado |
|---:|---|---|
| 1 | Identidade emocional, referências e pilares | Base definida |
| 2 | Premissa, plot e desfecho | Direção aprovada |
| 3 | História ancestral e Constituição do Universo v1.0 | Base definida, lacunas identificadas |
| 4 | Construção preliminar de Elyndor e Vaelora | Base definida, requer aprofundamento |
| 5 | Entrelaçamento e core gameplay | Proposta definida, não testada |
| 6 | Sistema de combate e progressão detalhados | **Próxima frente de game design** |
| 7 | Greybox jogável de A Ponte dos Sinos | Pendente |
| 8 | Protagonistas, companheiros e antagonistas aprofundados | Pendente |
| 9 | Culturas, geografia, história e capítulos da campanha | Pendente |
| 10 | Vertical slice 3D com acabamento representativo | Pendente |

Frente paralela de arte: referências de Elyndor e Arvenna já recebidas; o próximo estudo é a convergência em quatro estágios. Depois, linguagem ancestral e Âncoras, harmonização, personagens e validação real em engine. Não deixar a produção artística ultrapassar definições mecânicas e narrativas necessárias.

Método: propor → sabatinar → corrigir → validar → consolidar. Reabrir decisão apenas quando surgir contradição relevante ou evidência prática. Interromper expansão de conteúdo se o núcleo não funcionar.

---

# PARTE VII — INSTRUÇÕES DE CONTINUIDADE PARA OUTRA IA

## 26. Orientação sugerida de trabalho

Leia este documento integralmente como contexto de um projeto original de RPG em andamento. Não comece novamente pela criação de premissas, não misture automaticamente com outros projetos e não trate os nomes, números e sistemas provisórios como decisões definitivas. Preserve as escolhas explicitamente aprovadas: mundos de origem comum, dilema ancestral repetido, Segunda Ruptura e desfecho melancólico com esperança limitada. Prefira clareza e causalidade a explicações pseudocientíficas extensas.

Atue como diretor criativo e game designer crítico. Para cada proposta, identifique a finalidade, as regras, as dependências, os riscos, alternativas reais e o modo de testar. Distinga hipótese de decisão aprovada e de implementação. Não invente avaliações independentes ou declare que um jogo é divertido sem teste. Se houver capacidade de agentes independentes, poderá delegar sabatinas a especialidades e consolidar os resultados, mas não simule independência como fato.

### Tarefa imediatamente seguinte sugerida

Desenvolver uma especificação V0.1 do combate por turnos para o protótipo A Ponte dos Sinos. Partir de Caelan e Lyara; definir o conjunto mínimo de atributos, ações, ordem de turnos, intenção dos inimigos, posicionamento, técnicas combinadas e regras de interação entre realidades. Especificar três encontros de complexidade crescente e o guardião da Âncora, demonstrando alternativas viáveis. Evitar incluir recursos que não contribuam para o núcleo. Identificar e corrigir contradições com as leis do universo, especialmente transmissão remota e capacidade das conexões. Separar regras implementáveis de propostas futuras.

Em paralelo, avaliar os quatro estudos de convergência do Gemini quando estiverem disponíveis. Compará-los com as três imagens incluídas no pacote. Não assumir que foram produzidos se não forem anexados.

## 27. Glossário

| Termo | Significado |
|---|---|
| Mundo primordial | Realidade única anterior à separação. |
| Grande Guerra | Conflito ancestral entre coalizões, agravado pelo controle de Passagens. |
| Grande Ruptura | Primeira divisão do espaço em dois domínios, para encerrar a guerra. |
| Elyndor | Primeiro mundo; nome de trabalho. |
| Vaelora | Segundo mundo; nome de trabalho. |
| Passagem | Conexão espacial que permite trânsito de matéria quando aberta e estável. |
| Âncora | Estrutura ancestral de controle e estabilização da separação espacial. |
| Vestígios | Manifestações limitadas do outro mundo. |
| Sobreposição | Interação localizada entre estruturas das duas realidades. |
| Colisão | Convergência destrutiva com perdas irreversíveis. |
| Convergência | Processo progressivo de enfraquecimento da separação entre os mundos. |
| Entrelaçamento | Nome provisório da mecânica de cooperação e manipulação de conexões. |
| Caelan | Protagonista de Elyndor. |
| Lyara | Protagonista de Vaelora. |
| Guardião | Figura mitológica de Elyndor; um dos viajantes ancestrais. |
| Navegante | Figura mitológica de Vaelora; a outra viajante ancestral. |
| Segunda Ruptura | Nova separação que preserva parte das conexões e do conhecimento compartilhado. |
| A Ponte dos Sinos | Nome de trabalho do protótipo e motivo narrativo da abertura e do final. |

---

**Fim da consolidação v1.0.**  
A história possui direção definida; o universo e a jogabilidade ainda estão em desenvolvimento. A prioridade é transformar a premissa em uma experiência jogável sem diluir a identidade emocional da obra.
