"""Perfis de produção reutilizáveis da fábrica.

Um perfil é só configuração: ele não copia código de nenhum projeto de
terceiros. A ideia é transformar o vídeo aprovado em receita explícita —
formato, 80/20, narração, legendas e regras de QC — para que todo novo projeto
comece do mesmo lugar e possa ser auditado depois.

Os perfis são guardados como JSON simples; nada aqui é obrigatório. O perfil
`padrao` segue a regra da fábrica e o `flamengo_2026` registra o modelo já
aprovado pelo usuário.
"""
from __future__ import annotations

from typing import Any, Dict

from timeline_ratio import FORMATOS, FRAÇÃO_IMAGEM, FRAÇÃO_VIDEO, plano_proporcao

PERFIS: Dict[str, Dict[str, Any]] = {
    "padrao": {
        "nome": "Padrão da fábrica",
        "descricao": "80% vídeo / 20% imagem com motion, sem legendas queimadas, narração opcional.",
        "formato": "standard",
        "proporcao": {"video": FRAÇÃO_VIDEO, "imagem": FRAÇÃO_IMAGEM},
        "subtitle_mode": "none",
        "voice_mode": "uploaded",
        "tts_voice": "pt-BR-AntonioNeural",
        "tts_rate": "+16%",
        "motion": True,
        "sem_repeticao_consecutiva": True,
    },
    "flamengo_2026": {
        "nome": "Flamengo 2026 (aprovado)",
        "descricao": "Modelo aprovado: roteiro humano, edge-tts AntonioNeural +16%, timeline fala→lance.",
        "formato": "standard",
        "proporcao": {"video": FRAÇÃO_VIDEO, "imagem": FRAÇÃO_IMAGEM},
        "subtitle_mode": "none",
        "voice_mode": "edge",
        "tts_voice": "pt-BR-AntonioNeural",
        "tts_rate": "+16%",
        "motion": True,
        "sem_repeticao_consecutiva": True,
        "origem": "docs/PADRAO-FLAMENGO-2026.md",
    },
}


def listar_perfis() -> Dict[str, Any]:
    return {
        "perfis": [
            {"id": chave, **config}
            for chave, config in PERFIS.items()
        ],
        "formatos": [
            {"id": nome, "resolucao": f"{largura}x{altura}"}
            for nome, (largura, altura) in FORMATOS.items()
        ],
        "regra": "80% de vídeo com motion, 20% de imagens com motion",
        "observacao": (
            "Legenda queimada e clonagem de voz são opções explícitas; o padrão "
            "aprovado continua sem legendas queimadas e sem modelo pesado ligado."
        ),
    }


def obter_perfil(perfil_id: str | None, formato: str | None = None) -> Dict[str, Any]:
    config = dict(PERFIS.get(str(perfil_id or "padrao").strip().lower(), PERFIS["padrao"]))
    if formato and str(formato).lower() in FORMATOS:
        config["formato"] = str(formato).lower()
    return config


def plano_perfil(perfil_id: str | None, duracao: float, formato: str, blocos: int = 45) -> Dict[str, Any]:
    """Devolve o plano 80/20 do perfil para a duração/formato pedidos."""
    perfil = obter_perfil(perfil_id, formato)
    return {
        "perfil": perfil_id or "padrao",
        "config": perfil,
        "plano": plano_proporcao(duracao, perfil["formato"], blocos),
    }
