---
name: cortar-silencios
description: Corta os silêncios de um vídeo falado (anúncios, VSLs, aulas, qualquer vídeo para a câmera, até 30 min ou mais) — tira o máximo de pausa possível e deixa o vídeo dinâmico sem cortar nenhuma palavra, no próprio Mac. Use quando pedirem "corta os silêncios", "tira as pausas", "deixa mais dinâmico", "jump cut", "corta o vídeo", ou antes de editar um vídeo bruto num dos Estilos de Edição.
---

# Cortar silêncios

Ferramenta: `ferramentas/cortar_silencios.py`, na pasta dos Estilos de Edição (esta skill fica em `habilidades/cortar-silencios/`;
a raiz é dois níveis acima: `../..`). Rode sempre de dentro da raiz, com o Python do pacote:

```
./py ferramentas/cortar_silencios.py <video.mp4>                    # corta no lugar; o original fica como <nome>-bruto.mp4
./py ferramentas/cortar_silencios.py <video.mp4> --saida <saida.mp4>  # não mexe no original
./py ferramentas/cortar_silencios.py <video.mp4> --so-medir           # só diz quanto vai sair
```

## Como decide (não mudar sem motivo)
- Transcrição por palavra (Whisper no Mac) **e** volume do áudio a cada 10 ms, juntos: onde há palavra não se corta; onde o
  áudio fica mudo por 0,25 s ou mais, a pausa sai, mesmo que o Whisper tenha esticado a palavra por cima dela.
- Folga de 0,05 s antes e 0,07 s depois da borda da voz medida. Toda pausa acima de ~0,17 s vira ~0,12 s: corte seco, dinâmico.
- Cortes no quadro exato (imagem e som do mesmo tamanho, sem perder sincronia) e 4 ms de fade no som em cada emenda.
- Vídeo HDR de iPhone continua HDR (HEVC 10 bits); o resto sai em H.264 de alta qualidade.

## Conferir (sempre)
1. A conta impressa (antes → depois, quantos cortes).
2. **Nenhuma palavra cortada:** transcreva o cortado (`./py ferramentas/transcrever.py`) e compare a quantidade e a sequência de
   palavras com a do original. Diferença só de grafia (número por extenso, por exemplo) é o Whisper, não corte. Se faltar
   palavra, rode de novo com o original (`-bruto`) e mais folga (aumente `DEPOIS` no script para 0,10) e avise.
3. Duração do som igual à da imagem no `ffprobe`.

Num Estilo de Edição, o corte vem **antes de tudo** (antes da transcrição do estilo): o estilo trabalha em cima do vídeo cortado.
