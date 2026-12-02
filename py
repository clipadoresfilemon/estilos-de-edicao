#!/bin/bash
# Python do pacote (com numpy, Pillow, OpenCV e Whisper). Uso: ./py script.py ...
RAIZ="$(cd "$(dirname "$0")" && pwd)"
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH"
if [ -x "$RAIZ/.venv/bin/python" ]; then
  export HF_HOME="${HF_HOME:-$RAIZ/.cache/huggingface}"
  exec "$RAIZ/.venv/bin/python" "$@"
fi
exec python3 "$@"
