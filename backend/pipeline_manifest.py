"""Manifesto leve do pipeline: hash por etapa para rastrear o que foi renderizado.

Ideia inspirada em pipelines por artefatos, mas sem copiar código e sem
retomada automática: aqui o manifesto responde "qual roteiro/voz/timeline
gerou este MP4?". Isso ajuda a conferir uma entrega e a repetir um vídeo
aprovado sem depender de memória.

Nada é hash-crawl de diretórios: só JSON pequeno e streams de arquivo em
blocos de 1 MB, compatíveis com a RAM limitada da máquina.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime
from typing import Any, Dict, Optional

from database import get_project, update_project_manifest

ETAPAS = ("roteiro", "voz", "timeline", "render", "qc")


def _sha() -> "hashlib._Hash":
    return hashlib.sha256()


def hash_json(valor: Any) -> str:
    h = _sha()
    h.update(json.dumps(valor, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8"))
    return h.hexdigest()


def hash_arquivo(caminho: str) -> str:
    """Hash de arquivo em stream — não carrega o vídeo inteiro na memória."""
    h = _sha()
    with open(caminho, "rb") as arquivo:
        while True:
            pedaco = arquivo.read(1024 * 1024)
            if not pedaco:
                break
            h.update(pedaco)
    return h.hexdigest()


def obter(projeto_id: str) -> Dict[str, Any]:
    projeto = get_project(projeto_id) or {}
    manifest = projeto.get("pipeline_manifest") or {}
    return {
        "projeto_id": projeto_id,
        "perfil": projeto.get("production_profile") or "padrao",
        "formato": projeto.get("format") or "standard",
        "etapas": manifest.get("etapas") or {},
        "ordem": list(ETAPAS),
        "observacao": (
            "Manifesto de rastreabilidade. Não há retomada automática: "
            "recompile para trocar qualquer etapa."
        ),
    }


def registrar(
    projeto_id: str,
    etapa: str,
    *,
    dados: Any = None,
    arquivo: Optional[str] = None,
    detalhes: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Registra uma etapa com hash de conteúdo, substituindo a versão anterior."""
    manifest = obter(projeto_id)
    etapas = dict(manifest["etapas"])
    item: Dict[str, Any] = {
        "atualizado_em": datetime.utcnow().isoformat(),
        "status": "ok",
    }
    if dados is not None:
        item["hash"] = hash_json(dados)
        item["origem"] = "json"
    elif arquivo and os.path.isfile(arquivo):
        item["hash"] = hash_arquivo(arquivo)
        item["origem"] = "arquivo"
        item["bytes"] = os.path.getsize(arquivo)
    else:
        item["hash"] = None
        item["origem"] = "sem-conteudo"
    if detalhes:
        item.update(detalhes)
    etapas[etapa] = item
    update_project_manifest(projeto_id, {"etapas": etapas})
    manifest["etapas"] = etapas
    return manifest
