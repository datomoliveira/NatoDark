"""Reconstrói a timeline-base do Flamengo: 80% vídeo, 20% imagem com motion.

Regras aplicadas:
- uma still a cada 3 blocos, intercalada entre os trechos de vídeo;
- a duração das imagens é exatamente 20% do total (por formato);
- nenhuma fonte de vídeo aparece repetida em sequência: rodízio com cooldown;
- cada aparição usa um recorte (trim) diferente do anterior;
- efeito de motion é sorteado também para os vídeos (HyperFrames anima todos).

Usado quando a edição via IA precisa ser reaplicada: evita empilhar cortes
sobre uma timeline já editada.
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

import database  # noqa: E402
import storage  # noqa: E402
from compiler import get_media_duration  # noqa: E402
from reedit_timeline import dividir  # noqa: E402
from timeline_ratio import plano_proporcao, relatorio_formatos  # noqa: E402

PASTA = Path(__file__).resolve().parent
PID = json.loads((PASTA / "state.json").read_text(encoding="utf-8"))["project_id"]
RNG = random.Random(20261128)
EFEITOS = ["zoom_in", "pan_left", "zoom_in", "pan_right", "tilt"]
COOLDOWN = 6  # quantos clipes diferentes entre duas aparições da mesma fonte

projeto = database.get_project(PID)
blocos = (projeto.get("script_json") or {}).get("blocos") or []
if len(blocos) != 45:
    raise SystemExit(f"Esperava 45 blocos no roteiro; encontrei {len(blocos)}.")

duracoes = [
    float(b.get("duracao_segundos") or b.get("duracao") or b.get("duration") or 0)
    for b in blocos
]
if any(d <= 0 for d in duracoes):
    raise SystemExit("Algum bloco não tem duração; rode build_video.py.")
total = sum(duracoes)

proporcao = plano_proporcao(total, "standard", len(blocos))
(PASTA / "proporcoes.json").write_text(
    json.dumps(relatorio_formatos(total, len(blocos)), ensure_ascii=False, indent=2),
    encoding="utf-8",
)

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

RNG.shuffle(fontes)
RNG.shuffle(imagens)

# Rodízio de fontes com cooldown e offsets diferentes a cada aparição.
ponteiro = 0
recentes: deque[str] = deque(maxlen=COOLDOWN)
uso: Counter[str] = Counter()
offsets: Counter[str] = Counter()
ponteiro_imagem = 0
contador_efeito = 0


def proxima_fonte(pedaco: float):
    global ponteiro
    for tentativa in range(len(fontes) * 2):
        candidato = fontes[(ponteiro + tentativa) % len(fontes)]
        if candidato["id"] in recentes and tentativa < len(fontes):
            continue
        if candidato["dur"] < pedaco + 0.12 and tentativa < len(fontes):
            continue
        ponteiro = (ponteiro + tentativa + 1) % len(fontes)
        recentes.append(candidato["id"])
        return candidato
    return fontes[ponteiro % len(fontes)]


def novo_efeito() -> tuple[str, float]:
    global contador_efeito
    efeito = EFEITOS[contador_efeito % len(EFEITOS)]
    contador_efeito += 1
    return efeito, round(RNG.uniform(0.85, 1.25), 2)


def novo_id(prefixo: str) -> str:
    return f"{prefixo}_{RNG.randrange(100_000_000):08x}"


timeline = []
duracao_imagens = 0.0
grupo = int(proporcao["intervalo_blocos"])

for inicio in range(0, len(blocos), grupo):
    fim = min(inicio + grupo, len(blocos))
    duras_grupo = duracoes[inicio:fim]
    dur_grupo = sum(duras_grupo)
    orcamento_imagem = round(dur_grupo * 0.20, 2)
    # A still fica no bloco mais longo do grupo: cabe sem estrangular a narração.
    anfitrião = max(range(fim - inicio), key=lambda k: duras_grupo[k])
    img_dur = min(orcamento_imagem, round(duras_grupo[anfitrião] - 0.6, 2))
    img_dur = max(0.8, img_dur)

    for k in range(fim - inicio):
        indice = inicio + k
        video_dur = round(duras_grupo[k] - (img_dur if k == anfitrião else 0), 2)

        if k == anfitrião:
            imagem = imagens[ponteiro_imagem % len(imagens)]
            ponteiro_imagem += 1
            efeito, intensidade = novo_efeito()
            timeline.append({
                "id": novo_id(f"still_{indice:02d}"),
                "type": "image",
                "key": imagem["key"],
                "url": imagem["url"],
                "name": f"{indice + 1:02d}.1 · still com motion",
                "duration": img_dur,
                "trim_start": 0.0,
                "motion_plan": {"efeito": efeito, "intensidade": round(intensidade + 0.2, 2)},
                "auto": True,
            })
            duracao_imagens += img_dur

        if video_dur <= 0:
            continue
        partes = 2 if video_dur < 4.5 else 3 if video_dur < 8 else 4
        pedacos = dividir(video_dur, partes)
        for j, pedaco in enumerate(pedacos):
            fonte = proxima_fonte(pedaco)
            uso[fonte["id"]] += 1
            max_start = max(0.0, fonte["dur"] - pedaco - 0.08)
            # 3 janelas diferentes por clipe, com jitter: nunca o mesmo quadro.
            janela = offsets[fonte["id"]] % 3
            offsets[fonte["id"]] += 1
            fracao = [0.06, 0.38, 0.68][janela]
            inicio_video = round(
                min(max_start, fracao * max_start + RNG.uniform(0, 0.06)), 2
            )
            efeito, intensidade = novo_efeito()
            timeline.append({
                "id": novo_id(f"clip_{indice:02d}_{j}"),
                "type": "video",
                "key": fonte["key"],
                "url": fonte["url"],
                "name": f"{indice + 1:02d}.{j + 1} · {fonte['id']}",
                "duration": pedaco,
                "trim_start": inicio_video,
                "trim_end": round(min(fonte["dur"], inicio_video + pedaco), 2),
                "motion_plan": {"efeito": efeito, "intensidade": intensidade},
                "auto": True,
            })

database.update_project_timeline(PID, timeline)
duracao_total = round(sum(float(t["duration"]) for t in timeline), 2)
relatorio = {
    "segmentos": len(timeline),
    "videos": sum(1 for t in timeline if t["type"] == "video"),
    "imagens_com_motion": sum(1 for t in timeline if t["type"] == "image"),
    "duracao_total": duracao_total,
    "duracao_narracao": round(total, 2),
    "segundos_imagens": round(duracao_imagens, 2),
    "percentual_imagens": round(duracao_imagens / duracao_total * 100, 1) if duracao_total else 0,
    "fontes_video": len(fontes),
    "fontes_imagem": len(imagens),
    "usos_por_fonte": dict(uso),
    "repeticoes_consecutivas": sum(
        1 for a, b in zip(timeline, timeline[1:])
        if a["type"] == b["type"] == "video" and a["key"] == b["key"]
    ),
}
(PASTA / "state_base.json").write_text(
    json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(json.dumps({
    k: relatorio[k] for k in (
        "segmentos", "videos", "imagens_com_motion", "duracao_total",
        "segundos_imagens", "percentual_imagens", "repeticoes_consecutivas",
    )
}, ensure_ascii=False, indent=2), flush=True)
