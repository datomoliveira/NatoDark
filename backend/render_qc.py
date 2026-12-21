"""QC final do render e folha de quadros (contato).

Inspirado nas ideias de QC dos estúdios locais analisados, mas implementado
aqui do zero com o ffmpeg que já existe no projeto. Nada roda automaticamente
de forma pesada: a verificação básica lê só o cabeçalho; LUFS e folha de
quadros são explícitos/opcionais.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from typing import Any, Dict, Optional

import imageio_ffmpeg


def _ffmpeg() -> str:
    return imageio_ffmpeg.get_ffmpeg_exe()


def _info(caminho: str) -> str:
    resultado = subprocess.run(
        [_ffmpeg(), "-hide_banner", "-i", caminho],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        encoding="utf-8", errors="ignore",
    )
    return resultado.stderr or ""


def verificar(caminho: str, *, loudness: bool = False) -> Dict[str, Any]:
    """Verifica cabeçalho, streams e (opcional) LUFS/pico com uma decodagem."""
    if not os.path.exists(caminho):
        raise FileNotFoundError("Vídeo final não encontrado para QC.")
    texto = _info(caminho)
    duracao = 0.0
    match = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", texto)
    if match:
        duracao = int(match.group(1)) * 3600 + int(match.group(2)) * 60 + float(match.group(3))
    video = re.findall(r"Stream #\d+:\d+.*?Video:\s*([^,\n]+)", texto)
    audio = re.findall(r"Stream #\d+:\d+.*?Audio:\s*([^,\n]+)", texto)
    resolucao = None
    m = re.search(r"(\d{3,4})x(\d{3,4})", texto)
    if m:
        resolucao = f"{m.group(1)}x{m.group(2)}"
    fps = None
    m = re.search(r"(\d+(?:\.\d+)?)\s*fps", texto)
    if m:
        fps = float(m.group(1))

    avisos = []
    if not video:
        avisos.append("Nenhuma trilha de vídeo detectada.")
    if not audio:
        avisos.append("Nenhuma trilha de áudio detectada.")
    if duracao <= 0:
        avisos.append("Não foi possível ler a duração.")
    if resolucao and resolucao not in ("1920x1080", "1080x1920", "1080x1080"):
        avisos.append(f"Resolução fora do padrão da fábrica: {resolucao}.")

    relatorio: Dict[str, Any] = {
        "status": "ok" if not avisos else "atencao",
        "duracao_segundos": round(duracao, 2),
        "video": video,
        "audio": audio,
        "resolucao": resolucao,
        "fps": fps,
        "avisos": avisos,
        "loudness": None,
    }
    if loudness:
        relatorio["loudness"] = _loudness(caminho)
    return relatorio


def _loudness(caminho: str) -> Optional[Dict[str, Any]]:
    """Roda loudnorm uma vez e devolve I/TP/LRA medidos (opcional)."""
    resultado = subprocess.run(
        [_ffmpeg(), "-hide_banner", "-nostats", "-i", caminho,
         "-af", "loudnorm=print_format=json", "-f", "null", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        encoding="utf-8", errors="ignore",
    )
    saida = resultado.stderr or ""
    blocos = re.findall(r"\{\s*\"input_i\".*?\}", saida, flags=re.DOTALL)
    if not blocos:
        return {"erro": "loudnorm não retornou métricas."}
    try:
        dados = json.loads(blocos[-1])
        return {
            "integrado_lufs": float(dados.get("input_i", 0)),
            "pico_dbtp": float(dados.get("input_tp", 0)),
            "lra_lu": float(dados.get("input_lra", 0)),
            "alvo_sugerido": "-14 LUFS / -1 dBTP",
        }
    except Exception as exc:
        return {"erro": str(exc)}


def folha_de_quadros(
    video: str,
    destino_png: str,
    *,
    intervalo: float = 10.0,
    colunas: int = 5,
    largura_miniatura: int = 320,
) -> str:
    """Gera uma imagem de contato com 1 quadro a cada `intervalo` segundos."""
    if not os.path.exists(video):
        raise FileNotFoundError("Vídeo não encontrado para a folha de quadros.")
    filtro = (
        f"fps=1/{max(1.0, intervalo)},"
        f"scale={largura_miniatura}:-2,"
        f"tile={max(1, colunas)}x3"
    )
    resultado = subprocess.run(
        [_ffmpeg(), "-y", "-hide_banner", "-loglevel", "error",
         "-i", video, "-vf", filtro, "-frames:v", "1", destino_png],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        encoding="utf-8", errors="ignore",
    )
    if resultado.returncode != 0 or not os.path.exists(destino_png):
        raise RuntimeError(f"Falha ao gerar folha de quadros: {resultado.stderr[:300]}")
    return destino_png
