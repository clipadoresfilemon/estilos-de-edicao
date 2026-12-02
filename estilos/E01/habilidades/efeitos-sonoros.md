# E01 — efeitos sonoros

Só os sons do estilo, sincronizados (um click por palavra no ponto de 70 % da entrada), risers, flash e UI Click nos lugares
certos, sem repetir o mesmo som perto e com volumes baixos. Etapa 7 do `../PROCESSO.md`. Código: `remotion/src/Hook.tsx`
(já calcula tudo a partir do texto e dos blocos).

- **Só os sons de `remotion/public/sons/`** (lista em `ENVIADOS.txt`; a trava confere). Faltou som: não inventar nem buscar outro.
- **Onde cada som bate** (medido a cada 10 ms): click longo `clik.wav` 0,42 s · click curto `clik.mp3` dois picos 0,028/0,112 s
  (vale o meio, 0,07) · `ui-click.wav` 0,07 · `riser-stop.wav` para aos 1,97 · `riser.wav` corta aos 3,15 · `whoosh.wav`
  0,2 · `flash-camera.wav` 0,1. O som entra antes para a batida cair no quadro certo (`SomNoQuadro`).
- **Clicks:** um em **cada palavra** das combinações e dos blocos; a batida cai quando a palavra está com **70 % do
  movimento** da entrada (17 % do tempo, pela curva). Frases de 5+ palavras com o click longo; as outras com o curto. Volume 0,25.
- **Lugares:** UI Click em cada piscada (1,2×, metade do som) · riser-stop parando seco na entrada do 1º bloco branco · riser
  até a saída do 1º bloco · riser-stop + flash de câmera na entrada do 2º bloco. **Sem whoosh nas saídas dos blocos.**
  **Vídeo longo** (acima de 2 min, blocos a 45–60 s um do outro): a mesma regra segue alternando por todos os blocos —
  ímpares (1, 3, 5…) com o riser até a saída, pares (2, 4, 6…) com riser-stop + flash na entrada; os clicks seguem cada
  combinação e bloco; o UI Click fica só nas piscadas do começo. Já no `Hook.tsx` (cada som fica montado no máximo 6 s).
- **Nunca o mesmo riser perto do outro** (repetir em pouco tempo transmite preguiça).
- **Volumes:** risers **0,1** (bem baixos, por baixo de tudo); UI Click e flash **0,55**; clicks **0,25** — valem com a voz no
  padrão −19,5 LUFS (`voz.py`). Voz fora desse nível = efeitos altos ou baixos em relação à fala.
- Depois: `../../../py ferramentas/etapas.py marcar VideoN sons`.
