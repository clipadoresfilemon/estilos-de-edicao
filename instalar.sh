#!/bin/bash
# Instala tudo o que os estilos precisam, no Mac, e abre o painel.
#   bash instalar.sh            (pode rodar de novo quantas vezes quiser: só faz o que falta)
# A pessoa nunca abre o Terminal. Quando precisa dela, o script abre uma janela normal do Mac e espera:
#   "AGUARDANDO: ..." → o agente repete a frase para a pessoa (clicar em Instalar, digitar a senha na janela, Autorizar).
#   código 2 → passou do tempo de espera; rodar de novo quando a pessoa disser que terminou.
set -u
RAIZ="$(cd "$(dirname "$0")" && pwd)"
cd "$RAIZ"
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH"
ok()   { printf "  \033[32m✓\033[0m %s\n" "$1"; }
passo(){ printf "\n\033[1m%s\033[0m\n" "$1"; }
falha(){ printf "  \033[31m✗ %s\033[0m\n" "$1"; exit 1; }

[ "$(uname)" = "Darwin" ] || falha "Este pacote é só para Mac (macOS). No Windows ainda não funciona: nada foi instalado."

esperar() { # esperar <segundos> <teste>
  local fim=$(( $(date +%s) + $1 )); shift
  while ! eval "$@" >/dev/null 2>&1; do
    [ "$(date +%s)" -gt "$fim" ] && return 1
    sleep 10
  done
}

passo "1/8 Ferramentas da Apple"
if ! xcode-select -p >/dev/null 2>&1; then
  xcode-select --install >/dev/null 2>&1
  echo "AGUARDANDO: abriu uma janela da Apple pedindo para instalar as \"Ferramentas de Linha de Comando\". Clique em Instalar e depois em Concordo. Leva uns 5 a 15 minutos."
  esperar 2700 'xcode-select -p' || { echo "Ainda não terminou. Quando a janela da Apple disser que acabou, me avise."; exit 2; }
fi
ok "Ferramentas da Apple"

passo "2/8 Homebrew (o instalador de programas do Mac)"
if ! command -v brew >/dev/null 2>&1; then
  URL="$(curl -fsSL https://api.github.com/repos/Homebrew/brew/releases/latest | grep -o '"browser_download_url": *"[^"]*\.pkg"' | head -1 | sed 's/.*"\(https[^"]*\)"/\1/')"
  [ -n "$URL" ] || falha "não consegui achar o instalador do Homebrew (sem internet?)"
  curl -fsSL -o /tmp/Homebrew.pkg "$URL" || falha "não consegui baixar o instalador do Homebrew"
  open /tmp/Homebrew.pkg
  echo "AGUARDANDO: abriu o instalador do Homebrew (uma janela normal do Mac). Clique em Continuar, Concordo e Instalar, e digite a senha do Mac na janela quando ela pedir."
  esperar 1800 '[ -x /opt/homebrew/bin/brew ] || [ -x /usr/local/bin/brew ]' || { echo "Ainda não terminou. Quando o instalador disser que acabou, me avise."; exit 2; }
  export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
fi
ok "Homebrew"

passo "3/8 Programas: Node, ffmpeg, yt-dlp, Python"
for p in node ffmpeg yt-dlp python@3.12; do
  if brew list --versions "$p" >/dev/null 2>&1; then ok "$p (já tinha)"; else brew install "$p" >/dev/null && ok "$p" || falha "não consegui instalar $p"; fi
done
PY="$(brew --prefix python@3.12)/bin/python3.12"

passo "4/8 Python do pacote (numpy, Pillow, OpenCV, Whisper)"
[ -x .venv/bin/python ] || "$PY" -m venv .venv || falha "não consegui criar o .venv"
.venv/bin/python -m pip install -q --upgrade pip >/dev/null
EXTRA="mlx-whisper"; [ "$(uname -m)" = "arm64" ] || EXTRA="faster-whisper"
.venv/bin/python -m pip install -q numpy Pillow opencv-python-headless $EXTRA || falha "pip falhou"
ok "Python pronto ($EXTRA)"

passo "5/8 Ferramentas de rosto e recorte (Vision do macOS)"
mkdir -p ferramentas/bin
for f in ferramentas/mac/*.swift; do
  n="$(basename "$f" .swift)"
  if [ ! -x "ferramentas/bin/$n" ] || [ "$f" -nt "ferramentas/bin/$n" ]; then
    xcrun swiftc -O "$f" -o "ferramentas/bin/$n" 2>/dev/null && ok "$n" || echo "  ! $n não compilou (rode o instalador de novo)"
  else ok "$n (já tinha)"; fi
done

passo "Fonte do E03 (Arial Rounded, vem no macOS)"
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

passo "6/8 Remotion (E01 e E03)"
for e in E01 E03; do
  if [ -f "estilos/$e/remotion/package-lock.json" ]; then
    if [ ! -d "estilos/$e/remotion/node_modules/remotion" ]; then
      (cd "estilos/$e/remotion" && npm ci --no-audit --no-fund --loglevel=error >/dev/null) && ok "$e" || falha "npm ci falhou no $e"
    else ok "$e (já tinha)"; fi
    (cd "estilos/$e/remotion" && npx --no-install remotion browser ensure >/dev/null 2>&1) && ok "$e: navegador do Remotion"
  fi
done

passo "7/8 Modelo de transcrição (~1,6 GB na primeira vez) e painel"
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

passo "8/8 Conectar a sua conta (para o botão Editar do painel funcionar sozinho)"
# Rodando dentro do Claude Code: garante o comando "claude" e o login dele (só abre o navegador, a pessoa clica em Autorizar)
if [ -n "${CLAUDECODE:-}" ] || command -v claude >/dev/null 2>&1; then
  if ! command -v claude >/dev/null 2>&1; then
    curl -fsSL https://claude.ai/install.sh | bash >/dev/null 2>&1 && export PATH="$HOME/.local/bin:$PATH"
  fi
  if command -v claude >/dev/null 2>&1; then
    if claude auth status 2>/dev/null | grep -q '"loggedIn": *true'; then ok "Claude conectado"
    else
      echo "AGUARDANDO: abriu uma página no navegador para conectar a sua conta do Claude. Entre na conta (se pedir) e clique em Autorizar."
      claude auth login >/dev/null 2>&1 & LP=$!
      esperar 600 'claude auth status | grep -q "\"loggedIn\": *true"' && ok "Claude conectado" || echo "  ! Conta do Claude ainda não conectada: dá para conectar depois pelo botão do painel."
      kill $LP 2>/dev/null
    fi
  fi
fi
if command -v codex >/dev/null 2>&1; then
  if codex login status >/dev/null 2>&1; then ok "Codex conectado"
  elif [ -z "${CLAUDECODE:-}" ]; then
    echo "AGUARDANDO: abriu uma página no navegador para conectar a sua conta do ChatGPT. Entre na conta e clique em Autorizar/Continuar."
    codex login >/dev/null 2>&1 & LP=$!
    esperar 600 'codex login status' && ok "Codex conectado" || echo "  ! Conta do ChatGPT ainda não conectada: dá para conectar depois pelo botão do painel."
    kill $LP 2>/dev/null
  fi
fi

echo
bash "$RAIZ/ABRIR-PAINEL.command" >/dev/null 2>&1 &
sleep 2
printf "\n\033[1;32mTudo pronto.\033[0m O painel abriu no navegador: http://localhost:3060\n"
echo "Da próxima vez, abra com dois cliques em: $RAIZ/ABRIR-PAINEL.command"
