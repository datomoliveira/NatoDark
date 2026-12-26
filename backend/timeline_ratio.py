"""Regra de proporção da fábrica: 80% vídeo, 20% imagem com motion.

Usada tanto na montagem da timeline quanto no relatório por formato, para que
standard, shorts e square tenham sempre a mesma divisão de tempo.
"""
from __future__ import annotations

import math
from typing import Dict, Tuple

FORMATOS: Dict[str, Tuple[int, int]] = {
    "standard": (1920, 1080),
    "shorts": (1080, 1920),
    "square": (1080, 1080),
}

FRAÇÃO_IMAGEM = 0.20
FRAÇÃO_VIDEO = 0.80
BLOCOS_POR_IMAGEM = 3  # uma still a cada 3 blocos, intercalada com os vídeos


def plano_proporcao(
    duracao_total: float,
    formato: str = "standard",
    blocos: int = 45,
    blocos_por_imagem: int = BLOCOS_POR_IMAGEM,
) -> Dict[str, object]:
    """Devolve segundos/quantidades de vídeo e imagem para um formato."""
    total = max(0.0, float(duracao_total))
    largura, altura = FORMATOS.get(str(formato).lower(), FORMATOS["standard"])
    segundos_imagens = round(total * FRAÇÃO_IMAGEM, 2)
    segundos_videos = round(total - segundos_imagens, 2)
    qtd_imagens = max(1, math.ceil(max(1, blocos) / max(1, blocos_por_imagem)))

    return {
        "formato": formato,
        "resolucao": f"{largura}x{altura}",
        "largura": largura,
        "altura": altura,
        "pixels": largura * altura,
        "duracao_total": round(total, 2),
        "percentual_video": int(FRAÇÃO_VIDEO * 100),
        "percentual_imagem": int(FRAÇÃO_IMAGEM * 100),
        "segundos_video": segundos_videos,
        "segundos_imagens": segundos_imagens,
        "quantidade_imagens": qtd_imagens,
        "duracao_media_imagem": round(segundos_imagens / qtd_imagens, 2),
        "intervalo_blocos": blocos_por_imagem,
    }


def plano_reportagem(
    duracao_total: float,
    formato: str = "shorts",
    corte_segundos: float = 5.0,
) -> Dict[str, object]:
    """Plano 100% vídeo→vídeo: cortes fixos, sem slides, sem repetição."""
    total = max(0.0, float(duracao_total))
    corte = max(2.0, float(corte_segundos))
    largura, altura = FORMATOS.get(str(formato).lower(), FORMATOS["shorts"])
    blocos = max(1, math.ceil(total / corte))
    return {
        "formato": formato,
        "resolucao": f"{largura}x{altura}",
        "largura": largura,
        "altura": altura,
        "pixels": largura * altura,
        "duracao_total": round(total, 2),
        "percentual_video": 100,
        "percentual_imagem": 0,
        "segundos_video": round(total, 2),
        "segundos_imagens": 0.0,
        "quantidade_imagens": 0,
        "quantidade_blocos_video": blocos,
        "corte_segundos": corte,
        "sem_repeticao_consecutiva": True,
    }


def relatorio_formatos(duracao_total: float, blocos: int = 45) -> Dict[str, object]:
    """Plano de proporção para todos os tamanhos suportados."""
    return {
        "regra": "80% de vídeo com cortes dinâmicos, 20% de imagens com motion",
        "duracao_total": round(float(duracao_total), 2),
        "formatos": {
            nome: plano_proporcao(duracao_total, nome, blocos)
            for nome in FORMATOS
        },
    }
