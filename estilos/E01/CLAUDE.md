# E01 — porta do estilo

Vídeos verticais (1080×1920) de uma pessoa falando para a câmera — anúncios e VSLs, de 30 s até 30 min —, editados no
Remotion: zoom de entrada com duas piscadas brancas no corpo, combinações de texto em duas fontes (Inter Tight Bold +
Instrument Serif Italic) encaixadas pelas letras altas, o resto da fala uma palavra por vez, blocos brancos com a frase
inteira, desenhos de marcador, cor casada com a referência, efeitos sonoros sincronizados e trilha baixa e linear do começo
ao fim. No vídeo curto (até 2 min): 2 a 3 blocos brancos e 1 a 2 desenhos; no longo, a densidade é proporcional e espaçada
(seção "Vídeo longo" do `PROCESSO.md`; regra em `remotion/ferramentas/densidade.py`). Tudo roda no Mac.

## Ler, nesta ordem
1. **`PROCESSO.md`** — o que fazer e em que ordem, com os valores finais. "Edite esse vídeo" = o vídeo inteiro por ele,
   sem parar para pedir aprovação, até o render conferido e a linha `PRONTO: estilos/E01/renders/VideoN-E01.mp4`.
2. `PRINCIPIOS-DE-ENCAIXE.md` (texto) e `PRINCIPIOS-DE-EDICAO.md` (rosto, blocos, animação, som, trilha) — os porquês.
3. As habilidades de cada etapa, em `habilidades/` (o PROCESSO diz quando abrir cada uma).

## O que tem aqui
| Pasta / arquivo | O que é |
|---|---|
| `videos/` | o painel grava aqui `VideoN.mp4` (e, se houver, `VideoN-musica.*`) |
| `renders/` | a saída: `VideoN-E01.mp4` (versão nova = `VideoN-E01-v2.mp4`; nunca sobrescrever) |
| `remotion/` | o projeto Remotion 4.0.535: componentes em `src/`, o **modelo** em `src/modelo/` (copiado para `src/VideoN/` a cada vídeo), ferramentas em `ferramentas/` (a densidade por duração em `densidade.py`), sons e fontes em `public/`, a trava das etapas em `etapas/` |
| `habilidades/` | `legenda.md`, `inicio.md`, `blocos-e-desenho.md`, `efeitos-sonoros.md`, `trilha.md` |
| `referencias/referencia-cor.png` | a paleta da imagem de referência da cor (mesmo histograma; é o que o `casar_cor.py` usa) |
| `trilhas-usadas.md` | a faixa de cada vídeo (o `trilha.py` anota; serve para variar) |

## Regras que valem sempre
- Só os sons de `remotion/public/sons/` (lista em `ENVIADOS.txt`). Só as duas fontes de `remotion/public/fontes/` (OFL).
- Legenda nunca no rosto. Nada importante nos 270 px de cima da tela.
- Trabalhar só dentro desta pasta. Python sempre pelo `../../../py` (de dentro de `remotion/`).
- A trava `remotion/ferramentas/etapas.py` não deixa uma etapa passar sem a anterior; o render só depois de todas.
