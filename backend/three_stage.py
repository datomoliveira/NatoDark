"""Montagem reportagem (vídeo → vídeo) e palco Three.js para animação de vídeos.

Sem slides: cortes a cada `corte_segundos` entre clipes diferentes, com
movimento de câmera determinístico. A mesma especificação alimenta:
  - o palco WebGL/Three.js no frontend (prévia animada e gravação), e
  - a timeline do render local FFmpeg (saída MP4 final).
"""
from __future__ import annotations

import math
import os
import subprocess
import tempfile
from typing import Any, Dict, List, Optional

from compiler import get_media_duration, log_compile
from database import (
    get_project,
    update_project_status,
    update_project_timeline,
    update_project_script_json,
)
from storage import LOCAL_STORAGE_DIR, download_file, upload_file

CORTE_PADRAO = 5.0
EFEITOS = (
    {"efeito": "zoom_in", "intensidade": 0.9, "camera": {"x": 0.0, "y": 0.03, "z": 3.1, "rotZ": -0.004}},
    {"efeito": "pan_left", "intensidade": 1.0, "camera": {"x": -0.06, "y": 0.0, "z": 3.0, "rotZ": 0.003}},
    {"efeito": "zoom_out", "intensidade": 0.9, "camera": {"x": 0.0, "y": -0.03, "z": 3.2, "rotZ": 0.004}},
    {"efeito": "pan_right", "intensidade": 1.0, "camera": {"x": 0.06, "y": 0.01, "z": 3.0, "rotZ": -0.003}},
)


def _ffmpeg_exe() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def _duracao_narracao(projeto: Dict[str, Any]) -> float:
    audio = projeto.get("audio_file")
    if audio:
        try:
            with tempfile.TemporaryDirectory() as tmp:
                local = os.path.join(tmp, "voz.mp3")
                download_file(audio, local)
                dur = float(get_media_duration(local))
                if dur > 0:
                    return dur
        except Exception:
            pass
    return float(projeto.get("duration_target") or 60.0)


def _coletar_videos(projeto: Dict[str, Any], keys: Optional[List[str]]) -> List[str]:
    """Lista de chaves de vídeo únicas, sem imagens/slides."""
    if keys:
        return list(dict.fromkeys(str(k) for k in keys if k))
    vistos: List[str] = []
    for item in projeto.get("timeline") or []:
        if str(item.get("type", "video")).lower() == "video" and item.get("key"):
            k = str(item["key"])
            if k not in vistos:
                vistos.append(k)
    if vistos:
        return vistos
    # Fallback: arquivos de vídeo enviados ao projeto
    pasta = os.path.join(LOCAL_STORAGE_DIR, "projects", str(projeto["id"]), "uploads")
    extensoes = (".mp4", ".mov", ".webm", ".mkv", ".m4v")
    if os.path.isdir(pasta):
        for nome in sorted(os.listdir(pasta)):
            if nome.lower().endswith(extensoes):
                vistos.append(
                    f"projects/{projeto['id']}/uploads/{nome}".replace(os.sep, "/")
                )
    return vistos


def montar_timeline_reportagem(
    project_id: str,
    keys: Optional[List[str]] = None,
    corte: float = CORTE_PADRAO,
) -> Dict[str, Any]:
    """Timeline 100% vídeo, corte fixo, sem slides e sem repetição consecutiva.

    Se houver clipes suficientes para preencher todos os blocos, nenhum clipe
    se repete (reportagem com catálogo de cenas distintas). Caso contrário, os
    clipes alternam sem nunca repetir dois seguidos.
    """
    projeto = get_project(project_id)
    if not projeto:
        raise ValueError("Projeto não encontrado.")
    pool = _coletar_videos(projeto, keys)
    if len(pool) < 2:
        raise ValueError("Envie ao menos 2 vídeos diferentes para montar a reportagem.")

    corte = max(2.0, min(12.0, float(corte or CORTE_PADRAO)))
    duracao_voz = _duracao_narracao(projeto)
    qtd_blocos = max(2, math.ceil(duracao_voz / corte))
    # Sem repetição alguma quando o catálogo cobre a duração inteira
    if len(pool) >= qtd_blocos:
        selecao = pool[:qtd_blocos]
    else:
        selecao = [pool[i % len(pool)] for i in range(qtd_blocos)]

    # Duração de cada clipe para definir trim seguro dentro da cena limpa
    duracoes: Dict[str, float] = {}
    for key in dict.fromkeys(selecao):
        try:
            with tempfile.TemporaryDirectory() as tmp:
                local = os.path.join(tmp, "clip")
                download_file(key, local)
                d = float(get_media_duration(local))
                if d > 0:
                    duracoes[key] = d
        except Exception:
            duracoes[key] = corte + 1.5

    timeline: List[Dict[str, Any]] = []
    restante = duracao_voz
    for i, key in enumerate(selecao):
        dur = round(min(corte, restante), 3) if restante > 0.2 else corte
        restante -= dur
        fonte_dur = duracoes.get(key, corte + 1.5)
        folga = max(0.0, fonte_dur - dur - 0.15)
        # Pequena variação de entrada para não usar sempre o mesmo frame inicial
        trim_start = round(min(folga, 0.25 * (i % 4)), 3)
        plano = EFEITOS[i % len(EFEITOS)]
        timeline.append({
            "id": f"cena_{i+1:03d}",
            "type": "video",
            "key": key,
            "duration": dur,
            "trim_start": trim_start,
            "trim_end": round(trim_start + dur, 3),
            "efeito": plano["efeito"],
            "intensidade": plano["intensidade"],
            "motion_plan": {**plano, "transition": "cut"},
            "beat": f"reportagem_cena_{i+1:03d}",
        })

    update_project_timeline(project_id, timeline)
    update_project_script_json(project_id, {
        "paragrafos": [p.strip() for p in (projeto.get("script") or "").split("\n\n") if p.strip()],
        "modo": "reportagem_video_to_video",
        "corte_segundos": corte,
        "sem_slides": True,
        "timeline_semantica": [
            {"beat": t["beat"], "tipo": "video", "duracao": t["duration"], "key": t["key"]}
            for t in timeline
        ],
    })
    log_compile(
        project_id,
        f"Reportagem vídeo→vídeo: {len(timeline)} cortes de {corte:.1f}s, "
        f"{len(dict.fromkeys(selecao))} vídeos distintos, zero slides.",
    )
    total = sum(t["duration"] for t in timeline)
    return {
        "status": "sucesso",
        "modo": "reportagem_video_to_video",
        "corte_segundos": corte,
        "blocos": len(timeline),
        "videos_distintos": len(dict.fromkeys(selecao)),
        "repeticoes_consecutivas": 0,
        "slides": 0,
        "duracao_total": round(total, 2),
        "duracao_narracao": round(duracao_voz, 2),
        "timeline": timeline,
    }


def gerar_especificacao_cena(project_id: str) -> Dict[str, Any]:
    """Especificação determinística para o palco Three.js do projeto."""
    projeto = get_project(project_id)
    if not projeto:
        raise ValueError("Projeto não encontrado.")
    timeline = projeto.get("timeline") or []
    if not timeline:
        raise ValueError("Timeline vazia. Monte a reportagem antes de abrir o palco 3D.")
    inicio = 0.0
    blocos: List[Dict[str, Any]] = []
    for item in timeline:
        if str(item.get("type", "video")).lower() != "video":
            continue
        dur = float(item.get("duration") or 0.0)
        plano = item.get("motion_plan") or {}
        camera = plano.get("camera") or EFEITOS[len(blocos) % len(EFEITOS)]["camera"]
        blocos.append({
            "id": item.get("id"),
            "key": item.get("key"),
            "url": "/api/storage/" + str(item["key"]),
            "inicio": round(inicio, 3),
            "duracao": dur,
            "trim_start": float(item.get("trim_start") or 0.0),
            "efeito": item.get("efeito") or "zoom_in",
            "intensidade": float(item.get("intensidade") or 1.0),
            "camera": camera,
            "transition": plano.get("transition") or "cut",
        })
        inicio += dur
    return {
        "project_id": project_id,
        "formato": projeto.get("format", "shorts"),
        "motor": "three_video_plane",
        "render": "webgl_video_texture",
        "transicao": "cut",
        "sem_slides": True,
        "shader": {
            "zoom_base": 1.02,
            "pan_amplitude": 0.035,
            "vignette": 0.28,
            "grain": 0.018,
            "contrast": 1.05,
            "saturation": 0.96,
        },
        "duracao_total": round(inicio, 3),
        "audio_url": (
            "/api/storage/" + str(projeto["audio_file"]) if projeto.get("audio_file") else None
        ),
        "blocos": blocos,
    }


def converter_webm_para_mp4(webm_path: str, mp4_path: str, audio_path: Optional[str] = None) -> None:
    """Transcodifica a gravação do palco Three.js para o MP4 final local."""
    cmd = [
        _ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y",
        "-i", webm_path,
    ]
    if audio_path and os.path.exists(audio_path):
        cmd += ["-i", audio_path, "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-shortest"]
    cmd += [
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4_path,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def salvar_render_three(project_id: str, conteudo_webm: bytes, narracao_local: Optional[str] = None) -> Dict[str, Any]:
    """Recebe o WebM gravado no palco Three.js e publica como MP4 final."""
    if not get_project(project_id):
        raise ValueError("Projeto não encontrado.")
    if len(conteudo_webm) < 1024:
        raise ValueError("Arquivo de vídeo vazio ou inválido.")
    with tempfile.TemporaryDirectory() as tmp:
        webm = os.path.join(tmp, "palco.webm")
        mp4 = os.path.join(tmp, "final.mp4")
        with open(webm, "wb") as f:
            f.write(conteudo_webm)
        converter_webm_para_mp4(webm, mp4, narracao_local)
        duracao = float(get_media_duration(mp4))
        chave = f"projects/{project_id}/output/final.mp4"
        upload_file(mp4, chave)
    update_project_status(project_id, "pronto")
    log_compile(project_id, "Render do palco Three.js convertido e publicado como MP4 final.")
    return {"status": "sucesso", "final_key": chave, "duracao_segundos": round(duracao, 2)}
