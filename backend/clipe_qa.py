"""QA visual dos clipes: detecta texto/marcas de canal e janelas limpas.

Roda local, sem API: amostra quadros com ffmpeg e OCR com RapidOCR
(onnxruntime). Serve para escolher só trechos de lance sem logotipo de canal
nem legenda de outros vídeos.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
FFMPEG = (
    ROOT
    / "backend/.venv/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
)
sys.path.insert(0, str(ROOT / "backend"))
from compiler import get_media_duration  # noqa: E402

MARCAS = (
    "globo", "ge ", "ge.", "g1", "uol", "esporte", "flamengo tv", "spor",
    "premire", "record", "band", "sbt", "yt", "youtube", "tv ", "canal",
    "legendas", "closed caption", "cc", "hd", "ao vivo",
)


def _frame(video: Path, segundo: float, destino: Path) -> bool:
    proc = subprocess.run(
        [
            str(FFMPEG), "-hide_banner", "-loglevel", "error", "-y",
            "-ss", f"{segundo:.2f}", "-i", str(video),
            "-frames:v", "1", "-vf", "scale=960:-1", str(destino),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return proc.returncode == 0 and destino.exists()


def analisar(video: Path, passo: float = 1.5) -> Dict[str, Any]:
    from rapidocr_onnxruntime import RapidOCR

    ocr = RapidOCR()
    dur = float(get_media_duration(str(video)) or 0)
    amostras: List[Dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="clipe_qa_") as tmp:
        imagem = Path(tmp) / "frame.png"
        t = 0.5
        while t < max(0.5, dur - 0.3):
            if not _frame(video, t, imagem):
                break
            resultado, _ = ocr(str(imagem))
            from PIL import Image
            with Image.open(imagem) as img:
                largura_img, altura_img = img.size
            textos: List[Dict[str, Any]] = []
            for item in resultado or []:
                try:
                    caixa, texto, confianca = item[0], item[1], float(item[2])
                except (TypeError, ValueError, IndexError):
                    continue
                if confianca < 0.55:
                    continue
                # Letra isolada na borda costuma ser ruído de OCR em camisa/
                # arquibancada, não marca de canal nem legenda.
                if len(str(texto).strip()) < 2:
                    continue
                ys = [float(p[1]) for p in caixa]
                xs = [float(p[0]) for p in caixa]
                y0 = min(ys) / max(1, altura_img)
                y1 = max(ys) / max(1, altura_img)
                x0 = min(xs) / max(1, largura_img)
                x1 = max(xs) / max(1, largura_img)
                regiao = (
                    "topo" if y1 < 0.22 else
                    "rodape" if y0 > 0.74 else
                    "lateral" if x0 < 0.06 or x1 > 0.94 else
                    "centro"
                )
                textos.append({
                    "texto": str(texto).strip(),
                    "regiao": regiao,
                    "confianca": round(confianca, 2),
                })
            perigo = [
                t for t in textos if t["regiao"] in ("topo", "rodape", "lateral")
            ]
            marcas = sorted({
                t["texto"] for t in textos
                if any(m in t["texto"].lower() for m in MARCAS)
            })
            amostras.append({
                "segundo": round(t, 2),
                "textos": textos,
                "perigo": perigo,
                "marcas": marcas,
            })
            t += passo

    # Uma janela é limpa quando nenhuma amostra viu texto nas bordas.
    janelas: List[Dict[str, float]] = []
    inicio = None
    for a in amostras:
        if not a["perigo"] and not a["marcas"]:
            if inicio is None:
                inicio = a["segundo"]
        elif inicio is not None:
            if a["segundo"] - inicio >= 1.4:
                janelas.append({"inicio": inicio, "fim": round(a["segundo"] - passo, 2)})
            inicio = None
    if inicio is not None and amostras:
        if amostras[-1]["segundo"] - inicio >= 1.4:
            janelas.append({"inicio": inicio, "fim": amostras[-1]["segundo"]})

    marcas_todas = sorted({m for a in amostras for m in a["marcas"]})
    return {
        "arquivo": str(video),
        "duracao": round(dur, 2),
        "amostras": len(amostras),
        "marcas_detectadas": marcas_todas,
        "segundos_com_texto_borda": sum(1 for a in amostras if a["perigo"]),
        "janelas_limpas": janelas,
        "cobertura_limpa": round(
            sum(max(0.0, j["fim"] - j["inicio"]) for j in janelas) / dur * 100, 1
        ) if dur else 0,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("pasta", help="Pasta com os .mp4 para auditar")
    ap.add_argument("--saida", default="producao/flamengo_2026/qa_clipes.json")
    ap.add_argument("--passo", type=float, default=1.5)
    args = ap.parse_args()

    pasta = Path(args.pasta)
    arquivos = sorted(pasta.glob("*.mp4"))
    if not arquivos:
        raise SystemExit(f"Nenhum mp4 em {pasta}")
    relatorio = [analisar(a, args.passo) for a in arquivos]
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(
        json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    for r in relatorio:
        print(
            f"{Path(r['arquivo']).name:24s} limpo={r['cobertura_limpa']:5.1f}% "
            f"janelas={len(r['janelas_limpas']):2d} marcas={r['marcas_detectadas'][:4]}",
            flush=True,
        )
    print(f"RELATORIO {saida}", flush=True)


if __name__ == "__main__":
    main()
