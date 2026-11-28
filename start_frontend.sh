#!/usr/bin/env bash
# Equivalente Linux de start_frontend.bat (duplo clique no gerenciador de arquivos).
set -euo pipefail

cd "$(dirname "$0")/frontend"

if ! command -v npm >/dev/null 2>&1; then
  echo "ERRO: npm não encontrado. Instale o Node.js antes de continuar."
  exit 1
fi

if [ ! -d node_modules ]; then
  echo "Instalando dependências do frontend (pode demorar na primeira vez)..."
  npm install
fi

if command -v xdg-open >/dev/null 2>&1; then
  ( sleep 4; xdg-open http://localhost:3000 >/dev/null 2>&1 || true ) &
fi

echo ""
echo "Frontend em http://localhost:3000"
echo "Mantenha o start_backend.sh rodando em outro terminal."
echo "Pressione Ctrl+C para parar."
echo ""
exec npm run dev -- -p 3000
