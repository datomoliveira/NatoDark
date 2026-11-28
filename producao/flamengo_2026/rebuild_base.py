"""Reconstrói a timeline-base de 300s a partir dos 45 blocos do roteiro.

Usado quando a edição via IA precisa ser reaplicada: evita empilhar cortes
sobre uma timeline já editada (o que encolhia o vídeo para 40s).
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

import database  # noqa: E402
import storage  # noqa: E402
from compiler import get_media_duration  # noqa: E402
from reedit_timeline import dividir, preferencias  # noqa: E402

PASTA = Path(__file__).resolve().parent
PID = json.loads((PASTA / "state.json").read_text(encoding="utf-8"))["project_id"]
RNG = random.Random(20261128)

projeto = database.get_project(PID)
blocos = (projeto.get("script_json") or {}).get("blocos") or []
if len(blocos) != 45:
    raise SystemExit(f"Esperava 45 blocos no roteiro; encontrei {len(blocos)}.")

media_dir = Path(storage.LOCAL_STORAGE_DIR) / "projects" / PID / "media"
uploads_dir = Path(storage.LOCAL_STORAGE_DIR) / "projects" / PID / "uploads"

fontes = []
for arquivo in sorted(media_dir.glob("*.mp4")):
    dur = float(get_media_duration(str(arquivo)) or 0)
    if dur < 0.8:
        continue
    chave = f"projects/{PID}/media/{arquivo.name}"
    fontes.append({
        "id": arquivo.stem,
        "key": chave,
        "url": storage.generate_download_url(chave),
        "dur": dur,
    })

imagens = []
for arquivo in sorted(uploads_dir.glob("*.jpg")):
    chave = f"projects/{PID}/uploads/{arquivo.name}"
    imagens.append({
        "id": arquivo.stem,
        "key": chave,
        "url": storage.generate_download_url(chave),
    })

if len(fontes) < 3:
    raise SystemExit(f"Poucos clipes ({len(fontes)}). Rode download_clipes.py.")
if not imagens:
    raise SystemExit("Nenhuma imagem encontrada para os stills com motion.")

timeline = []
uso = Counter()
anterior = None
total = 0.0
for indice, bloco in enumerate(blocos):
    duracao = float(
        bloco.get("duracao_segundos") or bloco.get("duracao") or bloco.get("duration") or 0
    )
    if duracao <= 0:
        raise SystemExit(f"Bloco {indice} sem duração; rode build_video.py.")
    partes = 2 if duracao < 4.5 else 3 if duracao < 8 else 4
    pedacos = dividir(duracao, partes)
    com_imagem = indice % 7 == 2

    for j, pedaco in enumerate(pedacos):
        if com_imagem and j == 0:
            img = imagens[(indice // 7) % len(imagens)]
            item = {
                "id": f"base_{indice:02d}_{j}_{RNG.randrange(100_000_000):08x}",
                "type": "image",
                "key": img["key"],
                "url": img["url"],
                "name": f"{indice + 1:02d}.{j + 1} · still com motion",
                "duration": pedaco,
                "motion_plan": {"efeito": ["zoom_in", "pan_left", "pan_right", "tilt"][indice % 4], "intensidade": 1.0},
                "auto": True,
            }
        else:
            preferidos = []
            for tag in preferencias(indice + 1):
                match = next(
                    (f for f in fontes if f["id"] == tag or f["id"].endswith(tag)),
                    None,
                )
                if match:
                    preferidos.append(match)
            candidatos = preferidos or fontes
            candidato = candidatos[j % len(candidatos)]
            if candidato["id"] == anterior and len(candidatos) > 1:
                candidato = candidatos[(j + 1) % len(candidatos)]
            anterior = candidato["id"]
            uso[candidato["id"]] += 1
            max_start = max(0.0, candidato["dur"] - pedaco - 0.08)
            inicio = round((RNG.random() * max_start) // 0.05 * 0.05, 2)
            item = {
                "id": f"base_{indice:02d}_{j}_{RNG.randrange(100_000_000):08x}",
                "type": "video",
                "key": candidato["key"],
                "url": candidato["url"],
                "name": f"{indice + 1:02d}.{j + 1} · {candidato['id']}",
                "duration": pedaco,
                "trim_start": inicio,
                "trim_end": round(min(candidato["dur"], inicio + pedaco), 2),
                "auto": True,
            }
        timeline.append(item)
        total += float(item["duration"])

database.update_project_timeline(PID, timeline)
relatorio = {
    "segmentos": len(timeline),
    "videos": sum(1 for t in timeline if t["type"] == "video"),
    "imagens_com_motion": sum(1 for t in timeline if t["type"] == "image"),
    "duracao_total": round(total, 2),
    "duracao_narracao": round(
        sum(float(b.get("duracao_segundos") or b.get("duracao") or 0) for b in blocos), 2
    ),
    "fontes_video": len(fontes),
}
(PASTA / "state_base.json").write_text(
    json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(json.dumps(relatorio, ensure_ascii=False, indent=2), flush=True)
