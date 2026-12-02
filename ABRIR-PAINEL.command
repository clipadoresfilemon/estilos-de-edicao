#!/bin/bash
# Dois cliques aqui abrem o painel dos estilos no navegador.
RAIZ="$(cd "$(dirname "$0")" && pwd)"
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH"
if ! curl -s -o /dev/null http://localhost:3060/api/estado; then
  nohup node "$RAIZ/painel/servidor.mjs" > "$RAIZ/.painel.log" 2>&1 &
  for i in 1 2 3 4 5 6 7 8 9 10; do curl -s -o /dev/null http://localhost:3060/api/estado && break; sleep 0.5; done
fi
open "http://localhost:3060"
