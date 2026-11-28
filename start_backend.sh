#!/usr/bin/env bash
# Equivalente Linux de start_backend.bat (duplo clique no gerenciador de arquivos).
set -euo pipefail

cd "$(dirname "$0")/backend"

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERRO: python3 não encontrado. Instale o Python 3 antes de continuar."
  exit 1
fi

if [ ! -d .venv ]; then
  echo "Criando ambiente virtual pela primeira vez..."
  python3 -m venv .venv
fi

echo "Ativando ambiente virtual..."
# shellcheck disable=SC1091
source .venv/bin/activate

echo "Instalando/atualizando dependências (pode demorar na primeira vez)..."
python -m pip install --upgrade pip >/dev/null 2>&1 || true
python -m pip install -r requirements.txt

echo ""
echo "Backend pronto em http://127.0.0.1:8000"
echo "Pressione Ctrl+C para parar."
echo ""
exec python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
