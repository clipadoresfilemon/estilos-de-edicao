# Estilos de Edição — porta do agente (Claude Code ou Codex)

App de edição de vídeo para **anúncios e VSLs**, de 30 segundos a 30 minutos, em três estilos prontos (saída vertical
1080×1920). A pessoa escolhe o estilo no painel, sobe o vídeo (alguém falando para a câmera) e aperta "Editar". Você edita o
vídeo inteiro, sozinho, no Mac dela, até o render. Vídeo longo (acima de ~2 min) segue a seção "Vídeo longo" do PROCESSO do estilo.

## Se te pediram para INSTALAR
Siga `INSTALAR.md`. **Só Mac:** num Windows ou Linux, não instale nada e dê o recado do começo do `INSTALAR.md`.

## Se te pediram para EDITAR um vídeo
1. Ache o estilo e o vídeo no pedido: `estilos/E0N/videos/VideoN.mp4` (o painel grava lá). Se a pessoa mandou um vídeo
   de outro lugar, copie para `estilos/E0N/videos/VideoN.mp4` (N = próximo número livre). Se ela não disse o estilo,
   pergunte qual dos três (E01 Destaque, E02 Manchete, E03 Tela dividida) mostrando os exemplos em `exemplos/`.
2. **Silêncios:** se o pedido diz para cortar os silêncios (é a opção "Cortar os silêncios" do painel), faça isso antes de
   tudo, pela skill `habilidades/cortar-silencios/SKILL.md`:
   `./py ferramentas/cortar_silencios.py estilos/E0N/videos/VideoN.mp4` (o original fica como `VideoN-bruto.mp4`) e confira
   que nenhuma palavra sumiu. Se o pedido diz que o vídeo já está cortado, não corte. Pedido pelo chat sem dizer nada:
   pergunte em uma linha se é para cortar os silêncios.
3. Leia `PRINCIPIOS-GERAIS.md`, a porta do estilo (`estilos/E0N/CLAUDE.md`) e o `PROCESSO.md` dele, e siga o processo
   do começo ao render, **sem parar para pedir aprovação** do que o processo já decide.
4. Termine com o render conferido em `estilos/E0N/renders/VideoN-E0N.mp4` e a última linha:
   `PRONTO: estilos/E0N/renders/VideoN-E0N.mp4`. Depois abra no Finder (`open -R <arquivo>`).

| Estilo | Nome | O que é | Tempo no Mac (1 min de vídeo / 30 min) |
|---|---|---|---|
| `E01` | Destaque | zoom de entrada, piscadas de luz, palavras em destaque com duas fontes, blocos brancos, cor de cinema (Remotion) | 1 min de vídeo ≈ 30 min · VSL de 30 min ≈ 15 h (deixe rodando à noite) |
| `E02` | Manchete | imagem em cima, manchete na tarja vermelha, vídeo embaixo, legenda amarela palavra por palavra (ffmpeg) | 1 min de vídeo ≈ 3 min · VSL de 30 min ≈ 1 h |
| `E03` | Tela dividida | B-roll real em cima, a pessoa embaixo, legenda amarela, janela de TV, manchete de matéria (Remotion) | 1 min de vídeo ≈ 20 min · VSL de 30 min ≈ 4 a 5 h |

## Ferramentas comuns (raiz)
- `./py` — o Python do pacote (numpy, Pillow, OpenCV, Whisper). Sempre `./py script.py` (de uma subpasta, o caminho relativo até ele).
- `ferramentas/cortar_silencios.py <video>` — tira as pausas sem cortar palavra (skill `habilidades/cortar-silencios/`).
- `ferramentas/transcrever.py <video> <saida.json>` — transcrição com tempo por palavra, no Mac.
- `ferramentas/folhas.py <video> --passo 1` — folhas de quadros com o tempo (para ver o enquadramento).
- `ferramentas/brolls/brolls.py` — buscar e baixar B-roll (`ferramentas/brolls/COMO-USAR.md`).
- `ferramentas/bin/` — rosto e recorte pelo Vision do macOS (compilados pelo instalador).
- `musicas/<clima>/` — as trilhas da pessoa. Ordem: a música subida no painel (`videos/VideoN-musica.*`) → uma faixa do
  clima da fala → sem trilha (avisar no fim).

## Regras
- Tudo roda no Mac da pessoa: nada de nuvem paga, conta ou senha. Render com prioridade baixa (`nice -n 10`, metade dos
  núcleos), para o Mac continuar usável.
- Login, CAPTCHA ou bloqueio num site de B-roll: pule aquele B-roll e siga com outro; nunca digitar senha.
- Sons: só os que estão em `public/sons` do estilo. Fontes: só as do pacote (e a Arial Rounded do próprio macOS).
- Versão nova de um vídeo vira `-v2`, `-v3`; nunca sobrescrever um render.
- Pasta limpa: os arquivos de trabalho de cada vídeo ficam nas pastas dele; quando a pessoa disser que postou, pode
  apagar (mandar para o Lixo) o que é do vídeo, menos o render.
- Painel: `bash ABRIR-PAINEL.command` (http://localhost:3060).
