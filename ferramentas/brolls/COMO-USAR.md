# brolls — buscar e baixar B-roll rápido

Sem fila, sem pausa, sem limite por hora. Busca, baixa só o trecho, tira o áudio, corta as faixas pretas, entrega em H.264 30 fps e anota de onde veio.

```bash
B="<esta pasta>/ferramentas/brolls/brolls.py"
```

## Buscar (YouTube, sem baixar)
```bash
python3 "$B" buscar "city skyline timelapse" --n 10          # tabela
python3 "$B" buscar "city skyline timelapse" --n 10 --json   # JSON
```

## Baixar um trecho
```bash
python3 "$B" baixar "LINK" --saida /caminho/b01.mp4 --de 30 --ate 33
```
- Aceita YouTube, TikTok, Instagram, Pinterest, X (qualquer site que o yt-dlp aceite).
- Até 1080p (`--altura 720` para menos). Sem `--de/--ate` baixa o vídeo todo.
- Grava ao lado `b01.origem.json` (link, título, autor/@, trecho, duração, data).
- `--cookies-chrome`: usa o login do Chrome. Só quando o Instagram pedir login.

## Vários de uma vez
`lista.json`:
```json
[
  {"id": "b01", "url": "LINK", "de": 30, "ate": 33, "saida": "/caminho/b01.mp4"},
  {"id": "b02", "url": "LINK", "de": 5,  "ate": 8,  "saida": "/caminho/b02.mp4"}
]
```
```bash
python3 "$B" lote lista.json --paralelo 4
```
No fim mostra o que deu certo e o que falhou, com o motivo ("o site pediu login", "vídeo privado", "muitos pedidos, espere"...).

## Conferir um arquivo
```bash
python3 "$B" conferir /caminho/b01.mp4 [--quadros 9] [--perto 2]
```
- Folha de quadros `b01.folha.jpg` (6 a 12 quadros com o tempo embaixo).
- Acha cortes de cena e sugere o `inicio` em quadros, para começar depois do corte que aparece nos primeiros `--perto` segundos.

## Achar os links no Instagram e no TikTok (testado em 22/11, sem login)
| Rede | Como achar | Rende |
|---|---|---|
| **TikTok** | navegador interno em `https://www.tiktok.com/search?q=<palavras>` e ler os links `/video/` da página (`[...document.querySelectorAll('a[href*="/video/"]')].map(a=>a.href)`). Se der "Algo deu errado", recarregar uma vez | ~12 links em ~15 s, ~45 por minuto |
| **TikTok, perfil conhecido** | `yt-dlp --flat-playlist -J "https://www.tiktok.com/@perfil"` | 10 links em 6 s |
| **Instagram** | sem login não há busca por palavra. Achar o perfil certo (busca na web limitada a instagram.com, ou um perfil conhecido) e abrir `https://www.instagram.com/<perfil>/` no navegador interno: os 12 últimos posts, links `/reel/` e `/p/` | ~12 por perfil, ~5 s |
| Não funciona | busca na web com `site:instagram.com/reel` ou `site:tiktok.com` (vem notícia); hashtag e perfil do Instagram pelo yt-dlp e hashtag do TikTok pelo yt-dlp (quebrados, mesmo na versão 2026.10.26) | — |

- Instagram fechado ou apagado: "o site pediu login". Pular para outro post; não usar `--cookies-chrome` sem ordem do editor.
- Em lote, 4 a 8 de cada vez: 8 vídeos (4 do Instagram + 4 do TikTok) saíram em 28 s, sem bloqueio.
- Login ou CAPTCHA no navegador: parar e avisar. Nunca digitar senha.

## Tempos medidos (22/11)
| | Tempo |
|---|---|
| Busca no YouTube | 6–8 s |
| Um trecho de 3 s do YouTube | 17 s |
| Um trecho do Instagram | 11–16 s (vídeo inteiro + corte aqui; reel em 1440×2560 é reduzido a 1080×1920) |
| Lote de 3 do YouTube | 22 s |
| Lote de 8 (Instagram + TikTok) | 28 s |
| Conferir | 4 s |

No YouTube a ferramenta baixa só o trecho; no Instagram, TikTok e nas outras redes, que têm vídeo curto, ela baixa o vídeo inteiro e corta aqui, que é mais rápido.
