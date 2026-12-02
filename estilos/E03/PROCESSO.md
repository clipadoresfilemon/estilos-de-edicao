# E03 — PROCESSO (editar um vídeo novo e acertar de primeira)

Vale para vídeos falados verticais (anúncios e VSLs) de 30 s a 30 min, sempre 1080×1920. Acima de ~2 min, leia também a seção **"Vídeo longo"** (os eventos únicos viram eventos por duração e os B-rolls vão em lotes).

Cada regra abaixo existe porque, nos primeiros vídeos do estilo, aquilo foi descoberto TARDE e custou retrabalho (o primeiro vídeo precisou de ~15 rodadas de ajuste). O objetivo é que uma sessão do zero entregue o vídeo certo na primeira entrega.

Ler antes: `CLAUDE.md` (porta) → `PRINCIPIOS-DO-E03.md` → este processo.

**"Edite esse vídeo":** o vídeo inteiro, por este processo, sem parar para pedir licença do que já está decidido aqui, até o render conferido. Nada de nuvem: transcrição, análise e render no Mac, com `nice` (o Mac continua usável). No fim, a última linha é `PRONTO: estilos/E03/renders/VideoN-E03.mp4`.

**Onde rodar:** todos os comandos saem de `estilos/E03/remotion` (`cd estilos/E03/remotion`), e todo Python vai pelo Python do pacote: `../../../py ferramentas/<script>.py …`. As ferramentas acham sozinhas a raiz do pacote, os binários do macOS (`<raiz>/ferramentas/bin/`) e o ffmpeg/npx pelo PATH.

---

## O erro de ordem que mais custou (não repetir)
| Feito tarde (custou rodada) | Fazer já na etapa |
|---|---|
| Texto da legenda com erros (VCL→VSL, "site"→"insight", "terça -feira", trecho final sem pontuação e com maiúscula no meio) | 1 — corrigir o texto inteiro logo depois da transcrição |
| Cor como filtro no quadro inteiro (ficou amarelo, depois leitoso, depois marrom demais) | rosto = o bruto; cor só por recorte da pessoa (opcional, §3-C), nunca filtro global |
| Desfoque do fundo forte demais (σ 14, depois 7, ficou 3,5 em 960×540) | cor opcional: começar em σ 3,5 |
| Microfone piscando (a máscara da pessoa pegava e soltava o microfone) | cor opcional: máscara fixa de cada objeto da frente, por cima da pessoa, e medir o pisca antes de entregar |
| Vídeo começando em rosto cheio; riser e sons entrando depois | 2 — abertura e sons fazem parte do desenho desde o início |
| Fonte trocada 3 vezes (serifada → outra serifada → Arial Rounded) e legenda no queixo | 4 — a legenda final já está decidida |
| Emenda da tela dividida cortando o cabelo, depois descendo demais, depois uma faixa preta | 4 — regra da folga (70) e da extensão de fundo, nunca preto |
| Zoom linear | 4 — todo zoom com `CURVA_ZOOM` (ease-out) |
| B-roll com faixa preta de cinema, B-roll com nomes trocados (b12a/b12b) | 3-A — conferir cada clipe entregue (cropdetect + nome pelo conteúdo) |
| B-roll cheio deitado sem `foco` (em pé mostra ~1/4 da largura) | 3-A — `foco` no desenho; o `renderizar.py` para antes |
| Render em escala 2 (4K) por engano | 6 — sempre `--scale=1` (1080×1920) |

---

## Etapas e trava
A trava local do render (`ferramentas/etapas.py`, lista em `remotion/etapas/ORDEM.json`) confere, na ordem: `transcricao`, `edicao`, `brolls`, `rosto`, `legenda`, `sons`. Marcar cada uma ao concluir:
```bash
../../../py ferramentas/etapas.py marcar VideoN <etapa> [--obs "texto"]
../../../py ferramentas/etapas.py conferir VideoN
```
O `marcar` recusa etapa fora de ordem e o que dá para conferir sozinho (texto não corrigido, desenho provisório, B-roll que falta ou é curto, sons fora da lista, trilha que falta). O `renderizar.py` não renderiza sem todas.

### 0. Preparar (um comando, ~1 min por minuto de vídeo 4K, mais a transcrição)
```bash
cd estilos/E03/remotion
../../../py ferramentas/preparar.py VideoN
```
Faz, pulando o que já existe: `public/VideoN/bruto.mp4` (clone do vídeo, sem ocupar espaço), `public/VideoN/voz.wav` (o áudio em mono), `videos/VideoN_trabalho/info.json` (tamanho, fps, duração, voz em LUFS), a **transcrição local** (`../../ferramentas/transcrever.py`, a partir de `estilos/E03`) em `src/VideoN/transcricao.json`, `pausas.json` e `LEGENDA-VideoN.md`, as **folhas de quadros** (`../../ferramentas/folhas.py`, 1 por segundo até 2 min; num vídeo longo ~180 quadros no total, 1 a cada 3 s em 8 min, 1 a cada 10 s em 30 min) em `videos/VideoN_analise/folhas/` (para ver o enquadramento, quem aparece, o que há na frente do corpo), o `enquadramento.json` (emendas do bruto + cabeça a cada 0,5 s, pelo detector de rosto do macOS) e o código do vídeo (`src/VideoN/`, cópia do `src/Modelo/`, já registrado no `Root.tsx`, com um desenho provisório).
- Olhar as folhas antes de desenhar: enquadramento, se a pessoa usa boné ou tem cabelo alto (→ `topo_cabelo_fator` 1,2 no desenho), se há microfone ou mesa na frente do corpo.

### 1. Corrigir o texto inteiro (logo depois da transcrição)
**Corrigir AGORA**, palavra a palavra, mantendo os tempos, direto em `src/VideoN/transcricao.json`. No fim, trocar o campo `"fonte"` para `"corrigido"` (a trava confere).
- pontuação completa e maiúscula só no começo de frase e em nome próprio;
- juntar palavras quebradas pelo Whisper ("terça" + "-feira" → "terça-feira", com o `s` da 1ª e o `e` da 2ª);
- siglas e termos do nicho: VSL (nunca VCL), insight, lead, funil, copy;
- nomes próprios (Cristiano Ronaldo, Elon Musk…);
- trechos rápidos no fim, que costumam vir sem pontuação.
O `LEGENDA-VideoN.md` (uma frase por linha, com o tempo) é só para ler o texto de corrido; quem vale é o JSON. Na entrega, listar as palavras de que não há certeza.
Marcar `transcricao`.

### 2. Desenhar a edição
```bash
../../../py ferramentas/rascunho.py VideoN            # desenho.json + EDICAO-VideoN.md + brolls/momentos.json
../../../py ferramentas/rascunho.py VideoN --emendas  # encaixa os cortes nas emendas do bruto
```
O rascunho escreve `src/VideoN/desenho.json` (o que o código lê), `videos/VideoN_trabalho/EDICAO-VideoN.md` (uma linha por plano: tempo, layout, fala, B-roll) e `videos/VideoN_trabalho/brolls/momentos.json` (um momento por B-roll, com a fala e a duração). Depois, ajustar o `desenho.json` à mão com estas regras:
- **Plano 1 = tela dividida desde o frame 0** (B-roll em cima). O hook (planos 1 e 2) é longo (~4 s + ~2,5 s; câmera lenta `"velocidade": 0.76` se o clipe for curto) e a saída dele é um borrão com o som de câmera de filme (`"borrao": true` no plano seguinte ao hook, `"somSaida": "camera-filme"` no plano 2).
- Rosto cheio alternando aberto (A) e fechado (B, +15 %) a cada ~2–3 s, nas pausas. Zoom lento (`"zoomLento": true`, +12 %, ease-out) em ~1 de cada 2–3 tomadas.
- B-roll quando a fala cita algo que dá para mostrar, na palavra:
  - tela dividida (C): 1,6–6 s, 1 a 2 B-rolls por bloco;
  - B-roll cheio (D) para a ênfase forte: ~2 s;
  - **1 janela TV (E)** por vídeo curto: uma sequência de prova com 3–4 planos rápidos (`planos`); no longo, 1 a cada 2–3 min;
  - **1 manchete (M)** quando a fala cita um fato: trocar um plano B por `"tipo": "M"` (rosto fechado + faixa branca logo abaixo da legenda; ver 3-B). Se a fala não cita fato, não há manchete. No longo, no máximo ~1 a cada 2 min, cada uma com o seu print (`"print": "p2"`…).
- 3 transições com borrão (a saída do hook + 2) e 1 flash (`"flash": true`, na 1ª dividida depois do hook). No longo: borrão nas trocas de assunto e flash a cada ~5 min.
- Termina em B-roll cheio, sem cartela.
- Proporção-alvo: rosto ~60 %, dividida ~25 %, B-roll cheio ~6 %, janela ~6 %, manchete ~8 % (o rascunho sai perto de rosto 60 %, dividida 28 %, cheio 9 %).
- Os sons (§5) saem dos planos sozinhos: só conferir que o desenho tem o borrão do hook e a alternância rosto ↔ B-roll.
- **Headline do hook** (`"headline"` no `desenho.json`): uma frase de 5 a 8 palavras, numa linha só, tirada da própria fala, que prenda já nos primeiros segundos (contraste, número, promessa ou curiosidade; uma palavra-chave pode ir em MAIÚSCULA). Sem ponto final. Fica na caixa vermelha na emenda do 1º quadro até o fim do hook; a legenda some enquanto ela está na tela.
- A lista de B-rolls sai daqui: em `momentos.json`, escrever **2 buscas por momento** (`"busca"`), com o que tem de aparecer (pessoas e rostos conhecidos, de preferência da cultura do público do vídeo; cena concreta, não conceito). Nunca o mesmo clipe em dois momentos (a trava confere).
- O texto sem pontuação não quebra o rascunho (toda troca de palavra serve de corte, com nota menor), mas os cortes ficam piores: corrigir a pontuação antes (§1).

Exemplo do formato do desenho (inventado; o `src/Modelo/desenho.json` tem a versão JSON):

| # | Tempo (s) | Layout | Fala | B-roll |
|---|---|---|---|---|
| 1 | 0,00–4,10 | C dividida | Quem começa cedo não ganha sempre. Ganha quem continua. | b1 (corredor cruzando a linha de chegada) |
| 2 | 4,10–6,62 | C dividida | Olha o Elon Musk: | b2 (Elon Musk em entrevista) |
| 3 | 6,62–8,40 | B fechado + borrão (entrada) | quase quebrou em 2008 | — |
| 4 | 8,40–10,10 | A aberto + zoom lento | e não parou. | — |
| 5 | 10,10–12,30 | C dividida + flash | Constância vence talento, | b3 (foguete decolando) |
| … | … | … | … | … |
| 14 | 41,20–43,00 | D cheio + borrão | todo dia. | b8 (estrada ao pôr do sol) |

Marcar `edicao`.

### 3. Onda de 4 subagentes em paralelo
**No Claude Code, use subagentes; no Codex, sem subagentes, faça os 4 em sequência** (A, B, C, D), pelos mesmos briefs.

Disparar os 4 numa mensagem só, com briefs completos (modelos na §7). Cada um tem a sua pasta (dono exclusivo) e nunca escreve na pasta do outro.

| Subagente | Dono de | Entrega |
|---|---|---|
| **A. B-rolls** (`ferramentas/brolls_lote.py` → `<raiz>/ferramentas/brolls/brolls.py`) | `videos/VideoN_trabalho/brolls/`, `public/VideoN/brolls/` | os clipes cortados, conferidos e com nomes `bN.mp4` / `jN.mp4` |
| **B. Prints** (`ferramentas/prints.py`) | `public/VideoN/prints/` | o print real da matéria + a faixa de manchete (ou a imagem de apoio, ou nada) |
| **C. Rosto e trilha** (`ferramentas/trilha.py`, `ferramentas/cor.py` opcional) | `public/VideoN/trilha.wav`, `src/VideoN/trilha.json`, `public/VideoN/rosto_cor.mp4` e `mascara*` | a trilha nivelada; o enquadramento conferido; a cor por recorte só se pedida |
| **D. Montagem** (Remotion) | `src/VideoN/` (menos `trilha.json`) | a composição `VideoN` pronta a partir do desenho, com headline, sons, legenda e manchete |

O editor (sessão principal) fica livre para conferir o que chega. O código já aponta para `brolls/bN.mp4`, `prints/p1_faixa.png`, `trilha.wav` e `rosto_cor.mp4`; enquanto o arquivo não existe, usa o bruto (o Studio não quebra) ou fica sem (trilha, faixa).

**Por que 4 e não mais ou menos (lições dos primeiros vídeos):**
- Funcionou bem: leitores em paralelo na análise da referência (cada um com um trecho) e subagentes donos de uma pasta.
- Deu errado:
  - mandar um brief com texto provisório ("TAREFA_BASE") — nunca mandar brief incompleto;
  - limitar o subagente da cor a "só filtro SVG/CSS" — o caminho certo era o recorte;
  - pedir um fator (0,8) sem medir — o subagente mediu e era 1,05;
  - deixar o subagente da tela dividida escolher sozinho como preencher a falta de topo — ele pôs uma faixa preta.
- Regra: o brief diz o caminho profissional, as proibições (nunca preto, nunca linear, nunca filtro global no rosto) e o que medir. Ele não deixa essas decisões em aberto.
- Ajustes pequenos (uma constante, um nome de arquivo) o editor faz direto; qualquer coisa com mais de ~3 passos vai para subagente. Abrir um subagente para trocar um número só atrasa.

Ao fim da onda: marcar `brolls`, `rosto`, `legenda` e `sons` (nessa ordem; a trava confere cada uma).

### 4. Valores que já estão decididos (o subagente D aplica; não perguntar)
Estão no `src/Modelo/` e nos componentes; não mexer sem motivo.
- **Legenda:** Arial Rounded MT Bold (`public/fontes/ArialRoundedBold.ttf`), **#FFD60A**, **74 px**, espaçamento **−1**, contorno preto de **2,4 px** (8 direções, 0,92) + sombras `0 3px 6px .85` e `0 4px 22px .75`. 1 a 3 palavras (quase sempre 2), quebra na pontuação e em pausa > 0,25 s, cada grupo 0,4–1,0 s, troca seca, some nas pausas.
  - Altura por layout: **rosto cheio (A/B/M) 1200 px** (no peito; o modelo desce se o queixo pedir: topo das letras ≥ 110 px abaixo do queixo); dividida, B-roll cheio e janela **931 px**.
  - Manchete com o topo em (altura da legenda do fechado) + 62.
- **Headline:** caixa vermelha **#D7261E**, raio 16, padding `4px 22px 8px`, letra branca Arial Rounded **64 px** (diminui só se não couber em 1000 px), contorno `5px rgba(60,0,0,.75)` por fora da letra, sombra `0 2px 3px .45`, uma linha, centrada na emenda (950 px), do 1º quadro até o fim do hook.
- **Tela dividida:** emenda a **950 px** (49,5 %). Rosto embaixo com a cabeça do tamanho da referência (rosto ~416 px de largura na tela; escala mínima = cobrir a largura). Topo do cabelo (cy − `topo_cabelo_fator` × largura do rosto; **1,05** cabelo curto, **1,2** boné ou cabelo alto) a **`FOLGA_CABELO` = 70 px** abaixo da emenda, no ponto mais alto do plano (`posRostoDividida`). Se faltar imagem em cima, preencher com a extensão de fundo desfocada (já está no `Rosto.tsx`: o mesmo plano ×1,35, blur 34, brilho 0,85, fusão de 140 px), **nunca preto**.
- **Zoom:** `CURVA_ZOOM = Easing.bezier(0.16, 1, 0.3, 1)` em todo zoom e push-in. Fechado = +15 %; zoom lento = +12 %. Saltos de zoom (troca seca) e borrão ficam como estão.
- **B-roll:** look lavado (cheio e janela: `FiltroBroll` — saturação 0,55, pretos +0,10, teto 0,86, gama 0,8; metade de cima da dividida: `saturate(.6) brightness(1.06) contrast(.88)`). Push-in de 10–30 % com a curva (dividida 0,15–0,18; cheio 0,08–0,12).
- **Janela TV:** 13–87 % × 28–72 %, raio 70, borda mole, vinheta forte, fundo preto (o único preto permitido). Planos internos de 0,25–1,1 s.
- **Borrão:** 8 quadros, 4 de cada lado do corte (zoom 1,15→1 e blur 24→0 na entrada; 1→1,08 e 0→24 na saída).
- **Flash:** 2 quadros na entrada de uma dividida (cima estourada quase branca, véu claro do B-roll sobre o rosto), 1 vez por vídeo.
- **Cortes no quadro seguinte à emenda** (`proxQuadro`): nenhum corte deixa 1 quadro do outro lado da emenda do bruto.

### 5. Sons (o subagente D confere; saem dos planos, nunca à mão)
Só os sons de `public/sons/` (lista em `public/sons/ENVIADOS.txt`). Volumes medidos com ebur128 contra a voz; cada som ~9–10 dB abaixo dela. Os valores do modelo valem para a voz a −22,7 LUFS; o `rascunho.py` calcula `voz_volume` (ganho da voz até −22,7, com o pico abaixo de −0,3 dB) e `efeitos_fator` para qualquer voz.

| Quando | Som | Posição | Volume (modelo, × `efeitos_fator`) |
|---|---|---|---|
| frame 0 | `riser.wav` | começo, 6 s, fade de saída 0,4 s | 0,11 |
| saída do B-roll do hook | `camera-filme.mp3` (trecho 15,00–16,60 s do arquivo) | o estalo (16,01 s) cai no corte; fade in de 0,35 s e fade out de 0,3 s; o corte é borrão | 0,23 |
| rosto → B-roll (entrar na janela) | `click.wav` e `camera.mp3`, **revezando** | o ataque cai no corte (click 0,025 s; câmera 0,346 s) | 0,45 / 0,27 |
| B-roll → rosto (voltar para a pessoa) | `riser-saida.mp3` | o pico (1,86 s) cai no corte; **um sim, outro não** | 0,49 |

B-roll para B-roll não leva som. A lista é calculada a partir dos planos (`SONS_JANELA`). (Com a voz a −20,9 LUFS, os volumes medidos foram 0,14 / 0,28 / 0,56 / 0,33 / 0,6.)

**Trilha:** todo vídeo tem música do começo ao fim, abaixo da voz, com volume linear, **18 dB abaixo da voz**, variando a faixa entre vídeos. Prioridade: 1) `videos/VideoN-musica.*` (subida pelo painel); 2) uma faixa de `<raiz>/musicas/<tema>/` pelo tema da transcrição (descolada, drama, emocional, motivacional, pensativa); 3) nenhuma: o vídeo sai sem trilha e isso é dito no fim.

### 6. Conferir e renderizar (o editor)
```bash
../../../py ferramentas/renderizar.py VideoN
```
1. Para antes de gastar se: B-roll cheio deitado sem `foco`, clipe mais curto que o trecho usado, etapa faltando, fonte faltando ou `tsc` com erro. Avisa (sem parar) clipe em pé na metade de cima e clipe com menos de 720 px.
2. **Folha de quadros:** o meio de cada plano (até 12) em escala 0,5, numa imagem só → `videos/VideoN_trabalho/folha.jpg`. **Olhar** (ler a imagem):
   - cabelo inteiro na dividida;
   - headline inteira numa linha, na emenda;
   - legenda no peito e legível no branco;
   - nada preto além da janela;
   - B-roll sem faixa preta e com o que a fala cita;
   - manchete abaixo da legenda, sem cobrir o rosto.
   Se algo estiver errado: corrigir o desenho ou o arquivo e rodar de novo (o render ainda não começou se você interromper aqui; senão, a versão nova sai como `-v2`).
3. **Render local:** `nice -n 10 npx remotion render src/index.ts VideoN ../renders/VideoN-E03.mp4 --concurrency=50% --scale=1 --timeout=120000` (o script já roda isso; versão nova = `-v2`, nunca sobrescrever). Tempo: ~5,5 min por minuto de vídeo num Mac M4 ocupado (ver "Vídeo longo").
4. **Conferência:** decodifica inteiro sem erro, tem som, loudness ~−21 LUFS (aviso fora de −24 a −18), duração igual à do desenho.
5. Última linha: `PRONTO: estilos/E03/renders/VideoN-E03.mp4`. Antes dela, em 2–4 linhas: o que entrou (B-rolls, manchete ou não, trilha ou "sem trilha"), as palavras de que não há certeza e o que foi gerado (imagem de apoio não é foto real).

---

## Vídeo longo (anúncio ou VSL acima de ~2 min)
O E03 aguenta até 30 min (1080×1920) sem mudar de estilo: o mesmo processo, as mesmas etapas e a mesma trava. O que muda é que, num vídeo longo, o que era "1 por vídeo" vira "1 a cada tanto tempo", e a lista de B-rolls vira lotes. O `rascunho.py` já faz isso sozinho quando o vídeo passa de 2 min (`comum.LONGO_S`).

**O que continua igual:** o hook (plano 1 em tela dividida desde o frame 0, headline vermelha, riser, saída com borrão e câmera de filme), a alternância de rosto aberto e fechado a cada ~2–3 s, o zoom lento em 1 de cada 2–3 tomadas, a legenda, os sons das janelas, a trilha do começo ao fim e o fim em B-roll cheio. As proporções do estilo continuam: **rosto ~60–65 %, dividida ~25 %, B-roll cheio ~6 %** (o rascunho sai perto de rosto 65 %, dividida 25 %, cheio 6 %, janela 2–3 %).

**O que vira por duração:**
| Evento | Vídeo curto | Vídeo longo |
|---|---|---|
| Ritmo | ciclo rápido o vídeo todo | ciclo rápido só nos primeiros ~20 s; depois assenta: rosto ~2,6 s, dividida ~4 s (2,4–6 s, 1 a 2 B-rolls por bloco), cheio ~2 s |
| Janela TV (E) | 1 por vídeo | ~1 a cada 2–3 min (a 1ª perto de 1 min 30 s), sempre com borrão na entrada |
| Manchete (M) | 1, se a fala cita um fato | só quando a fala cita um fato, no máximo ~1 a cada 2 min; cada uma com o seu print (`prints.py materia/faixa … --id p2`, e `"print": "p2"` no plano M) |
| Borrão | saída do hook + 2 + o fim | saída do hook, entrada de cada janela, **trocas de assunto** (o rascunho marca fim de frase seguido de pausa ≥ 0,6 s, no máximo 1 a cada ~45 s; o editor move para a troca de assunto de verdade) e o fim |
| Flash | 1 (1ª dividida depois do hook) | 1 a cada ~5 min |
| B-roll | onde a fala cita algo | **só** onde a fala cita algo que dá para mostrar: o rascunho marca os lugares pelo ritmo, e o editor troca por rosto (C/D → A/B) todo B-roll que a fala não sustenta. **Nunca repetir clipe** (nem o mesmo trecho do mesmo vídeo): a trava confere no `edicao` (mesmo nome em dois planos) e no `brolls` (mesmo link com trechos sobrepostos) |

**B-rolls em lotes:** cada momento do `momentos.json` leva o `"lote"` do trecho (1 lote a cada 5 min: lote 1 = 0–5 min, lote 2 = 5–10 min…). Um vídeo de 10 min fica com ~40–50 momentos; um de 30 min, com ~120–150 (menos depois que o editor tira os que a fala não sustenta). Cada lote tem a sua pasta (`videos/VideoN_trabalho/brolls/lote_N/`):
```bash
../../../py ferramentas/brolls_lote.py candidatos VideoN --lote 2
../../../py ferramentas/brolls_lote.py baixar VideoN --lote 2 --paralelo 4
```
O `candidatos` não oferece de novo um link já oferecido para outro momento ou lote, e apaga as prévias depois das folhas (o disco não enche); o `baixar` recusa trecho repetido. Os nomes (`b1…bN`, `j1…jN`) são únicos no vídeo inteiro.

**Os 4 subagentes num vídeo longo** (a mesma onda da §3, com a carga redividida; no Codex, em sequência):
| Subagente | Dono de | No vídeo longo |
|---|---|---|
| **A1. B-rolls, 1ª metade** | `brolls/lote_1…lote_k/` e os `bN`/`jN` desses lotes | os lotes da 1ª metade do vídeo, **um lote por vez** (candidatos → olhar todas as páginas → escolha → baixar com `--paralelo 4`) |
| **A2. B-rolls, 2ª metade** | `brolls/lote_k+1…/` e os `bN`/`jN` desses lotes | os lotes da 2ª metade, do mesmo jeito (os dois juntos = no máximo 8 downloads ao mesmo tempo) |
| **B+C. Prints, rosto e trilha** | `public/VideoN/prints/`, `trilha.wav`, `trilha.json` (e a cor, se pedida) | todas as manchetes (`--id p1`, `p2`…), o enquadramento conferido nas folhas e a trilha (`trilha.py` emenda as faixas do tema com cruzamento de 3 s quando a música é mais curta que o vídeo) |
| **D. Montagem** | `src/VideoN/` (menos `trilha.json`) | confere o desenho inteiro (`EDICAO-VideoN.md`), os borrões nas trocas de assunto, os `print` dos planos M, `tsc` e no máximo 6 quadros de conferência espalhados pelo vídeo |
Os briefs são os da §7, com o lote ou a lista de manchetes escrita no brief. A cor por recorte (§7-C, opcional) num vídeo de 30 min leva horas: só se pedirem, e avisando o tempo antes.

**O código aguenta o longo:** o `VideoN.tsx` calcula tudo da linha do tempo uma vez e, por quadro, só faz buscas binárias (legenda, plano do quadro, enquadramento); no render, só os planos perto do quadro atual entram na árvore. O `enquadramento.py` lê o bruto em blocos (memória pequena) e a trilha é gerada em blocos de 10 s. O Studio abre um vídeo de 30 min, mas fica lento na linha do tempo: para conferir, prefira `remotion still` em pontos escolhidos.

**Tempo e disco (medidos):** medido num Mac M4 (10 núcleos, 16 GB), bruto 4K de 49 s, 10 s renderizados (`--frames=0-299`, `nice -n 10`, `--concurrency=50%`, `--scale=1`): **331 s para 10 s de vídeo (~33 s por segundo, ~5,5 min por minuto de vídeo)**, com outro render pesado rodando ao mesmo tempo no Mac (carga 55–77) — é o teto honesto; com o Mac livre deve sair mais rápido, mas isso não foi medido. Inclui o pacote do Remotion (~30–60 s, uma vez por render). Estimativa só do render:
| Vídeo | Render (Mac M4, ocupado) | B-rolls (busca + escolha + baixar) | Saída |
|---|---|---|---|
| 1 min | ~5–6 min | ~10–15 min (~10 B-rolls) | ~50 MB |
| 10 min | ~55 min | ~40–60 min (~45 B-rolls, 2 lotes em paralelo) | ~520 MB |
| 30 min | ~2 h 45 min | ~1 h 30 min a 2 h (~120–150 B-rolls) | ~1,6 GB |
Mais o `preparar.py` (~1 min por minuto de bruto 4K; o bruto de 8 min em 1080p levou 4 min 45 s com o Mac ocupado) e a transcrição. O render de um vídeo longo não retoma se for interrompido: deixar o Mac livre (de preferência à noite). O `renderizar.py` escreve a estimativa antes de começar e para se não houver ~3× o tamanho da saída livre no disco.

---

## 7. Briefs (modelos para os subagentes; copiar e preencher)
Todo brief leva: o nome do vídeo, a pasta de que o subagente é dono, os caminhos exatos, o que medir e as proibições. Nunca mandar brief com texto provisório.

### A. B-rolls
- Ferramenta: `../../../py ferramentas/brolls_lote.py` (usa `<raiz>/ferramentas/brolls/brolls.py`; ler `<raiz>/ferramentas/brolls/COMO-USAR.md`). Pasta: `videos/VideoN_trabalho/brolls/` e `public/VideoN/brolls/`.
- Passos:
  1. conferir as buscas de `momentos.json` (2 por momento, em inglês ou português, com o nome de quem tem de aparecer);
  2. `brolls_lote.py candidatos VideoN` → olhar **TODAS** as páginas `folhas/pagina_N.jpg` antes de escolher (já aconteceu: clipe na janela errada, desenho animado, pessoa longe demais);
  3. escrever `escolha.json` (`{"id": "b1", "c": 2, "de": 1.5, "ate": 7.5}`; `"foco": "70% 40%"` em todo B-roll cheio deitado; `"url"` no lugar de `"c"` para um link de Instagram, TikTok, X ou Pinterest achado à parte, como o COMO-USAR ensina) — o trecho com folga de ~0,5 s além da duração do plano;
  4. `brolls_lote.py baixar VideoN` → baixa em lote, sem áudio, 30 fps, corta a faixa preta e confere de novo com cropdetect.
- Depois da entrega:
  - conferir cada clipe **pelo conteúdo** contra o momento (`brolls.py conferir public/VideoN/brolls/bN.mp4` gera a folha do clipe) — nomes trocados já custaram rodada;
  - nenhuma faixa preta sobrando (a 2ª conferência corta; olhar a folha);
  - avisar clipe com menos de 720 px de largura (fica mole na metade de cima) e buscar outro se der;
  - corte de cena dentro do trecho usado: ajustar o `ini` no `desenho.json` (avisar o D) ou baixar outro trecho.
- Login ou CAPTCHA no navegador: parar e avisar; nunca digitar senha. Nada de banco de vídeo (stock).
- Relatar a tabela: B-roll, fonte, trecho e o que aparece.

### B. Prints (manchete)
Só se o desenho tiver um plano M.
1. Matéria real sobre o fato citado (de preferência na língua do vídeo): achar o link (busca na web) e fazer o print com `prints.py materia VideoN "<link>"` (Chrome headless, 3×). Olhar o print: login, paywall, CAPTCHA ou página quebrada = outra matéria. Ler o título real.
2. `prints.py faixa VideoN "<título real>"` → `p1_faixa.png`: retângulo branco com o título real, sem serifa, negrito, até 2 linhas, ~1000 px. Não imitar a página nem a marca do site.
3. Sem matéria real: uma imagem de apoio neutra pelo `codex exec` (`prints.py apoio VideoN bN "<o que mostra>"`, se o comando `codex` existir) e o plano M vira um B-roll (C ou D) com essa imagem como `broll` — dizer no fim que é imagem gerada. Sem `codex`: o M volta a ser B e o vídeo segue sem manchete.
- Relatar: link, título e o que foi feito (faixa, apoio ou nada).

### C. Rosto e trilha
1. **Enquadramento:** abrir `src/VideoN/enquadramento.json` e as folhas; conferir que há rosto nas amostras dos planos C e que o `topo_cabelo_fator` do desenho combina (boné ou cabelo alto → 1,2). Avisar o D se precisar.
2. **Trilha:** escolher o tema pela transcrição e rodar `../../../py ferramentas/trilha.py VideoN --tema <tema>` (a música subida pelo painel ganha sozinha). Conferir que o nível a cada 4 s fica reto (±3 dB do alvo). Sem música: anotar "sem trilha".
3. **Cor por recorte — OPCIONAL** (a regra do estilo é o rosto = o bruto; fazer só se pedirem o look quente da referência). Caminho obrigatório, sem filtro no quadro inteiro (`ferramentas/cor.py`, binários `mascara_video`, `recortar_objeto` e `recortar_corpo` de `<raiz>/ferramentas/bin/`):
   1. `cor.py mascara VideoN` → máscara da pessoa (Vision, `accurate`, reaproveitando o request e recomeçando nos cortes) em ~960 px + limpeza de manchas soltas;
   2. `cor.py frente VideoN <segundo>` → máscara fixa do que fica na frente do corpo (microfone, mesa, copo), aplicada POR CIMA da pessoa (pessoa × (1 − frente)); escolher um segundo com a mão longe do objeto e olhar a máscara. É o que evita o pisca. Câmera que se mexe: pular a frente;
   3. look = cor v5: fundo σ 3,5 em 960 px (σ 1 colado na silhueta, transição de profundidade), bokeh σ 1,5, matiz +30°, saturação × 0,40, curvas quentes e escuras; pessoa com balanço de branco e curvas da v5; borda da pessoa macia (σ 4 + curva); vinheta 0,40. Num fundo claro, o bokeh clareia demais: avisar em vez de entregar;
   4. `cor.py quadro VideoN <s>` em 4 pontos (com mão em movimento) e olhar contra o bruto;
   5. `cor.py video VideoN` (mesmo número de quadros do bruto, CRF 16, sem áudio; leva vários minutos, com `nice`);
   6. `cor.py pisca VideoN`: a variação quadro a quadro da luz na frente tem de ficar ≤ à do bruto e a correlação com a máscara, baixa ("PISCA OK"). Senão, apagar o `rosto_cor.mp4` (o vídeo volta ao bruto) e avisar.

### D. Montagem (Remotion)
- O `preparar.py` já copiou o modelo para `src/VideoN/VideoN.tsx` e registrou no `Root.tsx`. Os componentes ficam em `src/componentes/` e não se mexe neles sem motivo. Tudo que muda está no `desenho.json`.
- Conferir no `desenho.json`: a headline (uma linha, 5–8 palavras); `ini` de cada B-roll no melhor momento do clipe (sem corte de cena dentro do trecho); `foco` em todo D deitado; `planos` da janela; o M com `"manchete"` (texto de reserva; a faixa do B entra sozinha); `velocidade` 0,76 no hook se o clipe for curto; o borrão no fim do hook, em +2 cortes e no último plano; o flash numa dividida.
- Textos de `transcricao.json` já corrigidos; a legenda sobe para o peito sozinha nos planos de rosto (`centroLegenda`).
- `npx tsc --noEmit` limpo e no máximo 4 quadros de conferência (`npx remotion still src/index.ts VideoN ../videos/VideoN_trabalho/q<n>.png --frame=<n> --scale=0.5 --timeout=120000`), olhando: cabelo na dividida, legenda no peito, headline numa linha.

---

## 8. Erros técnicos já resolvidos (não cair de novo)
- `remotion still` sem `--timeout 120000` estoura carregando a raiz.
- O ffmpeg do Homebrew pode não ter `drawtext`: texto em imagem vai pelo Pillow (é o que o `prints.py` faz).
- OffthreadVideo com `trimBefore` além do fim do clipe = preto. Conferir a duração de cada clipe contra o início e o tempo usado (há clipe de 4 s) — o `renderizar.py` para antes.
- B-roll de baixa resolução (414×270) fica mole na metade de cima: avisar, ou buscar outro.
- Bruto 4K com quadro-chave espaçado demora para entregar o 1º quadro: o `Rosto.tsx` já espera até 180 s.
- Render sempre `--scale=1` (1080×1920).
- O Studio pisca preto enquanto carrega os vídeos ao vivo; não é defeito do render. Ele trava com dezenas de recargas seguidas: se travar, fechar a aba e abrir de novo.
- Nunca registrar o `Modelo` no `Root.tsx` (não tem bruto nem B-rolls: o Studio e o render quebram).
