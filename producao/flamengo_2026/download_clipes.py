"""Baixa trechos curtos de lances do Flamengo para a reedição.

Usa yt-dlp local (sem API key) e grava créditos no manifest. Cada trecho
vira matéria-prima para vários cortes na timeline final.
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

import youtube_clips as yc  # noqa: E402

SAIDA = Path(__file__).resolve().parent / "clipes"
SAIDA.mkdir(parents=True, exist_ok=True)

# (id, url, inicio, duracao) — trechos de lances, gols, título e dribles.
TRECHOS = [
    ("lino_gol", "https://www.youtube.com/watch?v=7HL6XtQKrQo", 0, 24),
    ("lino_globo", "https://www.youtube.com/watch?v=9rW_SfVyYfw", 55, 20),
    ("lino_ge", "https://www.youtube.com/watch?v=E2Ng9sKX60M", 70, 20),
    ("melhores_01", "https://www.youtube.com/watch?v=nnXrY4FzQxY", 0, 22),
    ("melhores_02", "https://www.youtube.com/watch?v=nnXrY4FzQxY", 180, 22),
    ("melhores_03", "https://www.youtube.com/watch?v=nnXrY4FzQxY", 340, 22),
    ("melhores_04", "https://www.youtube.com/watch?v=i9m0Ix-iqE4", 90, 22),
    ("melhores_05", "https://www.youtube.com/watch?v=i9m0Ix-iqE4", 300, 22),
    ("melhores_06", "https://www.youtube.com/watch?v=AzQO3aKaQMY", 60, 22),
    ("titulo_01", "https://www.youtube.com/watch?v=c-cLZVseSm0", 120, 22),
    ("titulo_02", "https://www.youtube.com/watch?v=c-cLZVseSm0", 400, 22),
    ("arrascaeta_01", "https://www.youtube.com/watch?v=UKj6oqoKtFc", 60, 22),
    ("arrascaeta_02", "https://www.youtube.com/watch?v=ElGHf5lwmuI", 240, 22),
    ("fla_jogada", "https://www.youtube.com/watch?v=Vrk4K9a3HVc", 80, 22),
    ("comemoracao", "https://www.youtube.com/watch?v=BAZ3mPjA-nE", 0, 22),
]


def baixar(item):
    ident, url, inicio, duracao = item
    destino = SAIDA / f"{ident}.mp4"
    if destino.exists() and destino.stat().st_size > 100_000:
        return ident, "existente", destino
    meta = yc.baixar_clipe(
        url, str(destino), inicio=inicio, duracao=duracao, altura_max=480
    )
    meta.update({"id": ident, "inicio": inicio, "duracao_pedida": duracao})
    (SAIDA / f"{ident}.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return ident, "baixado", destino


def main():
    manifest = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futuros = {pool.submit(baixar, t): t[0] for t in TRECHOS}
        for futuro in as_completed(futuros):
            ident, estado, destino = futuro.result()
            meta_path = SAIDA / f"{ident}.json"
            meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
            manifest.append({
                "id": ident,
                "arquivo": str(destino),
                "estado": estado,
                **meta,
            })
            print(f"[{estado}] {ident} -> {destino.name}", flush=True)
    (SAIDA / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"TRECHOS: {len(manifest)}", flush=True)


if __name__ == "__main__":
    main()
