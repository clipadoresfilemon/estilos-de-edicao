# E01 — princípios de edição

Junto com `PRINCIPIOS-DE-ENCAIXE.md` (texto). Aqui ficam a lógica do quadro, das animações, dos blocos e dos sons. Cada
vídeo tem a própria fala; o que se repete é a lógica: não é gosto, é analisar o contexto.

## 1. Rosto e quadro
- **Legenda nunca no rosto.** Pode pegar um pouco do peito se o vídeo não der espaço, mas nunca a cara.
- **Vídeo deitado vira em pé; vídeo em pé fica em pé.** O recorte **acompanha a cabeça** (a cabeça inteira, não só o rosto):
  nunca corta, **não fica balançando** de um lado para o outro; se a pessoa sair do quadro, acompanha, com movimento suave.
- **Rosto baixo sobe:** espaço sobrando acima da cabeça com o rosto lá embaixo não tem razão de ser. Topo do rosto até
  ~550 px: fica; acima disso, sobe até ~400 px (a legenda sobe junto).
- **Margem do celular:** o entalhe do aparelho e o topo do aplicativo cobrem a faixa de cima. Cabeça e texto ficam abaixo de
  **270 px** (14 % da altura); embaixo, a interface cobre a partir de ~1700 px.
- **Cor:** casar com a referência, mas **nunca escolher a versão que estoura o rosto** (por isso a mistura de 50 % com a reta).

## 2. O corte tem começo, meio e fim; dentro, blocos de frases
A maioria dos cortes tem início, meio e fim. Dentro de cada um há blocos de frases (duas ou mais, às vezes uma só). É nesses
blocos que entra um bloco branco ou uma animação; nem sempre a animação dura até o fim do bloco, mas na maioria das vezes sim.

## 3. A animação cobre o contexto inteiro, não sai no meio
Um erro comum é sair da animação e voltar para a pessoa no momento errado. Isso também não é gosto, é contexto: se a frase é
"aí, quando falta isso aqui para ele pegar o diamante, ele desiste?", a animação não pode acabar em "quando falta isso aqui
para ele" e voltar para a pessoa terminando a frase — metade da frase não representa nada. Blocos de animação representam um
contexto do vídeo inteiro.

## 4. Como achar a animação: 3 passos, em ordem
1. **Caber num contexto** (uma ou mais frases).
2. **Representar:** a forma de representar sempre está na frase; se não estiver, olhar o que veio antes ou depois e criar a
   animação com base nisso.
3. **Emocionar:** ver se a ideia comporta emoção (uma virada, um "quase").

## 5. Fazer bem feito: o melhor recurso, nunca o mais fácil
Usar o melhor do Remotion: desfoque, movimento, curvas de tempo. Nunca escolher o mais fácil. Uma coisa que claramente podia
ser feita melhor e não foi transmite desleixo.

## 6. Bloco branco
- A frase inteira fica na tela, com animação, mas **não some**; tem de formar um bom conjunto com a frase inteira.
- O fim é uma transição rápida e profissional, de desfoque com movimento.
- Na volta para a pessoa, **zoom out**, no mesmo estilo do início.
- 2 a 3 por vídeo curto, longe um do outro. No vídeo longo (anúncio ou VSL acima de ~2 min), ~1 a cada 45–60 s, nas
  trocas de assunto: espaçado para não cansar, e cada um ainda fechando uma ideia.
- Pelo menos uma animação em desenho onde o contexto pede (ex.: "não é linear" → um gráfico desenhado à mão); no vídeo
  longo, ~1 a cada 2–3 min.
- Animação com imagens geradas não faz parte do estilo: o bloco branco só com o texto funciona melhor.

## 7. O que a decisão transmite
Repetir o riser em pouco tempo demonstra preguiça e falta de profissionalismo aos olhos de quem assiste. Fazer o próximo
bloco branco muito perto do anterior mostra que não houve esforço para achar uma boa oportunidade. Uma boa forma de decidir é
perguntar o que aquela ação vai transmitir. Com poucos efeitos sonoros o trabalho fica simples, mas nem com pouco se usa o
mais fácil.

## 8. Sons
- **Só os sons do estilo** (`remotion/public/sons/`). Outro som, mesmo parecido, é erro.
- **Sincronia é o mais importante.** Um som por palavra nas combinações; a batida cai quando a palavra está com 70 % da
  entrada feita; som com dois picos: os 70 % caem entre os dois.
- Variar: um som nas frases maiores, outro nas menores.
- Risers baixos, por baixo da fala.
- Sem whoosh nas saídas dos blocos brancos: só o flash de câmera.

## 9. Voz e trilha
- A voz vem antes de tudo, num **nível padrão em todo vídeo** (−19,5 LUFS): os volumes de efeitos e trilha só valem com a voz
  nesse nível.
- O tema da trilha sai da transcrição, **variando entre vídeos**. A música toca **do começo ao fim** (nunca começa no meio,
  deixando o início sem música); o melhor trecho se escolhe pelo ponto da faixa que toca no 1º quadro, para a subida dela
  cair num momento forte.
- **Abaixar (não mudar) e deixar o volume linear**: 18 dB abaixo da voz, reta. É regra.

## 10. Vídeo longo: a mesma lógica, mais espaçada
Num anúncio longo ou numa VSL o mesmo efeito a cada poucos segundos cansa e deixa de chamar atenção. A densidade vira
proporcional à duração: combinações só nos destaques, blocos brancos nas trocas de assunto, desenhos de vez em quando; o
zoom de entrada e as piscadas ficam só no começo; cada evento leva o som da sua regra; a trilha vai do começo ao fim.
Os números estão no `PROCESSO.md` (seção "Vídeo longo") e a trava confere.

## 11. Zoom e piscadas do início
- Em todo início, um zoom estilo motion se aproximando da pessoa: não um zoom comum, um que prende a atenção; em 2 s, começa
  rápido e vai freando.
- No início, duas piscadas muito rápidas de luz branca **só no corpo** (sem o fundo), com o UI Click sincronizado.
