# E01 — PROCESSO (editar um vídeo novo, do arquivo ao render)

Vale para anúncios e VSLs verticais de 30 s até 30 min. Vídeo acima de ~2 min: ler também a seção **"Vídeo longo"** no fim
(o `novo_video.py` avisa). Este arquivo diz **o que fazer e em que ordem, com os valores finais**. Os porquês estão em `PRINCIPIOS-DE-ENCAIXE.md` e
`PRINCIPIOS-DE-EDICAO.md`; o detalhe de cada etapa, nas habilidades de `habilidades/`.

**Automático:** "edite esse vídeo" = do vídeo em `videos/` até o render conferido, **sem parar para pedir aprovação**. Onde
haveria uma aprovação (folha do texto, volume da trilha), a trava confere sozinha e o editor confere a folha com os próprios
olhos. Correção depois de assistir vira uma versão nova (`-v2`).

A expectativa é acertar de primeira: cada etapa recebe tudo da anterior, na ordem. **Trava:** `ferramentas/etapas.py` não
deixa marcar uma etapa sem a anterior concluída (e confere o que dá para conferir); o render só sai com todas marcadas.

Tudo roda **de dentro de `estilos/E01/remotion`**, um comando por vez (o Mac continua sendo usado):
```
cd estilos/E01/remotion
../../../py ferramentas/etapas.py conferir VideoN          # onde parou
../../../py ferramentas/etapas.py marcar VideoN <etapa>    # recusa se a anterior não estiver feita
```
`VideoN` é o nome do arquivo que o painel gravou em `videos/` (ex.: `Video3.mp4` → `Video3`).

## 0. Preparar
```
../../../py ferramentas/novo_video.py VideoN
```
Liga `videos/VideoN.mp4` em `public/VideoN/video.mp4` (segundo nome do mesmo arquivo, não ocupa espaço), copia o **modelo**
`src/modelo/` para `src/VideoN/` com as constantes do vídeo (FPS, quadros, tamanho original já em pé) e registra as
composições `E01-VideoN` e `Folha-VideoN` no `src/Root.tsx`. Avisa se veio uma trilha junto (`videos/VideoN-musica.*`).
Tudo do vídeo fica em `public/VideoN/` (vídeo, voz, transcrição, máscaras, trilha) e `src/VideoN/` (código e dados).

## 1. voz — o áudio vem antes de tudo
O vídeo já chega com o áudio tratado; aqui só o nível:
```
../../../py ferramentas/voz.py VideoN          → public/VideoN/voz.wav
../../../py ferramentas/etapas.py marcar VideoN voz
```
Nível padrão de todo vídeo: **−19,5 LUFS**, pico ≤ −1 dB (os volumes dos efeitos e da trilha só valem com a voz nesse nível).
Voz gravada num canal só vai para os dois lados sozinha.

## 2. transcricao
```
../../../py ../../../ferramentas/transcrever.py public/VideoN/video.mp4 public/VideoN/transcricao.json
../../../py ferramentas/etapas.py marcar VideoN transcricao
```
Whisper no próprio Mac, com tempo por palavra (na primeira vez baixa o modelo, ~1,6 GB).

## 3. quadro e cor
- 1080×1920. Vídeo **deitado** vira em pé (o vídeo preenche a altura); vídeo que **já vem em pé** fica como está.
- **Enquadramento que acompanha a cabeça** (nunca cortar o rosto; não ficar balançando; se a pessoa sair do quadro, acompanhar):
  ```
  ../../../py ferramentas/enquadramento.py VideoN          → src/VideoN/enquadramento.json
  ```
  Detecção de rosto do macOS, 4 quadros/s. No corte seco o recorte troca no próprio corte; dentro de cada plano faz o caminho
  de menor movimento que mantém a cabeça inteira (rosto + 30 % de cada lado) na parte visível depois do zoom de 1,18, com folga.
- **Altura do rosto:** pela mediana do topo do rosto na tela (antes do zoom). **Até ~550 px: não mexe.** **Acima de ~550 px:
  o vídeo sobe até o topo do rosto ficar em ~400 px**; a subida cresce junto com o zoom de entrada, nunca corta a cabeça em
  cima, e o zoom só passa de 1,18 o necessário para não aparecer borda embaixo; se a cabeça sairia pela lateral com o zoom
  maior, o vídeo anda para o lado (folga de 40 px). Tudo calculado pelo `enquadramento.py` (`subida`, `zoom`, `lado`); a
  composição e a legenda leem sozinhas.
- Conferir 1 a 3 quadros onde a pessoa se mexe ou onde há corte (tempos em `movimentos`/`cortes` do JSON):
  `nice -n 10 npx remotion still src/index.ts E01-VideoN out/VideoN-q1.jpg --frame=<quadro> --timeout 120000` e olhar a imagem
  (cabeça inteira, sem borda preta). `out/` não vai para o pacote.
- **Cor casada com a referência**, misturada 50 % com a reta para não estourar o rosto:
  ```
  ../../../py ferramentas/casar_cor.py VideoN          → src/VideoN/cor.json  (e out/VideoN-cor.jpg, antes | depois)
  ```
  Curvas por canal com o topo em **0,72** (luzes baixas), **saturação 1,3**. Se avisar que a luz alta passou da referência,
  refazer com `--mistura 0.35`. Nunca escolher a versão que estoura o rosto.
- Bordas: desfoque **5 px**, área nítida **0,7**; vinheta **0,2** (já no modelo).
```
../../../py ferramentas/etapas.py marcar VideoN cor
```

## 4. texto (habilidade `habilidades/legenda.md`)
```
../../../py ferramentas/texto.py VideoN          → src/VideoN/texto.json
```
1. **Destaques** pela transcrição: a palavra mais forte da ideia (substantivo ou verbo principal). Combinações **só no
   início e nos destaques** (vídeo longo: ~1 a cada 10–20 s depois dos primeiros 20 s); o resto, **uma palavra por vez, centralizada, sem animação, colada (cada uma até a próxima)**,
   Inter Tight Bold 70 px, y 1150.
2. Encaixe calculado pelos princípios (`ferramentas/encaixar.py` e `medidas.py`): a reta entra na lacuna acima das letras
   baixas e para na primeira letra alta; borda esquerda alinhada (+10 px pelo itálico); reta ~77–93 px (teto 125) e serifada
   ~144–190 px; sem lacuna que caiba, a reta vai por cima e a palavra da frente ganha a **sombra mínima**; palavra de ligação
   encaixada (senão, mesma fonte e tamanho); **o conjunto centralizado**, não cada linha; nunca uma palavra pequena sozinha
   numa linha em cima.
3. Entrada: retas da esquerda (70 px, desfoque 12, 0,5 s), destaque de baixo (70 px, desfoque 18, 0,65 s), curva
   `cubic-bezier(0.16, 1, 0.3, 1)` (no `Legenda.tsx`).
4. **Legenda nunca no rosto:** o `texto.py` chama `legenda_rosto.py`, que desce cada texto para baixo do queixo (folga de
   40 px) onde o rosto estiver baixo, já contando o zoom e a subida; pode pegar um pouco do peito, nunca a cara.
5. Ler o relatório e **conferir a folha com os próprios olhos**:
   `nice -n 10 npx remotion still src/index.ts Folha-VideoN out/VideoN-folha.jpg --timeout 120000` (vídeo longo: páginas de
   24, `--frame=0`, `--frame=1`…, conferir todas). Combinação ruim
   (destaque fraco, palavra cortada, linha estranha): corrigir em `src/VideoN/texto.json` (palavras, `x`, `y`, `escala`,
   `sombra`) ou trocar os blocos brancos (etapa 6) e rodar de novo.
```
../../../py ferramentas/etapas.py marcar VideoN texto          # confere que nenhuma linha passa da tela
```

## 5. inicio — zoom e luz (habilidade `habilidades/inicio.md`)
```
../../../py ferramentas/mascaras.py VideoN          → public/VideoN/mascaras/corpo-00…08.png
../../../py ferramentas/etapas.py marcar VideoN inicio
```
- Zoom de entrada: 1 → **1,18** em **2 s**, centro no rosto (50 % 32 %), curva `cubic-bezier(0.16, 1, 0.3, 1)`, borrão
  5→0 px nos primeiros 0,35 s; fica em 1,18 depois (já no modelo).
- Duas piscadas brancas **só no corpo**, quadros **1–2 e 5–6**, com brilho branco leve. As máscaras saem dos quadros 0–8
  recortados com o MESMO centro do enquadramento (recorte de pessoa do macOS).

## 6. blocos — 2 a 3 blocos brancos e 1 a 2 desenhos no vídeo curto (habilidade `habilidades/blocos-e-desenho.md`)
Vídeo longo: as quantidades da seção "Vídeo longo" (a trava confere pela duração).
- **2 a 3 blocos brancos por vídeo curto**, cada um num bloco de frases de contexto fechado, **longe um do outro** (o `texto.py`
  escolhe frases de 6 a 12 palavras, 14 s ou mais de distância, nunca nos primeiros 4 s). Se a escolha não fechar uma ideia,
  escolher à mão e rodar de novo: `../../../py ferramentas/texto.py VideoN "12.4-15.1,38-41.6"` (intervalos em segundos).
  A frase inteira fica na tela, montando-se e sem sumir, texto #1A1A1A no branco #FEFEFE, o clímax na serifada (a maior).
- Saída do bloco (0,28 s): sobe 260 px, cresce 12 %, borra até 46 px e some; o vídeo volta em 1,40× e faz zoom out para
  1,18× em 2 s (mesma curva), borrão 8→0 (já no modelo).
- **1 a 2 animações em desenho** (vídeo longo: ~1 a cada 2–3 min), onde a fala descreve algo que se desenha: traço branco de marcador, cada traço no tempo da
  palavra, abaixo do rosto e acima da faixa da interface (y ~1300–1700). Escrever os dados em `src/VideoN/Desenho.tsx`
  (`DESENHOS`: nome, janela em segundos, traços SVG com o tempo de cada um; exemplos no próprio arquivo).
- Animação com imagens geradas: não faz parte do estilo.
```
../../../py ferramentas/etapas.py marcar VideoN blocos --desenhos <N>      # curto: 1 ou 2; longo: a faixa que ela mostrar
```

## 7. sons (habilidade `habilidades/efeitos-sonoros.md`)
Já no modelo (`src/Hook.tsx`), calculados a partir do texto e dos blocos; só conferir que nada mudou em `public/sons`.
- **Só os sons de `public/sons/`.**
- Um click por palavra das combinações e dos blocos, com a batida em **70 % do movimento da entrada** (~17 % do tempo pela
  curva; som de dois picos: o meio entre eles). Frases de 5+ palavras com o click longo (`clik.wav`), as outras com o curto
  (`clik.mp3`). Volume **0,25**.
- UI Click em cada piscada (1,2×, metade do som), riser-stop parando seco na entrada do 1º bloco, riser até a saída do 1º
  bloco, flash de câmera na entrada do 2º bloco; **sem whoosh nas saídas dos blocos**; o mesmo riser nunca perto do outro.
  Risers **0,1** (bem baixos, por baixo de tudo); UI Click e flash **0,55**.
- Vídeo longo: os blocos seguem alternando (ímpares: riser até a saída; pares: riser-stop + flash na entrada).
```
../../../py ferramentas/etapas.py marcar VideoN sons
```

## 8. trilha (habilidade `habilidades/trilha.md`)
1. **Tema** pela transcrição: `descolada`, `drama`, `emocional`, `motivacional` ou `pensativa`; **variar** entre vídeos.
2. ```
   ../../../py ferramentas/trilha.py VideoN --tema <tema>
   ```
   Faixa mais curta que o vídeo: ela é **emendada** (volta ao começo útil com fusão de 2 s, quantas vezes precisar) e o
   aviso diz quantas emendas.
   Faixa, nesta ordem: **1)** `videos/VideoN-musica.*` (enviada pelo painel); **2)** uma faixa de `musicas/<tema>/` na raiz
   do pacote (não repete a do vídeo anterior, anotada em `trilhas-usadas.md`); **3)** nenhuma: grava "sem trilha", o vídeo
   sai sem música e o editor **avisa no fim**.
3. **A música toca do começo ao fim do vídeo** (sempre `--de 0`). O melhor trecho se escolhe só pelo `--corte` (o ponto da
   faixa que toca no 1º quadro): o `trilha.py` mede a energia da faixa e faz uma subida dela cair no momento forte (a entrada
   do 2º bloco branco; sem ele, a do 1º). Corte à mão: `--corte <s>` (ver a energia com `--energia <faixa>`).
4. Grava `public/VideoN/trilha.wav` já pronta: **18 dB abaixo da voz** e **linear** (abaixa onde a música cresce e sobe onde é
   baixa, até +12 dB), entrada de 0,4 s e saída de 1,2 s. A composição só toca esse arquivo. Conferir no
   `src/VideoN/trilha.json` o `nivelA4s`: tudo perto do alvo.
```
../../../py ferramentas/etapas.py marcar VideoN trilha          # confere a trilha reta (±3 dB) e a voz no padrão
```
Se recusar (faixa com parada seca no meio): `--musica <outra faixa do tema>` ou outro `--corte`.

## 9. render
1. `../../../py ferramentas/etapas.py conferir VideoN` (tem de dizer "pode renderizar") e `nice -n 10 npx tsc --noEmit` limpo.
2. Dois quadros de prova: `--frame=2` (piscada) e um quadro dentro do 1º bloco branco, com `npx remotion still … --timeout 120000`.
3. Nome da saída: `../renders/VideoN-E01.mp4`; se já existir, `VideoN-E01-v2.mp4`, `-v3`… (nunca sobrescrever).
4. Render no Mac, com o Mac usável (tempo: ver "Tempo de render" na seção "Vídeo longo"):
   ```
   nice -n 10 npx remotion render src/index.ts E01-VideoN ../renders/VideoN-E01.mp4 --concurrency=50%
   ```
5. Conferir (decodifica inteiro, 1080×1920, tem som, duração certa):
   ```
   ../../../py ferramentas/conferir_render.py ../renders/VideoN-E01.mp4 VideoN
   ```
6. Última linha da resposta (com `-v2` se for o caso), e antes dela o aviso de "sem trilha", se houve:
   ```
   PRONTO: estilos/E01/renders/VideoN-E01.mp4
   ```

## Vídeo longo (anúncio ou VSL acima de ~2 min)
O mesmo processo, do 0 ao 9, com a densidade **proporcional e espaçada**: o que num vídeo de 40 s prende a atenção, a cada
3 s durante 10 minutos cansa e perde a força. A regra está em `ferramentas/densidade.py`; o `texto.py` escolhe por ela e a
trava (`etapas.py marcar … blocos`) confere pela duração (a do `src/VideoN/Composicao.tsx`). Vídeo de até 2 min segue as
regras de sempre.

| Evento | Vídeo curto (até 2 min) | Vídeo longo |
|---|---|---|
| Combinações de duas fontes | início e destaques (~1 a cada 3–4 s) | nos primeiros 20 s (o gancho) como no curto; depois **só nos destaques, ~1 a cada 10–20 s** (o `texto.py` pega, em cada janela, a frase com a palavra forte mais longa) |
| Blocos brancos | 2 a 3, 14 s ou mais entre eles | **~1 a cada 45–60 s, nas trocas de assunto** (frase depois de ponto final ou de pausa), nunca nos últimos 8 s; a trava aceita 40 s ou mais entre dois |
| Desenhos | 1 a 2 | **~1 a cada 2–3 min** |
| Zoom de entrada e piscadas | no começo | **só no começo** (iguais); o zoom out depois de cada bloco branco continua |
| Sons | cada evento com o seu | **cada evento com o som da sua regra**: click em cada palavra das combinações e dos blocos; os blocos alternam (ímpares: riser até a saída; pares: riser-stop + flash na entrada); UI Click só nas piscadas |
| Trilha | do começo ao fim | **do começo ao fim, emendada** se a faixa for mais curta (volta ao começo útil com fusão de 2 s); a trava confere que ficou reta no vídeo inteiro |

Faixas que a trava aceita (exemplos; a conta é a do `densidade.py`):

| Duração | Blocos brancos | Desenhos | Combinações depois dos 20 s |
|---|---|---|---|
| 3 min | 3 a 4 | 1 a 2 | 8 a 16 |
| 5 min | 5 a 7 | 1 a 3 | 14 a 28 |
| 10 min | 10 a 14 | 3 a 5 | 29 a 58 |
| 20 min | 20 a 27 | 6 a 10 | 59 a 118 |
| 30 min | 30 a 40 | 10 a 15 | 89 a 178 |

O que muda no trabalho:
- **Preparar:** o `novo_video.py` avisa "VÍDEO LONGO". Conferir o disco antes (ver "Disco", abaixo).
- **Texto:** ler o relatório do `texto.py` inteiro; bloco branco que não fecha ideia se troca à mão, passando todos os
  intervalos (`texto.py VideoN "52.1-55.0,110.4-113.2,…"`). A folha sai em páginas de 24 (`Folha-VideoN --frame=0`, `1`…):
  conferir todas.
- **Quadros de prova:** além dos do início e do 1º bloco, um no meio e um perto do fim (`--frame=<quadro>`).
- **Desenhos:** `--desenhos N` dentro da faixa que a trava mostrar; espalhados pelo vídeo, cada um onde a fala desenha algo.
- **Trilha:** preferir uma faixa longa e de clima constante; uma faixa curta é emendada sozinha (o aviso diz quantas vezes).

### Tempo de render
Medido num Mac M4 (10 núcleos, 16 GB), com outros trabalhos pesados rodando ao mesmo tempo, `nice -n 10` e
`--concurrency=50%`, fonte 4K (3840×2160, 23,976 q/s): **~1,3 s por quadro, ~30 s de render por segundo de vídeo, ou seja
~30 min por minuto de vídeo**. Estimativa honesta: **1 min ≈ 30 min · 10 min ≈ 5 h · 30 min ≈ 15 h** (com o Mac livre deve
cair, mas não foi medido). A fonte pesa: com uma cópia em 1080p do mesmo vídeo o quadro saiu ~2,5× mais rápido (medido
com `--concurrency=1`), ao custo de imagem mais mole no zoom. Render longo: deixar rodando à noite, um por vez.

### Disco
Para 30 min, além do vídeo bruto: `voz.wav` e `trilha.wav` (~350 MB cada), o render (~50 MB por minuto, ~1,5 GB) e os
temporários do Remotion. Ter **pelo menos 4–5 GB livres** antes de começar; o `enquadramento.py` usa quadros menores acima
de 5 min e apaga a pasta temporária no fim.
