# E01 — legenda e combinações

Escolher os momentos de destaque, montar as combinações reta + serifada pelo princípio do encaixe (lacunas das letras altas,
borda alinhada, sombra mínima, conjunto centralizado) e legendar o resto uma palavra por vez. Etapa 4 do `../PROCESSO.md`.
Antes: `../PRINCIPIOS-DE-ENCAIXE.md` inteiro (a lógica e as alturas das letras).

## Ordem
1. **Destaques** pela transcrição: a palavra mais forte de cada ideia (substantivo ou verbo principal). Combinações só no
   **início** e nos **destaques** (cerca de uma a cada 3 a 4 s de fala), mais os blocos brancos. **Vídeo longo** (acima de
   ~2 min): assim só nos primeiros 20 s (o gancho); depois, só nos destaques, ~1 a cada 10–20 s (o `texto.py` pega, em cada
   janela, a frase com a palavra forte mais longa). Combinação a cada 3 s durante 10 minutos cansa e perde a força.
2. **Fora dos destaques:** uma palavra por vez, centralizada, sem animação, cada uma até a próxima entrar (nunca pisca).
   Inter Tight Bold 70 px, y 1150.
3. **Cada combinação** (Inter Tight Bold e Instrument Serif Italic):
   - a reta encaixa na lacuna acima das letras baixas da serifada e para na primeira letra alta (t 1,26 · pingo do i 1,38 ·
     acentos ~1,42 · b d f h k l 1,44); cresce até onde couber sem perder a leitura;
   - borda esquerda da reta = borda da serifada (+~10 px pelo itálico); palavra que sobra vai para o espaço ao lado e fecha a
     borda direita; se não couber, desce e termina na borda direita;
   - tamanhos visíveis: reta ~77–93 px (teto ~125), serifada ~144–190 px; conjuntos de ~610 a 820 px;
   - palavra de ligação ("do", "no", "um", "você") pequena, na mesma fonte, encaixada à esquerda da grande; se não encaixar
     (fica sobrando), mesma fonte e mesmo tamanho; nunca uma pequena sozinha numa linha em cima;
   - sem lacuna que caiba: a reta vai por cima, com **sombra mínima na palavra da frente** (no escuro preta
     `0 -0.05em 0.1em rgba(0,0,0,.55)`, no branco clara);
   - **centralizar o conjunto** (não cada linha): `medidas.centralizar`.
4. **Entrada:** reta da esquerda (70 px, desfoque 12, 0,5 s); destaque de baixo (70 px, desfoque 18, 0,65 s);
   `cubic-bezier(0.16, 1, 0.3, 1)`; cada palavra no tempo da fala.
5. **Nunca no rosto:** `ferramentas/legenda_rosto.py` (`ajustar`, chamado pelo `texto.py`) desce o texto para baixo do queixo
   (folga de 40 px) onde o rosto estiver baixo, com o zoom e a subida. O enquadramento vem antes.

## Ferramentas (de dentro de `remotion/`)
- `../../../py ferramentas/texto.py VideoN` — gera `src/VideoN/texto.json` (frases, combinações, blocos brancos, encaixe,
  centralização, descida para fora do rosto) e mostra cada combinação com os tamanhos.
- `ferramentas/encaixar.py` (`combinar`, `bloco_branco`), `ferramentas/medidas.py`, `src/Legenda.tsx` (o desenho).
- Folha: `nice -n 10 npx remotion still src/index.ts Folha-VideoN out/VideoN-folha.jpg --timeout 120000` — todas as
  combinações e blocos lado a lado, com a linha do centro em vermelho. Conferir com os próprios olhos. Vídeo longo: a folha
  tem páginas de 24 (`--frame=0`, `--frame=1`…; o número de páginas é `ceil(combinações e blocos / 24)`); conferir todas.

## Ajustes à mão (em `src/VideoN/texto.json`)
Cada combinação é `{"tipo": "bloco", "bloco": {"linhas": [...]}}`; cada linha tem `destaque`, `palavras` (`t`, `s`, `e`, e
`pequena` para a ligação encaixada), `x`, `y`, `escala` e `sombra`. Palavra solta: `{"tipo": "palavra", "p": {...}}`.
Trocar o destaque, juntar ou separar linhas e mexer em `x`/`escala` é permitido; mexeu numa linha só, somar o mesmo
deslocamento em todas para o conjunto voltar ao centro (a linha vermelha da folha). Fechar com
`../../../py ferramentas/etapas.py marcar VideoN texto` (confere que nenhuma linha passa da tela).
