# E01 — princípios do encaixe de texto

Como as combinações de texto (reta + serifada) se encaixam, com as medidas da fonte. Cada vídeo tem os próprios textos; o
que se repete é a lógica. Não é questão de gosto: entendidos os princípios, é só aplicá-los.

## 1. A escolha das palavras de destaque vem antes de tudo
A palavra de destaque é a mais forte da ideia (substantivo ou verbo principal), nunca artigo, pronome ou ligação. Quando a
escolha está certa, quase não é preciso mudar fonte nem combinação: só encaixar.

## 2. As letras que passam da altura abrem as lacunas
Na Instrument Serif Italic, algumas letras passam da altura das outras (I, D, T, L, H, os pingos, os acentos). Elas criam
**lacunas** na palavra: o espaço acima das letras baixas, entre uma letra alta e outra. Quando uma lacuna comporta um texto
sem precisar diminuí-lo muito, e ele continua legível, o conjunto fica bonito.

Altura medida na Instrument Serif Italic (1,0 = letra baixa):

| Letras | Altura |
|---|---|
| a c e m n o r s u v w x z ç | 1,00 |
| t | 1,26 |
| i j (pingo) | 1,38 |
| acentos (ã á ê ô) | 1,39 a 1,43 |
| maiúsculas | 1,40 a 1,42 |
| b d f h k l | 1,44 |

## 3. A reta para na letra alta
O tamanho da reta não é achismo: ela cresce até onde a lacuna deixa e para na primeira letra alta.
- "as pessoas / superestimam": a reta para porque na frente vêm o t e o i, duas letras que passam da altura.
- "amanhã ela tá / milionária": para no acento.
- uma reta em cima de palavra com "lh" para no l e no h.
- "acredita / no processo": a reta pode ficar maior, porque nenhuma letra alta atrapalha.
- "do nada / você explode": a reta cresce até a letra d de "explode".
- "eu tô / seis anos": a reta pode chegar até o fim do s de "seis".

Medidas das combinações aprovadas: a reta começa na mesma borda esquerda da serifada (diferença de 6 a 14 px, pela
inclinação do itálico); a reta fica com 77 a 93 px e a serifada com 144 a 177 px (até 190); os conjuntos ficam com 610 a
816 px de largura.

## 4. Quando não cabe em lacuna nenhuma: por cima, com sombra
Palavra cheia de letras altas com lacunas de uma ou duas letras (ex.: um f e dois d separados por "u" e por "en", e só um
"o" depois do último d) não comporta a reta em lugar nenhum. Aí a reta vai **por cima** — não por ser mais bonito, mas porque
é a solução que sobra, já pensando na sombra.
- **Sombra mínima na palavra que vem na frente**, na parte de cima, só para separar as duas.
- A reta passar por cima do pingo de um i também funciona: é só pôr a sombra.
- A sombra usada: `text-shadow: 0 −0,05em 0,1em rgba(0,0,0,0,55)` na palavra da frente (no bloco branco, clara).

## 5. Palavras pequenas de complemento
Palavras pequenas de ligação ficam **no espaço que sobra da frase**; se não houver espaço, ficam **do mesmo tamanho e na
mesma fonte** da palavra grande.
- Prioridade: encaixar o complemento; só depois de tentar e não conseguir, colocá-lo normal.
- Exemplo: em "um horizonte mais longo", o "um" não se encaixa e ficaria sobrando; melhor deixá-lo normal, centralizado com
  "mais longo".
- **Uma palavra pequena sozinha numa linha em cima de outra, nunca**: não encaixa nem pelo tamanho nem pela simetria; vai na
  mesma fonte e no mesmo tamanho da palavra grande.

## 6. Os detalhes
- A reta terminar exatamente no fim de uma letra (o "eu tô" chegando ao fim do s): mesmo que o olho não perceba, mostra
  um encaixe inconsciente, uma organização visual que torna o trabalho profissional.
- Os espaços entre as letras e as curvas das palavras grandes também encaixam: em "um horizonte / mais longo", o l de
  "longo" cai entre o o e o n de "horizonte".
- Há sempre uma ordem de prioridades. Nem todo texto encaixa perfeito em todos os aspectos, mas sempre tem de haver uma boa
  conexão, mesmo que seja a opção com sombra. Depois do encaixe principal, cuidar dos detalhes é o que faz a animação de
  texto parecer profissional.

## 7. O conjunto no centro do vídeo
O que fica no centro da tela é o **conjunto completo**, não o meio de cada linha.

## 8. As referências de combinação
As combinações de referência do estilo (tipografia de duas fontes: uma reta pesada e uma serifada itálica fina, em conjuntos
compactos, como "existe é / estratégia", "decisões / importantes", "falam / por mim", "início / de tudo") se encaixam
justamente por esses detalhes: a reta na lacuna da serifada, a palavra pequena encaixada no espaço que sobra, as bordas
alinhadas e o conjunto formando um bloco só.

## Onde está no código
`remotion/ferramentas/medidas.py` (largura real das letras e centralização do conjunto), `encaixar.py` (o encaixe de cada
combinação e dos blocos brancos), `texto.py` (a linha do tempo do texto) e `remotion/src/Legenda.tsx` (o desenho, com a sombra).
