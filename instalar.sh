#!/bin/bash
# Instala tudo o que os estilos precisam, no Mac, e abre o painel.
#   bash instalar.sh            (pode rodar de novo quantas vezes quiser: só faz o que falta)
# Saídas especiais (para o agente que está instalando):
#   código 2 + "PRECISA_HOMEBREW" → a pessoa cola o comando do Homebrew no Terminal (pede a senha do Mac) e roda de novo.
set -u
RAIZ="$(cd "$(dirname "$0")" && pwd)"
cd "$RAIZ"
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH"
ok()   { printf "  \033[32m✓\033[0m %s\n" "$1"; }
passo(){ printf "\n\033[1m%s\033[0m\n" "$1"; }
falha(){ printf "  \033[31m✗ %s\033[0m\n" "$1"; exit 1; }

[ "$(uname)" = "Darwin" ] || falha "Este pacote é só para Mac (macOS)."

passo "1/7 Homebrew (o instalador de programas do Mac)"
if ! command -v brew >/dev/null 2>&1; then
  echo "PRECISA_HOMEBREW"
  echo "Abra o app Terminal, cole a linha abaixo, aperte Enter e digite a senha do Mac quando pedir:"
  echo '/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
  echo "Quando terminar, rode de novo: bash \"$RAIZ/instalar.sh\""
  exit 2
fi
ok "Homebrew"

passo "2/7 Programas: Node, ffmpeg, yt-dlp, Python"
for p in node ffmpeg yt-dlp python@3.12; do
  if brew list --versions "$p" >/dev/null 2>&1; then ok "$p (já tinha)"; else brew install "$p" >/dev/null && ok "$p" || falha "não consegui instalar $p"; fi
done
PY="$(brew --prefix python@3.12)/bin/python3.12"
xcode-select -p >/dev/null 2>&1 || { echo "  Instalando as Ferramentas de Linha de Comando da Apple (uma janela pode abrir: clique em Instalar)…"; xcode-select --install 2>/dev/null; }

passo "3/7 Python do pacote (numpy, Pillow, OpenCV, Whisper)"
[ -x .venv/bin/python ] || "$PY" -m venv .venv || falha "não consegui criar o .venv"
.venv/bin/python -m pip install -q --upgrade pip >/dev/null
EXTRA="mlx-whisper"; [ "$(uname -m)" = "arm64" ] || EXTRA="faster-whisper"
.venv/bin/python -m pip install -q numpy Pillow opencv-python-headless $EXTRA || falha "pip falhou"
ok "Python pronto ($EXTRA)"

passo "4/7 Ferramentas de rosto e recorte (Vision do macOS)"
mkdir -p ferramentas/bin
for f in ferramentas/mac/*.swift; do
  n="$(basename "$f" .swift)"
  if [ ! -x "ferramentas/bin/$n" ] || [ "$f" -nt "ferramentas/bin/$n" ]; then
    xcrun swiftc -O "$f" -o "ferramentas/bin/$n" 2>/dev/null && ok "$n" || echo "  ! $n não compilou (instale as Ferramentas de Linha de Comando e rode de novo)"
  else ok "$n (já tinha)"; fi
done

passo "5/7 Fonte do E03 (Arial Rounded, vem no macOS)"
mkdir -p estilos/E03/remotion/public/fontes
ARIAL="/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
if [ -f "$ARIAL" ]; then cp -f "$ARIAL" estilos/E03/remotion/public/fontes/ArialRoundedBold.ttf && ok "Arial Rounded"; else echo "  ! Arial Rounded não encontrada no Mac"; fi

passo "Efeitos sonoros (silêncio no lugar dos que faltam)"
for e in E01 E03; do
  d="estilos/$e/remotion/public/sons"; [ -f "$d/ENVIADOS.txt" ] || continue
  for n in $(grep -v '^#' "$d/ENVIADOS.txt" | awk '{print $1}' | grep -E '\.(wav|mp3)$'); do
    [ -f "$d/$n" ] || ffmpeg -v error -f lavfi -i anullsrc=r=48000:cl=stereo -t 1 "$d/$n" -y
  done
  ok "$e: sons prontos (troque pelos seus em $d, mesmo nome)"
done

passo "6/7 Remotion (E01 e E03)"
for e in E01 E03; do
  if [ -f "estilos/$e/remotion/package-lock.json" ]; then
    if [ ! -d "estilos/$e/remotion/node_modules/remotion" ]; then
      (cd "estilos/$e/remotion" && npm ci --no-audit --no-fund --loglevel=error >/dev/null) && ok "$e" || falha "npm ci falhou no $e"
    else ok "$e (já tinha)"; fi
    (cd "estilos/$e/remotion" && npx --no-install remotion browser ensure >/dev/null 2>&1) && ok "$e: navegador do Remotion"
  fi
done

passo "7/7 Modelo de transcrição (~1,6 GB na primeira vez) e painel"
mkdir -p .cache/huggingface
if [ "$(uname -m)" = "arm64" ]; then
  HF_HOME="$RAIZ/.cache/huggingface" .venv/bin/python -c "from huggingface_hub import snapshot_download as s; s('mlx-community/whisper-large-v3-turbo')" >/dev/null 2>&1 && ok "Whisper baixado"
else
  HF_HOME="$RAIZ/.cache/huggingface" .venv/bin/python -c "from huggingface_hub import snapshot_download as s; s('mobiuslabsgmbh/faster-whisper-large-v3-turbo')" >/dev/null 2>&1 && ok "Whisper baixado"
fi

# skill para o Claude Code e o Codex (link para esta pasta)
for d in "$HOME/.claude/skills" "$HOME/.codex/skills"; do
  mkdir -p "$d" && ln -sfn "$RAIZ" "$d/estilos-de-edicao" && ln -sfn "$RAIZ/habilidades/cortar-silencios" "$d/cortar-silencios" && ok "skills em $d (estilos-de-edicao, cortar-silencios)"
done
chmod +x ABRIR-PAINEL.command py 2>/dev/null

echo
bash "$RAIZ/ABRIR-PAINEL.command" >/dev/null 2>&1 &
sleep 2
printf "\n\033[1;32mTudo pronto.\033[0m O painel abriu no navegador: http://localhost:3060\n"
echo "Da próxima vez, abra com dois cliques em: $RAIZ/ABRIR-PAINEL.command"
