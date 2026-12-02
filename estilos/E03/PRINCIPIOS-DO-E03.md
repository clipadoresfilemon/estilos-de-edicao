# Princípios do E03 (o que é só deste estilo)

A referência medida está em `referencias/FICHA-DO-ESTILO.md`. O que está aqui vale por cima dela.

## Abertura
- **O vídeo sempre começa em tela dividida**, com B-roll em cima já no frame 0, e a **headline** numa caixa vermelha na emenda até o fim do hook (a legenda some enquanto ela está na tela).
- **Riser no início, sempre:** `riser.wav`, ~10 dB abaixo da voz, com fade de saída curto.
- **Saída do B-roll do hook:** som de câmera de filme (`camera-filme.mp3`, trecho do apito do flash até o disparo). Fade in e fade out. **O disparo cai exatamente no corte**, e o corte é a transição com borrão.

## Sons das janelas
- **Entrar numa janela** (do rosto para um B-roll): `click.wav` e `camera.mp3` se revezam (click, câmera, click…). O ataque cai no corte.
- **Sair da janela e voltar para a pessoa:** riser curto (`riser-saida.mp3`) com o pico no corte, **um sim, outro não**, para não repetir demais.
- B-roll para B-roll não leva som. Todos os sons ficam ~8–10 dB abaixo da voz (medido com ebur128).
- Só os sons de `remotion/public/sons/` (lista em `ENVIADOS.txt`).
- **Trilha em todo vídeo**, do começo ao fim, 18 dB abaixo da voz e com volume linear, variando a música entre vídeos.

## Imagem
- **Zoom nunca linear:** todo zoom (zoom lento do rosto, push-in dos B-rolls) começa rápido e vai freando até quase parar. Curva `CURVA_ZOOM = Easing.bezier(0.16, 1, 0.3, 1)`.
- **Rosto = o próprio bruto, sem filtro.** Nunca filtro de cor no quadro inteiro. Quando pedirem o look quente da referência, a cor é **por recorte da pessoa** (opcional, `ferramentas/cor.py`, valores da cor v5):
  - fundo desfocado como lente (σ 3,5 em 960 px), com os realces em bokeh, escuro, âmbar/marrom (matiz +30°, saturação × 0,40; o vermelho vira marrom), borda macia em volta da pessoa;
  - pessoa com pele natural levemente quente e roupa com a cor dela (nunca toda amarela ou marrom);
  - objetos na frente do corpo (microfone) têm máscara fixa própria, por cima da pessoa, senão piscam.
- **B-roll com o look de material encontrado:** mais claro, lavado e menos saturado que a pessoa.
- **Tela dividida:** a cabeça nunca é cortada pela emenda, como na referência, mas sem descer demais: o topo do cabelo fica ~70–140 px abaixo da emenda. Se sobrar faixa em cima, ela é preenchida pelo próprio fundo ampliado e desfocado, nunca preta.
- **Transições com borrão** (8 quadros) em alguns cortes (a saída do hook + 2 + o fim); o resto é corte seco. Um flash de 2 quadros por vídeo.
  Num vídeo longo (anúncio ou VSL acima de ~2 min) os eventos únicos viram eventos por duração: o borrão marca as trocas de assunto, o flash volta a cada ~5 min (ver `PROCESSO.md`, "Vídeo longo").

## Legenda
- Fonte **Arial Rounded MT Bold** (`remotion/public/fontes/ArialRoundedBold.ttf`), **amarela #FFD60A bem visível**, 74 px, **espaçamento −1**, contorno preto de 2,4 px e sombra forte (para ler também em roupa branca). 1 a 3 palavras por vez (quase sempre 2), troca seca, some nas pausas.
- Altura: **no peito (1200 px) quando a pessoa está em tela cheia**, nunca no queixo; 931 px (meio) na tela dividida, no B-roll cheio e na janela. A manchete fica logo abaixo da legenda.
- O texto é corrigido inteiro antes de entrar no vídeo: pontuação, maiúsculas, siglas (VSL) e palavras do nicho (insight).
- (Duas fontes serifadas foram testadas e saíram.)

## Headline
- Uma frase de 5 a 8 palavras, **numa linha só**, tirada da própria fala; uma palavra-chave pode ir em MAIÚSCULA.
- Caixa vermelha #D7261E arredondada, letra branca Arial Rounded 64 px com contorno escuro por fora, centrada na emenda.

## B-roll
- Real, de pessoas e rostos conhecidos (da cultura do público do vídeo e do mundo), pela ferramenta do pacote (`ferramentas/brolls/brolls.py`, todas as redes que ela aceita). Nada de banco de vídeo.
- Só quando a fala cita algo que dá para mostrar. **Nunca o mesmo clipe duas vezes** no mesmo vídeo (num vídeo longo são dezenas de B-rolls: cada momento busca o seu).
- Prints de matéria: print real do site (Chrome headless). Se não houver, imagem de apoio neutra pelo `codex exec`, dita claramente; sem ela, segue sem manchete.

## Como trabalhar
- Processo completo, para acertar de primeira: `PROCESSO.md`.
- Não pedir para renderizar: no fim do vídeo, renderizar no Mac, conferir e entregar.
- Sempre o caminho mais profissional, mesmo que dê mais trabalho: evita retrabalho de ajuste.
- Usar subagentes em paralelo para agilizar (no Codex, as mesmas etapas em sequência).
