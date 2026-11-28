#!/usr/bin/env python3
"""Produção do teste principal NatoDark: Flamengo campeão brasileiro de 2026.

Roda com o Python do backend (edge-tts, Pillow, requests, imageio-ffmpeg).
Gera narração TTS, slides cinematográficos, thumbnail, usa o auto-scout de
mídia do projeto, monta a timeline sem legendas e salva o estado para compile.
"""
from __future__ import annotations

import asyncio
import json
import math
import os
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = Path(__file__).resolve().parents[2]
BACKEND = RAIZ / "backend"
sys.path.insert(0, str(BACKEND))

OUT = Path(__file__).resolve().parent
AUDIO_DIR = OUT / "audio"
SLIDES_DIR = OUT / "slides"
for d in (AUDIO_DIR, SLIDES_DIR):
    d.mkdir(parents=True, exist_ok=True)

API = "http://127.0.0.1:8000"
FF = imageio_ffmpeg.get_ffmpeg_exe()
VOZ = "pt-BR-AntonioNeural"
PITCH = "-2Hz"
RATE_INICIAL = "+16%"

ROTEIRO = json.loads((OUT / "roteiro.json").read_text(encoding="utf-8"))
BLOCOS = ROTEIRO["blocos"]

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_COND = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
if not os.path.isfile(FONT_COND):
    FONT_COND = FONT_BOLD

W, H = 1920, 1080
VERMELHO = (200, 16, 46)
VERMELHO_VIVO = (255, 59, 48)
BRANCO = (242, 242, 245)
CINZA = (138, 138, 148)
PRETO = (5, 5, 7)


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def duracao(caminho: Path) -> float:
    p = subprocess.run([FF, "-i", str(caminho)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", p.stderr)
    if not m:
        raise RuntimeError(f"Sem duração: {caminho}")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def api(method: str, caminho: str, *, json_body=None, files=None, timeout=300):
    url = API + caminho
    kwargs = {"timeout": timeout}
    if json_body is not None:
        kwargs["json"] = json_body
    if files is not None:
        kwargs["files"] = files
    r = requests.request(method, url, **kwargs)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {caminho} -> {r.status_code}: {r.text[:500]}")
    return r.json()


def fonte(tamanho: int, mono=False, cond=False):
    return ImageFont.truetype(FONT_MONO if mono else (FONT_COND if cond else FONT_BOLD), tamanho)


def quebrar_texto(draw, texto, font, largura_max):
    linhas, atual = [], ""
    for palavra in texto.split():
        candidata = f"{atual} {palavra}".strip()
        box = draw.textbbox((0, 0), candidata, font=font)
        if box[2] - box[0] > largura_max and atual:
            linhas.append(atual)
            atual = palavra
        else:
            atual = candidata
    if atual:
        linhas.append(atual)
    return linhas


def fundo(top, bottom, size=(W, H)):
    largura, altura = size
    faixa = Image.new("RGB", (1, altura))
    px = faixa.load()
    for y in range(altura):
        t = y / (altura - 1)
        px[0, y] = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
    return faixa.resize(size)


def finalizar(img, indice, total):
    d = ImageDraw.Draw(img, "RGBA")
    # Linha de sinal no topo
    d.rectangle([0, 0, W, 5], fill=(*VERMELHO_VIVO, 215))
    d.rectangle([0, 0, int(W * 0.32), 5], fill=(*BRANCO, 235))
    # Assinatura
    d.text((96, H - 92), "NATODARK  /  DECACAMPEÃO 2026", font=fonte(26, mono=True), fill=(*CINZA, 230))
    num = f"{indice + 1:02d} / {total:02d}"
    box = d.textbbox((0, 0), num, font=fonte(26, mono=True))
    d.text((W - 96 - (box[2] - box[0]), H - 92), num, font=fonte(26, mono=True), fill=(*CINZA, 230))
    # Grão leve
    ruido = Image.effect_noise((W, H), 22).convert("RGB")
    img = Image.blend(img, ruido, 0.032)
    return img


def slide(bloco, indice, total):
    estilo = bloco.get("visual", "title")
    headline = bloco.get("headline") or bloco["fala"][:28]

    if estilo == "stat":
        img = fundo((8, 8, 11), (19, 12, 15))
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([W // 2 - 420, H // 2 - 380, W // 2 + 420, H // 2 + 380], fill=(*VERMELHO, 26))
        fnum = fonte(230, cond=True)
        linhas = quebrar_texto(d, headline, fnum, W - 260)
        y = H // 2 - 110 * len(linhas)
        for linha in linhas:
            box = d.textbbox((0, 0), linha, font=fnum)
            x = (W - (box[2] - box[0])) // 2
            d.text((x + 6, y + 6), linha, font=fnum, fill=(0, 0, 0, 160))
            d.text((x, y), linha, font=fnum, fill=BRANCO)
            y += 175
        d.text((W // 2 - 130, H - 250), "O NÚMERO DA NOITE", font=fonte(28, mono=True), fill=VERMELHO_VIVO)

    elif estilo == "match":
        img = fundo((6, 6, 9), (14, 6, 9))
        d = ImageDraw.Draw(img, "RGBA")
        d.rectangle([0, 0, 12, H], fill=VERMELHO_VIVO)
        d.text((150, 150), "PALMEIRAS", font=fonte(62, cond=True), fill=CINZA)
        d.text((W - 150 - d.textbbox((0, 0), "FLAMENGO", font=fonte(62, cond=True))[2], 150),
               "FLAMENGO", font=fonte(62, cond=True), fill=BRANCO)
        fnum = fonte(300, cond=True)
        d.text((250, 300), "1", font=fnum, fill=BRANCO)
        d.text((W // 2 - 40, 350), "x", font=fonte(190, cond=True), fill=VERMELHO_VIVO)
        d.text((W - 370, 300), "1", font=fnum, fill=BRANCO)
        d.text((250, 760), headline, font=fonte(58, cond=True), fill=BRANCO)
        d.line([150, 720, W - 150, 720], fill=(*VERMELHO, 180), width=3)

    elif estilo == "question":
        img = fundo((120, 8, 26), (58, 5, 15))
        d = ImageDraw.Draw(img, "RGBA")
        d.text((W - 540, 60), "?", font=fonte(720, cond=True), fill=(0, 0, 0, 55))
        f = fonte(132, cond=True)
        linhas = quebrar_texto(d, headline, f, W - 320)
        y = max(150, H // 2 - 90 * len(linhas))
        for linha in linhas:
            box = d.textbbox((0, 0), linha, font=f)
            d.text(((W - (box[2] - box[0])) // 2, y), linha, font=f, fill=BRANCO)
            y += 150

    elif estilo == "quote":
        img = fundo((10, 10, 14), (22, 16, 20))
        d = ImageDraw.Draw(img, "RGBA")
        d.text((100, 90), "“", font=fonte(260, cond=True), fill=VERMELHO_VIVO)
        f = fonte(88, cond=True)
        linhas = quebrar_texto(d, headline, f, W - 420)
        y = 330
        for linha in linhas:
            d.text((190, y), linha, font=f, fill=BRANCO)
            y += 108
        d.rectangle([188, y + 20, 360, y + 26], fill=VERMELHO_VIVO)

    elif estilo == "interrupt":
        img = Image.new("RGB", (W, H), VERMELHO_VIVO)
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(0, W, 90):
            d.line([(i, H), (i + 420, 0)], fill=(0, 0, 0, 32), width=26)
        f = fonte(190, cond=True)
        linhas = quebrar_texto(d, headline, f, W - 220)
        y = H // 2 - 110 * len(linhas)
        for linha in linhas:
            box = d.textbbox((0, 0), linha, font=f)
            d.text(((W - (box[2] - box[0])) // 2, y), linha, font=f, fill=PRETO)
            y += 205
        d.text((96, H - 92), "PATTERN INTERRUPT", font=fonte(26, mono=True), fill=PRETO)

    else:  # title
        img = fundo((6, 6, 9), (17, 11, 14))
        d = ImageDraw.Draw(img, "RGBA")
        d.rectangle([96, 190, 108, 880], fill=VERMELHO_VIVO)
        d.rectangle([140, 200, 150, 260], fill=BRANCO)
        f = fonte(118, cond=True)
        linhas = quebrar_texto(d, headline, f, W - 420)
        y = max(170, H // 2 - 85 * len(linhas))
        for linha in linhas:
            d.text((170, y + 5), linha, font=f, fill=(0, 0, 0, 170))
            d.text((165, y), linha, font=f, fill=BRANCO)
            y += 165
        d.ellipse([W - 470, 120, W + 180, 770], outline=(*VERMELHO, 105), width=14)

    return finalizar(img, indice, total)


def gerar_thumb():
    img = fundo((7, 7, 10), (24, 8, 12), size=(1280, 720))
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon([(720, 0), (1280, 0), (1280, 720), (420, 720)], fill=(*VERMELHO, 55))
    d.rectangle([0, 0, 16, 720], fill=VERMELHO_VIVO)
    d.text((70, 55), "NATODARK  /  21.11.2026", font=fonte(24, mono=True), fill=BRANCO)
    f = fonte(128, cond=True)
    for i, linha in enumerate(["DECACAMPEÃO"]):
        d.text((72, 175 + i * 145), linha, font=f, fill=BRANCO)
    d.rectangle([72, 330, 520, 342], fill=VERMELHO_VIVO)
    d.text((72, 370), "FLAMENGO É CAMPEÃO BRASILEIRO DE 2026", font=fonte(42, cond=True), fill=BRANCO)
    d.text((72, 445), "PALMEIRAS 1  x  1  FLAMENGO", font=fonte(44, cond=True), fill=VERMELHO_VIVO)
    d.text((72, 525), "O GOL DE SAMUEL LINO. A VIRADA. OS NÚMEROS.", font=fonte(27, mono=True), fill=CINZA)
    # Seta de sinal
    d.polygon([(1030, 600), (1210, 600), (1210, 570), (1270, 625), (1210, 680), (1210, 650), (1030, 650)], fill=VERMELHO_VIVO)
    ruido = Image.effect_noise(img.size, 20).convert("RGB")
    img = Image.blend(img, ruido, 0.03)
    destino = OUT / "thumb.jpg"
    img.save(destino, "JPEG", quality=92)
    return destino


# ---------------------------------------------------------------------------
# 1. Narração TTS
# ---------------------------------------------------------------------------
async def narrar(rate):
    for i, bloco in enumerate(BLOCOS):
        destino = AUDIO_DIR / f"voz_{i + 1:02d}.mp3"
        if destino.exists() and getattr(narrar, "rate_usado", None) == rate:
            continue
        comm = edge_tts.Communicate(bloco["fala"], VOZ, rate=rate, pitch=PITCH)
        await comm.save(str(destino))
        print(f"TTS {i + 1:02d}/{len(BLOCOS)}", flush=True)
    narrar.rate_usado = rate


async def main_tts():
    marcador = OUT / "tts_rate.txt"
    if marcador.exists() and all(
        (AUDIO_DIR / f"voz_{i + 1:02d}.mp3").exists() for i in range(len(BLOCOS))
    ):
        rate = marcador.read_text(encoding="utf-8").strip()
        durs = [duracao(AUDIO_DIR / f"voz_{i + 1:02d}.mp3") for i in range(len(BLOCOS))]
        print(f"TTS reaproveitado em {rate}: {sum(durs):.1f}s", flush=True)
        return durs, rate

    await narrar(RATE_INICIAL)
    durs = [duracao(AUDIO_DIR / f"voz_{i + 1:02d}.mp3") for i in range(len(BLOCOS))]
    alvo_fala = 290.0
    total = sum(durs)
    print(f"Fala: {total:.1f}s em {RATE_INICIAL}", flush=True)
    if total > alvo_fala:
        # Ajuste linear: duração cai quando a taxa sobe.
        r0 = float(RATE_INICIAL.rstrip("%")) / 100
        r1 = ((1 + r0) * total / alvo_fala - 1) * 100
        r1 = max(-10, min(28, int(round(r1))))
        if abs(r1 - r0 * 100) > 2:
            novo = f"{r1:+d}%"
            print(f"Reajustando velocidade para {novo}", flush=True)
            await narrar(novo)
            durs = [duracao(AUDIO_DIR / f"voz_{i + 1:02d}.mp3") for i in range(len(BLOCOS))]
            marcador.write_text(novo, encoding="utf-8")
            return durs, novo
    marcador.write_text(RATE_INICIAL, encoding="utf-8")
    return durs, RATE_INICIAL


duracoes_fala, rate_usado = asyncio.run(main_tts())
total_fala = sum(duracoes_fala)

# Pausas: curtas entre blocos, maiores nos pattern interrupts e viradas.
pausas = []
for i, b in enumerate(BLOCOS):
    if b.get("interrupt"):
        p = 1.10
    elif b["tipo"] == "cliffhanger":
        p = 0.62
    elif b["tipo"] == "giro":
        p = 0.42
    else:
        p = 0.34
    pausas.append(p)

duracoes_bloco = [round(f + p, 2) for f, p in zip(duracoes_fala, pausas)]
total_video = sum(duracoes_bloco)
if total_video < 298:
    extra = (300.0 - total_video) / len(BLOCOS)
    duracoes_bloco = [round(d + extra, 2) for d in duracoes_bloco]
    pausas = [round(p + extra, 2) for p in pausas]
    total_video = sum(duracoes_bloco)
elif total_video > 303:
    corte = (total_video - 300.0) / len(BLOCOS)
    duracoes_bloco = [round(max(f + 0.12, d - corte), 2) for d, f in zip(duracoes_bloco, duracoes_fala)]
    pausas = [round(max(0.12, d - f), 2) for d, f in zip(duracoes_bloco, duracoes_fala)]
    total_video = sum(duracoes_bloco)

print(f"Fala {total_fala:.1f}s | pausas {sum(pausas):.1f}s | vídeo {total_video:.1f}s | voz {rate_usado}", flush=True)

# ---------------------------------------------------------------------------
# 2. Concatena narração + silêncios
# ---------------------------------------------------------------------------
sil_dir = AUDIO_DIR / "silencios"
sil_dir.mkdir(exist_ok=True)
lista = OUT / "concat_audio.txt"
linhas = []
for i, pausa in enumerate(pausas):
    linhas.append(f"file 'audio/voz_{i + 1:02d}.mp3'")
    sil = sil_dir / f"sil_{i + 1:02d}.mp3"
    subprocess.run([
        FF, "-y", "-loglevel", "error", "-f", "lavfi",
        "-i", f"anullsrc=r=24000:cl=mono", "-t", f"{pausa:.3f}", str(sil),
    ], check=True)
    linhas.append(f"file 'audio/silencios/sil_{i + 1:02d}.mp3'")
lista.write_text("\n".join(linhas) + "\n", encoding="utf-8")
narracao = OUT / "narracao.mp3"
subprocess.run([
    FF, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
    "-i", str(lista), "-c:a", "libmp3lame", "-b:a", "192k", str(narracao),
], check=True)
print(f"Narração: {narracao} ({duracao(narracao):.1f}s)", flush=True)

# ---------------------------------------------------------------------------
# 3. Slides + thumb
# ---------------------------------------------------------------------------
for i, bloco in enumerate(BLOCOS):
    caminho = SLIDES_DIR / f"slide_{i + 1:02d}.jpg"
    slide(bloco, i, len(BLOCOS)).save(caminho, "JPEG", quality=92)
thumb = gerar_thumb()
print(f"Slides: {len(BLOCOS)} | thumb: {thumb}", flush=True)

# ---------------------------------------------------------------------------
# 4. Projeto real na API
# ---------------------------------------------------------------------------
proj = api("POST", "/api/projects", json_body={
    "name": "Flamengo Decacampeão 2026 — Teste Principal",
    "format": "standard",
})
pid = proj["id"]
print("Projeto:", pid, flush=True)

roteiro_json = {
    "titulo": ROTEIRO["titulo"],
    "thumbnail_text": ROTEIRO["thumbnail_text"],
    "formato": "standard",
    "duracao_estimada_segundos": round(total_video, 2),
    "sec_per_block": round(total_video / len(BLOCOS), 2),
    "blocos": [
        {
            "tipo": b["tipo"],
            "fala": b["fala"],
            "sugestao_visual": b.get("visual", "title"),
            "duracao_segundos": duracoes_bloco[i],
            "youtube_inicio": 0.0,
        }
        for i, b in enumerate(BLOCOS)
    ],
}
api("POST", f"/api/projects/{pid}/script", json_body={
    "script": "\n".join(b["fala"] for b in BLOCOS),
    "subtitle_mode": "none",
    "subtitle_style": {
        "FontName": "Arial", "FontSize": 48, "PrimaryColour": "#FFFFFF",
        "OutlineColour": "#000000", "Outline": 3, "Alignment": 2,
        "sec_per_block": roteiro_json["sec_per_block"],
    },
})

import database  # noqa: E402
database.update_project_script_json(pid, roteiro_json)

# Upload da narração
audio_resp = api("POST", f"/api/projects/{pid}/upload/audio", files={
    "file": ("narracao_flamengo.mp3", narracao.open("rb"), "audio/mpeg"),
})
print("Áudio:", audio_resp.get("key"), flush=True)

# ---------------------------------------------------------------------------
# 5. Auto-scout: 6 clipes reais do YouTube para os blocos de abertura
# ---------------------------------------------------------------------------
urls = [
    "https://www.youtube.com/watch?v=c-cLZVseSm0",  # ge tv
    "https://www.youtube.com/watch?v=au2dnhhNgYI",  # UOL Esporte
    "https://www.youtube.com/watch?v=60SCfng1mak",  # FUTNÁTICO
    "https://www.youtube.com/watch?v=_ZABVI2ph0Y",  # FutParódias
    "https://www.youtube.com/watch?v=ni-kaMdjUl0",  # campanha
    "https://www.youtube.com/watch?v=EROzSENwRXU",  # gols dos títulos
]
try:
    scout = api("POST", f"/api/projects/{pid}/media/auto", json_body={
        "tema": ROTEIRO["titulo"],
        "fontes": ["youtube"],
        "youtube_urls": urls,
        "youtube_licenca": "YouTube — uso em teste interno; créditos em credits.json",
        "usar_gemini": False,
        "usar_cenas": True,
        "max_blocos": len(urls),
    }, timeout=1200)
    midias = scout.get("timeline") or []
    print(f"Auto-scout: {scout.get('videos')} vídeos, {scout.get('imagens')} imagens, fontes {scout.get('fontes_usadas')}", flush=True)
except Exception as err:
    print("Auto-scout falhou, usando slides:", str(err)[:400], flush=True)
    midias = []

# ---------------------------------------------------------------------------
# 6. Upload dos slides e timeline final sincronizada com a narração
# ---------------------------------------------------------------------------
timeline = []
for i, bloco in enumerate(BLOCOS):
    dur = duracoes_bloco[i]
    if i < len(midias) and midias[i].get("key"):
        item = dict(midias[i])
        item["duration"] = dur
        if item.get("type") == "video":
            item["trim_start"] = 0.0
            item["trim_end"] = min(float(item.get("trim_end") or dur), dur)
            if item["trim_end"] <= 0:
                item["trim_end"] = dur
        item["name"] = f"{i + 1:02d} · {bloco['tipo']} · {item.get('fonte', 'YouTube')}"
        timeline.append(item)
        continue
    caminho = SLIDES_DIR / f"slide_{i + 1:02d}.jpg"
    resp = api("POST", f"/api/projects/{pid}/upload/image", files={
        "file": (caminho.name, caminho.open("rb"), "image/jpeg"),
    })
    timeline.append({
        "id": f"nd_{uuid.uuid4().hex[:10]}",
        "type": "image",
        "key": resp["key"],
        "url": resp.get("url", ""),
        "name": f"{i + 1:02d} · {bloco['tipo']} · {bloco.get('visual', 'title')}",
        "duration": dur,
        "trim_start": 0.0,
        "trim_end": 0.0,
        "auto": False,
    })
    print(f"Slide {i + 1:02d}/{len(BLOCOS)} enviado", flush=True)

api("POST", f"/api/projects/{pid}/timeline", json_body={"timeline": timeline})

state = {
    "project_id": pid,
    "titulo": ROTEIRO["titulo"],
    "thumbnail_text": ROTEIRO["thumbnail_text"],
    "duracao_video": round(sum(t["duration"] for t in timeline), 2),
    "duracao_fala": round(total_fala, 2),
    "rate_voz": rate_usado,
    "voz": VOZ,
    "blocos": len(BLOCOS),
    "clipes_youtube": sum(1 for t in timeline if t["type"] == "video"),
    "slides": sum(1 for t in timeline if t["type"] == "image"),
    "thumb": str(thumb),
    "narracao": str(narracao),
    "modo_legenda": "none",
}
(OUT / "state.json").write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
print("ESTADO:", json.dumps(state, ensure_ascii=False), flush=True)
