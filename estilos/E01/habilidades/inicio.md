# E01 — início: zoom e luz

Zoom de entrada estilo motion (rápido e freando) e as duas piscadas de luz branca só no corpo, com o UI Click; e o zoom out
de volta depois de cada bloco branco. Etapa 5 do `../PROCESSO.md`. Código: `remotion/src/modelo/Composicao.tsx` (zoom) e
`remotion/src/Hook.tsx` (piscadas e sons).

- **Zoom de entrada:** escala 1 → **1,18** em **2 s**, `transformOrigin` 50 % 32 % (rosto), curva
  `cubic-bezier(0.16, 1, 0.3, 1)`, borrão 5 → 0 px nos primeiros 0,35 s. Fica em 1,18 até o fim (maior só quando a subida do
  rosto pede, calculado pelo `enquadramento.py`).
- **Piscadas:** duas, muito rápidas, só no corpo (sem o fundo), um flash branco.
  1. `../../../py ferramentas/mascaras.py VideoN` extrai os quadros 0–8 já recortados com o MESMO centro do enquadramento
     (o `centroInicial` de `src/VideoN/enquadramento.json`) e faz a máscara da pessoa com o recorte do macOS
     (`recortar_corpo`; branco = corpo, transparente = fundo) em `public/VideoN/mascaras/corpo-NN.png`;
  2. a composição mostra a máscara nos quadros **1–2 e 5–6**, dentro do zoom, com `drop-shadow(0 0 12px rgba(255,255,255,.8))`.
- **UI Click** em cada piscada, a 1,2×, só a primeira metade do som; volume 0,55 (`efeitos-sonoros.md`).
- **Volta de cada bloco branco:** o vídeo volta em 1,40× e faz zoom out para 1,18× em 2 s, mesma curva, borrão 8 → 0 px.
- Conferir: `npx remotion still src/index.ts E01-VideoN out/VideoN-piscada.jpg --frame=2 --timeout 120000` (a silhueta
  branca em cima do corpo, sem sobrar no fundo).
- Depois: `../../../py ferramentas/etapas.py marcar VideoN inicio`.
