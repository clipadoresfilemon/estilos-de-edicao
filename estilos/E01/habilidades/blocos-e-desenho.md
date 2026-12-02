# E01 — blocos brancos e desenho

Escolher os blocos de frases longe um do outro (2 a 3 no vídeo curto; ~1 a cada 45–60 s no longo), mostrar a frase inteira
num conjunto no fundo branco, a saída com desfoque rápido e a volta com zoom out, e as animações em desenho onde o contexto
pede (1 a 2 no curto; ~1 a cada 2–3 min no longo). Etapa 6 do `../PROCESSO.md`.
Antes: `../PRINCIPIOS-DE-EDICAO.md` (blocos de frases, como achar a animação, o que cada decisão transmite).

## Blocos brancos — 2 a 3 por vídeo curto; no longo, ~1 a cada 45–60 s
1. Blocos de frases com contexto fechado (começo e fim de ideia), **longe um do outro** (ex.: um perto do começo e outro perto
   do fim). Bloco perto do outro transmite falta de esforço para achar uma boa oportunidade. O `texto.py` escolhe sozinho
   (frases de 6 a 12 palavras, 14 s ou mais de distância, nunca nos primeiros 4 s); se a frase escolhida não fechar uma
   ideia, escolher à mão: `../../../py ferramentas/texto.py VideoN "ini-fim,ini-fim"` (segundos).
   **Vídeo longo** (acima de ~2 min): o `texto.py` põe um bloco a cada 45–60 s, de preferência na frase que abre um assunto
   (depois de ponto final ou de pausa), nunca nos últimos 8 s; a trava aceita de `duração/60` a `duração/45` blocos, com
   40 s ou mais entre dois. Ler a lista do relatório: bloco que não fecha ideia se troca à mão (todos os intervalos).
2. A **frase inteira** fica na tela, montando-se palavra a palavra e sem sumir, num conjunto pelo princípio do encaixe
   (`legenda.md`), texto #1A1A1A no branco #FEFEFE, o conjunto no meio da tela (y 960), a palavra de clímax a maior (até
   900 px de largura), sombra clara onde a reta passa por cima de letra alta. Calculado por `bloco_branco()` em
   `ferramentas/encaixar.py`; nenhuma linha pode passar de 940 px.
3. **Saída** (0,28 s): sobe 260 px, cresce 12 %, borra até 46 px e some; o vídeo volta com zoom out (`inicio.md`).
4. Sons do bloco: `efeitos-sonoros.md` (riser e flash, sem whoosh; nunca o mesmo riser perto).

## Desenho — 1 a 2 por vídeo curto (no longo, ~1 a cada 2–3 min), no bloco ou não
- Onde a fala descreve algo que se desenha: "não é linear… acham que vai ser assim… ele é assim… do nada você explode" →
  gráfico com eixos, a reta da expectativa que apaga e a linha real que dispara; "larguei 15 mil para ganhar 5 mil" → duas
  barras e uma seta; "períodos em que você trabalha mais, períodos em que descansa" → uma onda.
- Traço branco de marcador (SVG com `pathLength=1` e `strokeDashoffset`, pontas redondas, sombra leve), cada traço no tempo
  da palavra, curva de mão (`cubic-bezier(0.3, 0.1, 0.2, 1)`), abaixo do rosto e acima da faixa da interface (y ~1300–1700),
  largura 9 (11 para a seta), some nos últimos 0,25 s da janela.
- Onde escrever: `src/VideoN/Desenho.tsx`, na lista `DESENHOS` — `{ nome, deS, ateS, tracos: [{ d, de, ate, largura? }] }`,
  tempos em segundos do vídeo (os da transcrição). Para um desenho que precise de algo além de traços (tracejado que apaga,
  faíscas), escrever o componente ali mesmo, no mesmo estilo de traço.
- Conferir com um quadro no meio do desenho (`npx remotion still … --frame=<quadro>`): não pode passar por cima do rosto nem
  da legenda.

Depois: `../../../py ferramentas/etapas.py marcar VideoN blocos --desenhos N`.
