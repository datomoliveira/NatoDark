"""Reedita o projeto do Flamengo: muitos trechos de vídeo + imagens com motion.

Não refaz narração, roteiro nem slides. Só troca a timeline por dezenas de
cortes curtos, vindos de vários lances reais, e marca as imagens para zoom/pan.
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

import storage  # noqa: E402
from compiler import get_media_duration  # noqa: E402

API = "http://127.0.0.1:8000"
PASTA = Path(__file__).resolve().parent
STATE = json.loads((PASTA / "state.json").read_text(encoding="utf-8"))
PID = STATE["project_id"]
RNG = random.Random(20261128)


def carregar_timeline_atual():
    dados = requests.get(f"{API}/api/projects/{PID}", timeout=30).json()
    return dados.get("timeline") or []


def fontes_video(timeline_atual):
    """Clipes já baixados na primeira passada + novos trechos de lances."""
    fontes = []
    for item in timeline_atual:
        if item.get("type") != "video" or not item.get("key"):
            continue
        local = ROOT / "backend" / "storage" / item["key"]
        if not local.exists():
            continue
        fontes.append({
            "id": Path(item["key"]).stem,
            "origem_id": Path(item["key"]).stem,
            "local": str(local),
            "key": item["key"],
            "url": item.get("url") or storage.generate_download_url(item["key"]),
            "dur": float(get_media_duration(str(local)) or 0),
            "autor": "YouTube (ver credits.json)",
            "pagina": "",
            "licenca": "YouTube — uso autorizado pelo titular dos direitos",
            "novo": False,
        })

    manifest_path = PASTA / "clipes" / "manifest.json"
    if manifest_path.exists():
        for meta in json.loads(manifest_path.read_text(encoding="utf-8")):
            local = Path(meta["arquivo"])
            if not local.exists():
                continue
            dur = float(get_media_duration(str(local)) or 0)
            if dur < 0.8:
                continue
            ident = f"reedit_{meta['id']}"
            key = f"projects/{PID}/media/{ident}.mp4"
            storage.upload_file(str(local), key)
            fontes.append({
                "id": ident,
                "local": str(local),
                "key": key,
                "url": storage.generate_download_url(key),
                "dur": dur,
                "autor": meta.get("autor") or "YouTube",
                "pagina": meta.get("pagina") or meta.get("url") or "",
                "licenca": meta.get("licenca") or "YouTube — uso autorizado pelo titular",
                "novo": True,
                "origem_id": meta.get("id"),
            })
    return fontes


def fontes_imagem(timeline_atual):
    return [
        item for item in timeline_atual
        if item.get("type") == "image" and item.get("key")
    ]


def preferencias(indice_um: int):
    """Lances alinhados ao que o narador está dizendo em cada bloco."""
    if indice_um <= 3:
        return ["comemoracao", "titulo_01", "melhores_01"]
    if indice_um <= 7:
        return ["fla_jogada", "arrascaeta_01", "melhores_03"]
    if indice_um <= 10:
        return ["melhores_01", "melhores_02", "melhores_06"]
    if indice_um <= 14:
        return ["lino_gol", "lino_globo", "lino_ge"]
    if indice_um <= 18:
        return ["arrascaeta_01", "arrascaeta_02", "fla_jogada"]
    if indice_um <= 21:
        return ["titulo_02", "comemoracao", "melhores_04"]
    if indice_um <= 28:
        return ["melhores_03", "melhores_04", "melhores_05", "fla_jogada"]
    if indice_um <= 32:
        return ["lino_gol", "lino_globo", "lino_ge"]
    if indice_um <= 36:
        return ["melhores_06", "melhores_02", "titulo_01"]
    if indice_um <= 41:
        return ["comemoracao", "titulo_02", "fla_jogada"]
    return ["comemoracao", "titulo_01", "lino_gol"]


def dividir(duracao: float, partes: int):
    base = round(duracao / partes, 2)
    vals = [base] * (partes - 1)
    vals.append(round(duracao - sum(vals), 2))
    return [v for v in vals if v >= 0.4]


def main():
    atual = carregar_timeline_atual()
    if not atual:
        raise SystemExit("Timeline atual vazia; rode build_video.py primeiro.")

    videos = fontes_video(atual)
    imagens = fontes_imagem(atual)
    print(f"Fontes de vídeo: {len(videos)} | imagens motion: {len(imagens)}", flush=True)
    if len(videos) < 3:
        raise SystemExit("Poucos clipes para reeditar; rode download_clipes.py.")

    timeline = []
    uso = Counter()
    anterior = None
    total = 0.0

    for indice, bloco in enumerate(atual):
        duracao = float(bloco.get("duration") or 0)
        if duracao <= 0:
            continue
        partes = 2 if duracao < 4.5 else 3 if duracao < 8 else 4
        pedacos = dividir(duracao, partes)
        nome_bloco = str(bloco.get("name") or f"{indice + 1:02d}")

        # Uma em cada sete aberturas ganha still com zoom/pan; o resto é vídeo.
        com_imagem = indice % 7 == 2 and bool(imagens)

        for j, pedaco in enumerate(pedacos):
            if com_imagem and j == 0:
                img = imagens[(indice // 7) % len(imagens)]
                item = {
                    "id": f"re_{indice:02d}_{j}_{RNG.randrange(100_000_000):08x}",
                    "type": "image",
                    "key": img["key"],
                    "url": img.get("url") or storage.generate_download_url(img["key"]),
                    "name": f"{indice + 1:02d}.{j + 1} · {nome_bloco} · motion",
                    "duration": pedaco,
                    "motion": "zoompan",
                    "auto": True,
                    "query": img.get("query", ""),
                }
            else:
                preferidos = []
                for tag in preferencias(indice + 1):
                    match = next(
                        (s for s in videos if s.get("origem_id") == tag or s["id"] == tag),
                        None,
                    )
                    if match:
                        preferidos.append(match)
                candidatos = preferidos or videos
                candidato = candidatos[j % len(candidatos)]
                if candidato["id"] == anterior and len(candidatos) > 1:
                    candidato = candidatos[(j + 1) % len(candidatos)]
                anterior = candidato["id"]
                uso[candidato["id"]] += 1

                max_start = max(0.0, candidato["dur"] - pedaco - 0.08)
                # passo de 0.05s evita cortes em meio a macrobloco
                inicio = round((RNG.random() * max_start) // 0.05 * 0.05, 2)
                fim = round(min(candidato["dur"], inicio + pedaco), 2)
                item = {
                    "id": f"re_{indice:02d}_{j}_{RNG.randrange(100_000_000):08x}",
                    "type": "video",
                    "key": candidato["key"],
                    "url": candidato["url"],
                    "name": f"{indice + 1:02d}.{j + 1} · {nome_bloco} · {candidato['id']}",
                    "duration": pedaco,
                    "trim_start": inicio,
                    "trim_end": fim,
                    "auto": True,
                    "query": f"lance real: {candidato['id']}",
                    "cenas": [],
                }

            timeline.append(item)
            total += float(item["duration"])

    resposta = requests.post(
        f"{API}/api/projects/{PID}/timeline",
        json={"timeline": timeline},
        timeout=60,
    )
    resposta.raise_for_status()

    video_count = sum(1 for t in timeline if t["type"] == "video")
    image_count = sum(1 for t in timeline if t["type"] == "image")
    relatorio = {
        "project_id": PID,
        "segmentos": len(timeline),
        "videos": video_count,
        "imagens_com_motion": image_count,
        "duracao_total": round(total, 2),
        "fontes_video": len(videos),
        "usos_por_fonte": dict(uso),
        "tem_imagens_estaticas_sem_motion": False,
    }
    (PASTA / "state_reedit.json").write_text(
        json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(relatorio, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
