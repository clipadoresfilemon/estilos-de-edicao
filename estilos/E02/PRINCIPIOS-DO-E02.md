# Princípios do E02 "manchete"

Medidos no começo de 3 vídeos de referência do formato "manchete" (imagem em cima, tarja vermelha, pessoa falando embaixo).
Medidas em 1080×1920, tiradas dos pixels. Os vídeos de referência não vão no pacote; o que importa deles está aqui.
Vale igual para anúncio de 30 s e VSL de 30 min; o que muda no vídeo longo está no fim deste arquivo e no `PROCESSO.md`.

## A tela, de cima para baixo
- **Imagem em cima (0 → 490 px):** uma imagem só, parada, que mostra o assunto do começo da fala de um jeito chamativo.
  Nas referências: um carro esportivo vermelho para "a mente desse cara é de outro mundo", uma montanha-russa feita de
  cacau para um empresário do chocolate, uma tela de código para "você poderia estar fazendo 100 mil agora".
  Foto realista e colorida, sem texto e sem marca d'água. Os últimos 30 px (460 → 490) se misturam com o vídeo.
  O terço de cima da imagem fica escondido atrás da barra do celular: o assunto vai na metade de baixo.
- **Manchete (tarja de 406 a 551 px):** tarja vermelha pura (253, 0, 0), cantos arredondados (raio 12), centralizada,
  da largura do texto com 16 px de folga dos lados. Duas linhas em maiúsculas: a de cima branca, a de baixo amarela
  (242, 198, 15). Letra grossa e larga (Montserrat ExtraBold, ~45 px de altura de maiúscula; o script começa em 64 e
  diminui até caber em 760 px), contorno preto de 4 px e sombra. Fica o vídeo inteiro, sem animação (em vídeo longo
  pode trocar por trecho; ver abaixo).
- **Vídeo (460 px até o fim):** a pessoa, enquadramento parado, cabeça inteira logo abaixo da tarja. Vídeo deitado
  (16:9) é recortado na largura acompanhando o rosto; vídeo em pé é recortado na altura. Vídeo gravado em pé e
  guardado deitado é girado sozinho (pela inclinação do rosto).
- **Legenda:** uma palavra por vez, em maiúsculas, amarela (244, 201, 22), Montserrat ExtraBold 66 px (palavra comprida
  demais para a largura diminui a letra), contorno preto e
  sombra, num quadrado escuro bem transparente atrás (preto a ~25%, borrado). Centro da palavra em 1321 px (altura do
  peito). Nunca no rosto: se o rosto descer até lá, a legenda desce (até 1700 px). A palavra fica até a próxima; em
  pausa de mais de 0,8 s ela sai.

## A manchete
- Fala da pessoa ou do que ela promete, como uma chamada de capa: "A MENTE DESSE CARA / É DE OUTRO MUNDO",
  "ESSE É O MAIOR NOME / DO CHOCOLATE", "VOCÊ PODERIA ESTAR / FAZENDO 100K AGORA".
- Linha de cima curta (abre, provoca); a de baixo fecha a ideia. Até ~20 letras por linha.
- Sai do começo da fala (o gancho) e do assunto do vídeo; nunca inventa número ou fato que o vídeo não diz.
- Português sem erro (acentos, crase). Pergunta na linha de cima funciona bem ("CONTA VAZIA? / ENTÃO TRABALHE DOBRADO").

## A imagem de cima
- Uma cena que se entende num relance e combina com a manchete (não ilustra a pessoa; ilustra o assunto).
- Pelo Codex, quando instalado: foto realista gerada a partir da descrição.
- Sem Codex: um quadro de B-roll (vídeo de banco no YouTube, o quadro mais nítido e colorido de 4 s do meio do vídeo).
  A busca vai em inglês, com palavras de cena ("night city skyline", "luxury sports car", "gold bars close up").
- Último recurso (sem internet): um quadro do próprio vídeo, desfocado. Funciona, mas é o mais fraco.
- Regra do estilo: nada de texto, logo grande ou marca d'água na imagem. Se a folha mostrar isso, refazer com outra busca.

## Cor
- Nenhuma correção de cor. Vídeo gravado em HDR (HLG/PQ, comum no iPhone) é convertido para a cor normal (SDR) pelo
  `e02.py` sozinho; sem isso a pele fica pálida.

## Som
- Voz a −19,5 LUFS nos dois canais (vídeo com voz num canal só sai certo).
- Trilha do começo ao fim, 18 dB abaixo da voz, volume reto, some nos últimos 1,5 s. Tema tirado do assunto
  (drama, descolada, emocional, motivacional, pensativa). Vídeos seguidos pegam faixas diferentes do mesmo tema.
  Faixa mais curta que o vídeo: emendada com ela mesma, com 3 s de cruzamento (sem corte seco nem buraco), no mesmo
  volume reto.
- Sem efeitos sonoros e sem animações: o estilo é simples de propósito, para sair rápido.

## Vídeo longo (anúncio ou VSL acima de ~2 min)
- A tela é a mesma do começo ao fim: o estilo não ganha animação nem efeito por ser longo.
- **Uma manchete o vídeo inteiro é o padrão.** Trocar a manchete por trecho só quando a fala muda claramente de
  assunto (numa VSL: gancho → história → método → oferta) e cada trecho dura vários minutos. Cada manchete segue as
  mesmas regras (duas linhas, nada inventado, tirada da fala daquele trecho), troca seca, sem animação, e a imagem de
  cima continua a mesma.
