"""Estúdio de voz: upload, edge-tts e clonagem local opcional.

Regras desta fábrica:
  - nada de modelo pesado ligado por padrão;
  - narração gravada pelo usuário continua sendo o modo padrão;
  - edge-tts é o caminho leve aprovado (pt-BR-AntonioNeural, +16%);
  - clonagem local só roda se `NATODARK_ENABLE_VOICE_CLONE=1` e o usuário
    instalar `requirements-voice.txt` (torch + coqui-tts + soundfile);
  - o texto original do roteiro nunca é enviado para a nuvem na clonagem.

A clonagem usa XTTS-v2 (pesos CPML, termos próprios). Antes de usar em vídeo
monetizado, leia/aceite esses termos. O modo padrão da fábrica não depende
disso.
"""
from __future__ import annotations

import asyncio
import importlib.util
import os
import re
import subprocess
import tempfile
import uuid
from typing import Any, Dict, List, Optional

import imageio_ffmpeg

from database import (
    get_project, update_project_audio, update_project_script,
    update_project_voice_config,
)
from storage import download_file, upload_file

VOZ_PADRAO = os.environ.get("NATODARK_TTS_VOICE", "pt-BR-AntonioNeural").strip()
RATE_PADRAO = os.environ.get("NATODARK_TTS_RATE", "+16%").strip()
MODOS = ("uploaded", "edge", "clone")

VOZES_PT_BR = [
    "pt-BR-AntonioNeural",
    "pt-BR-FranciscaNeural",
    "pt-BR-BrendaNeural",
    "pt-BR-DonatoNeural",
    "pt-BR-ElzaNeural",
    "pt-BR-FabioNeural",
    "pt-BR-GiovannaNeural",
    "pt-BR-HumbertoNeural",
    "pt-BR-JulioNeural",
    "pt-BR-LeilaNeural",
    "pt-BR-LeticiaNeural",
    "pt-BR-ManuelaNeural",
    "pt-BR-NicolauNeural",
    "pt-BR-ValerioNeural",
    "pt-BR-YaraNeural",
]

_CLONE_MODEL = None


def modo_valido(modo: Optional[str]) -> str:
    valor = str(modo or "uploaded").strip().lower()
    return valor if valor in MODOS else "uploaded"


def disponibilidade() -> Dict[str, Any]:
    """Estado real das opções de voz, sem carregar modelos nem expor chaves."""
    edge_ok = bool(importlib.util.find_spec("edge_tts"))
    clone_ligado = os.environ.get("NATODARK_ENABLE_VOICE_CLONE", "0").strip().lower() in (
        "1", "true", "yes", "on",
    )
    clone_deps = all(
        bool(importlib.util.find_spec(nome))
        for nome in ("TTS", "torch", "soundfile")
    )
    return {
        "modos": list(MODOS),
        "uploaded": {"disponivel": True, "custo": "zero", "observacao": "Use o upload de áudio da aba de voz."},
        "edge": {
            "disponivel": edge_ok,
            "custo": "zero",
            "observacao": "edge-tts: voz online da Microsoft, sem chave. Pode mudar sem aviso.",
        },
        "clone": {
            "disponivel": clone_ligado and clone_deps,
            "ligado": clone_ligado,
            "dependencias_instaladas": clone_deps,
            "modelo": "xtts_v2",
            "custo": "zero em hardware local",
            "observacao": (
                "Pesos CPML com termos próprios: leia/aceite antes de usar em vídeo monetizado. "
                "Desligado por padrão para não estourar a RAM de 8 GB."
            ),
        },
        "voz_padrao": VOZ_PADRAO,
        "rate_padrao": RATE_PADRAO,
        "vozes_pt_br": VOZES_PT_BR,
        "ram_estimada_clone_gb": "~3-5 GB em CPU; não execute junto com HyperFrames",
    }


def texto_do_projeto(project: Dict[str, Any]) -> str:
    """Usa as falas do roteiro JSON; cai para o texto simples se não houver."""
    roteiro = project.get("script_json") or {}
    falas: List[str] = []
    for bloco in roteiro.get("blocos") or []:
        if isinstance(bloco, dict):
            fala = str(bloco.get("fala") or "").strip()
            if fala:
                falas.append(fala)
    if falas:
        return "\n".join(falas)
    return str(project.get("script") or "").strip()


async def _edge_tts_gravar(texto: str, voz: str, rate: str, destino_mp3: str, destino_srt: str):
    import edge_tts

    comunicador = edge_tts.Communicate(texto, voice=voz or VOZ_PADRAO, rate=rate or RATE_PADRAO)
    maker = edge_tts.SubMaker()
    with open(destino_mp3, "wb") as arquivo:
        async for pedaco in comunicador.stream():
            tipo = pedaco.get("type")
            if tipo == "audio":
                arquivo.write(pedaco["data"])
            elif tipo in ("WordBoundary", "SentenceBoundary"):
                maker.feed(pedaco)
    if destino_srt:
        srt = maker.get_srt().strip()
        with open(destino_srt, "w", encoding="utf-8") as arquivo:
            arquivo.write(srt if srt else _srt_simples(texto))


def _srt_simples(texto: str, segundos_por_linha: float = 3.0) -> str:
    linhas = [linha.strip() for linha in texto.splitlines() if linha.strip()]
    blocos = []
    for i, linha in enumerate(linhas):
        ini = i * segundos_por_linha
        fim = ini + segundos_por_linha
        blocos.append(
            f"{i+1}\n{_ts(ini)} --> {_ts(fim)}\n{linha}\n"
        )
    return "\n".join(blocos)


def _ts(segundos: float) -> str:
    h = int(segundos // 3600)
    m = int((segundos % 3600) // 60)
    s = int(segundos % 60)
    ms = int(round((segundos - int(segundos)) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d},{min(ms, 999):03d}"


def _carregar_clone():
    global _CLONE_MODEL
    if _CLONE_MODEL is not None:
        return _CLONE_MODEL
    # Limita threads ANTES de importar torch: essencial em máquina de 8 GB.
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    os.environ.setdefault("MKL_NUM_THREADS", "2")
    from TTS.api import TTS
    import torch

    torch.set_num_threads(max(1, min(2, os.cpu_count() or 1)))
    dispositivo = os.environ.get("NATODARK_VOICE_CLONE_DEVICE", "cpu").strip().lower()
    if dispositivo == "cuda" and not torch.cuda.is_available():
        dispositivo = "cpu"
    _CLONE_MODEL = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(dispositivo)
    return _CLONE_MODEL


def _pedacos(texto: str, tamanho: int = 180) -> List[str]:
    """Quebra em falas curtas para não estourar memória com texto longo."""
    partes = [p.strip() for p in re.split(r"(?<=[.!?;])\s+|\n+", texto) if p.strip()]
    pedacos: List[str] = []
    atual = ""
    for parte in partes:
        if len(atual) + len(parte) + 1 <= tamanho:
            atual = f"{atual} {parte}".strip()
        else:
            if atual:
                pedacos.append(atual)
            atual = parte[:tamanho]
            while len(atual) >= tamanho:
                pedacos.append(atual[:tamanho])
                atual = atual[tamanho:]
    if atual:
        pedacos.append(atual)
    return pedacos or [texto[:tamanho]]


def _clone_tts_gravar(texto: str, referencia: str, destino_wav: str):
    tts = _carregar_clone()
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory(prefix="nd_clone_") as tmp:
        arquivos = []
        for i, pedaco in enumerate(_pedacos(texto)):
            caminho = os.path.join(tmp, f"parte_{i:04d}.wav")
            tts.tts_to_file(text=pedaco, speaker_wav=referencia, language="pt", file_path=caminho)
            arquivos.append(caminho)
        if len(arquivos) == 1:
            import shutil
            shutil.copy2(arquivos[0], destino_wav)
            return
        lista = os.path.join(tmp, "lista.txt")
        with open(lista, "w", encoding="utf-8") as f:
            for caminho in arquivos:
                f.write(f"file '{caminho.replace(chr(92), '/')}'\n")
        subprocess.run(
            [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", lista,
             "-c", "copy", destino_wav],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )


def _publicar_narracao(
    projeto_id: str,
    arquivo_local: str,
    extensao: str,
    srt_local: Optional[str],
    modo: str,
    voz: str,
    rate: str,
) -> Dict[str, Any]:
    chave_audio = f"projects/{projeto_id}/audio/voz_{uuid.uuid4().hex[:10]}{extensao}"
    audio_key = upload_file(arquivo_local, chave_audio)
    update_project_audio(projeto_id, audio_key)

    projeto = get_project(projeto_id) or {}
    estilo = dict(projeto.get("subtitle_style") or {})
    if srt_local and os.path.exists(srt_local) and os.path.getsize(srt_local) > 0:
        chave_srt = f"projects/{projeto_id}/subtitle/voz_{uuid.uuid4().hex[:10]}.srt"
        estilo["srt_key"] = upload_file(srt_local, chave_srt)
    roteiro = projeto.get("script_json") or {}
    blocos = roteiro.get("blocos") or []
    if blocos:
        estilo["sec_per_block"] = round(
            float(roteiro.get("duracao_estimada_segundos") or 0) / max(len(blocos), 1), 2
        ) or estilo.get("sec_per_block", 3.0)

    update_project_script(
        projeto_id,
        str(projeto.get("script") or ""),
        projeto.get("subtitle_mode") or "none",
        estilo,
    )
    update_project_voice_config(
        projeto_id,
        voice_mode=modo,
        tts_voice=voz if modo != "clone" else "clonagem-local",
        tts_rate=rate if modo != "clone" else "natural",
    )
    return {
        "status": "sucesso",
        "modo": modo,
        "audio_key": audio_key,
        "srt_key": estilo.get("srt_key"),
        "observacao": (
            "Narração gerada e salva no storage. Use 'Sincronizar com minha voz' "
            "se quiser refazer o alinhamento com whisper local."
        ),
    }


def gerar_narracao(
    projeto_id: str,
    *,
    modo: str = "edge",
    voz: Optional[str] = None,
    rate: Optional[str] = None,
    referencia_key: Optional[str] = None,
) -> Dict[str, Any]:
    """Gera a narração do projeto no modo escolhido e salva no storage."""
    projeto = get_project(projeto_id)
    if not projeto:
        raise ValueError("Projeto não encontrado.")
    modo = modo_valido(modo)
    if modo == "uploaded":
        raise ValueError("No modo 'Minha voz', envie o áudio pelo upload da aba de voz.")

    texto = texto_do_projeto(projeto)
    if not texto:
        raise ValueError("Gere ou escreva um roteiro antes de narra-lo.")

    voz = (voz or projeto.get("tts_voice") or VOZ_PADRAO).strip()
    rate = (rate or projeto.get("tts_rate") or RATE_PADRAO).strip()
    info = disponibilidade()

    with tempfile.TemporaryDirectory(prefix="nd_voice_") as tmp:
        if modo == "edge":
            if not info["edge"]["disponivel"]:
                raise RuntimeError("edge-tts não está instalado (pip install -r requirements.txt).")
            mp3 = os.path.join(tmp, "narracao.mp3")
            srt = os.path.join(tmp, "narracao.srt")
            asyncio.run(_edge_tts_gravar(texto, voz, rate, mp3, srt))
            return _publicar_narracao(projeto_id, mp3, ".mp3", srt, modo, voz, rate)

        if not info["clone"]["disponivel"]:
            raise RuntimeError(
                "Clonagem desligada. Instale requirements-voice.txt e ligue "
                "NATODARK_ENABLE_VOICE_CLONE=1 no .env do backend."
            )
        ref_key = (referencia_key or projeto.get("voice_clone_key") or "").strip()
        if not ref_key:
            raise ValueError("Envie uma amostra de voz (10-30s) para clonar.")
        referencia = os.path.join(tmp, "referencia.wav")
        download_file(ref_key, referencia)
        wav = os.path.join(tmp, "narracao_clone.wav")
        _clone_tts_gravar(texto, referencia, wav)
        return _publicar_narracao(projeto_id, wav, ".wav", None, modo, voz, rate)
