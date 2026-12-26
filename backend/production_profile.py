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
    "reportagem_video": {
        "nome": "Reportagem (vídeo → vídeo)",
        "descricao": "Sem slides: apenas vídeos diferentes, corte a cada 5s, animação Three.js / motion sutil.",
        "formato": "shorts",
        "proporcao": {"video": 1.0, "imagem": 0.0},
        "corte_segundos": 5.0,
        "sem_slides": True,
        "subtitle_mode": "none",
        "voice_mode": "edge",
        "tts_voice": "pt-BR-AntonioNeural",
        "tts_rate": "+16%",
        "motion": True,
        "sem_repeticao_consecutiva": True,
        "three_animation": True,
        "origem": "docs/PADRAO-REPORTAGEM.md",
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
        "regra": "80% vídeo / 20% imagem com motion (padrão) ou 100% vídeo→vídeo em cortes de 5s (reportagem)",
        "observacao": (
            "Legenda queimada e clonagem de voz são opções explícitas; o padrão "
            "aprovado continua sem legendas queimadas e sem modelo pesado ligado."
        ),
    }


def obter_perfil(perfil_id: str | None, formato: str | None = None) -> Dict[str, Any]:
    chave = str(perfil_id or "padrao").strip().lower()
    config = dict(PERFIS.get(chave, PERFIS["padrao"]))
    if formato and str(formato).lower() in FORMATOS:
        # O perfil reportagem mantém o formato do projeto (shorts/standard/square)
        config["formato"] = str(formato).lower()
    return config


def plano_perfil(perfil_id: str | None, duracao: float, formato: str, blocos: int = 45) -> Dict[str, Any]:
    """Devolve o plano do perfil (80/20 ou 100% vídeo→vídeo) para duração/formato."""
    perfil = obter_perfil(perfil_id, formato)
    if perfil.get("sem_slides"):
        from timeline_ratio import plano_reportagem
        plano = plano_reportagem(duracao, perfil["formato"], float(perfil.get("corte_segundos") or 5.0))
    else:
        plano = plano_proporcao(duracao, perfil["formato"], blocos)
    return {
        "perfil": perfil_id or "padrao",
        "config": perfil,
        "plano": plano,
    }
