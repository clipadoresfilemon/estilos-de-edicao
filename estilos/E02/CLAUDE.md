# E02 "manchete" — porta do estilo

Vídeo vertical 1080×1920 (anúncio ou VSL, de 30 s a 30 min) feito só com ffmpeg + Pillow (sem Remotion): imagem parada
em cima, manchete de 2 linhas numa tarja vermelha, a pessoa falando embaixo, legenda amarela palavra por palavra e
trilha. Simples de propósito: sai em poucos minutos no próprio Mac, e um vídeo de 30 min não quebra (ver "Vídeo longo"
no `PROCESSO.md`).

## Ler, nesta ordem
1. **`PROCESSO.md`** — o vídeo inteiro em 4 passos. "Edite esse vídeo" = do vídeo ao render, sem parar para aprovação.
2. `PRINCIPIOS-DO-E02.md` — o jeito do estilo, com as medidas das referências.

## O que tem aqui
| Pasta / arquivo | O que é |
|---|---|
| `ferramentas/e02.py` | o estilo inteiro: `preparar`, `imagem`, `finalizar`, `conferir` |
| `fontes/` | Montserrat ExtraBold e Black (licença OFL em `fontes/OFL.txt`) |
| `videos/` | o painel grava aqui `VideoN.mp4` (e `VideoN-musica.*`, se houver); o script cria `videos/VideoN/` (voz, transcrição, `texto.txt` com o tempo, criativo); os PNGs da legenda e da tarja são temporários e somem no fim do render |
| `imagens/` | a imagem de cima de cada vídeo (`VideoN.png`) |
| `renders/` | `VideoN-E02.mp4` e a folha de quadros |

## Usa da raiz do pacote
`py` (Python do pacote), `ferramentas/transcrever.py` (transcrição no Mac), `ferramentas/bin/rostos_e02` (rosto, pelo
Vision do macOS), `ferramentas/brolls/brolls.py` (imagem sem Codex) e `musicas/<tema>/` (trilhas).

## Regras
- Tudo no Mac, com prioridade baixa (o Mac continua usável). Nada de nuvem paga ou serviço com conta.
- Render novo nunca sobrescreve o anterior (`-v2`, `-v3`…).
- Sons: só a trilha (subida com o vídeo ou de `musicas/`). Sem efeitos sonoros.
