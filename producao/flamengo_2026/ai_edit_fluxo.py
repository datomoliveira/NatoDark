"""Fluxo final: IAs dos Secrets decidem a edição; PC renderiza com HyperFrames.

1. sobe os trechos de lances baixados e cria uma timeline-base;
2. três agentes na Cloudflare (revisão, títulos e hype) decidem cortes/clipes/efeitos;
3. o backend local aplica o plano;
4. compile com HyperFrames (fallback automático para ffmpeg);
5. copia e valida o MP4 final.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

import cloudflare_bridge  # noqa: E402
import database  # noqa: E402
from compiler import compile_project_pipeline, get_compile_logs  # noqa: E402
from storage import LOCAL_STORAGE_DIR  # noqa: E402

PASTA = Path(__file__).resolve().parent
STATE = json.loads((PASTA / "state.json").read_text(encoding="utf-8"))
PID = STATE["project_id"]


def base_timeline():
    print("[1/4] Timeline-base com os trechos de lances...", flush=True)
    subprocess.run(
        [sys.executable, str(PASTA / "reedit_timeline.py")],
        cwd=str(ROOT), check=True,
    )


def editar_com_ia():
    print("[2/4] IAs dos Secrets decidindo cortes, clipes e efeitos...", flush=True)
    projeto = database.get_project(PID)
    roteiro = projeto.get("script_json") or {}
    fontes = cloudflare_bridge.fontes_do_projeto(PID)
    print(f"  fontes de vídeo: {len(fontes)}", flush=True)
    blocos = [
        {
            "tipo": b.get("tipo", "video"),
            "fala": b.get("fala", ""),
            "duracao": b.get("duracao_segundos") or b.get("duracao") or b.get("duration") or 3,
        }
        for b in (roteiro.get("blocos") or [])
    ] or [
        {
            "tipo": t.get("type", "video"),
            "fala": t.get("name", ""),
            "duracao": t.get("duration", 3),
        }
        for t in (projeto.get("timeline") or [])
    ]
    plano = cloudflare_bridge.gerar_plano_edicao(
        roteiro.get("titulo") or STATE["titulo"],
        blocos,
        fontes,
        titulo_atual=roteiro.get("titulo") or STATE["titulo"],
        thumbnail_atual=roteiro.get("thumbnail_text") or STATE["thumbnail_text"],
        motor="hyperframes",
    )
    (PASTA / "plano_ia.json").write_text(
        json.dumps(plano, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        "  agentes: "
        + ", ".join(f"{a['servico']}={a['provedor']}" for a in plano["agentes"]),
        flush=True,
    )
    print(f"  segmentos decididos: {plano['segmentos_previstos']}", flush=True)

    aplicado = cloudflare_bridge.aplicar_plano_no_projeto(PID, plano)
    print(f"  timeline aplicada: {json.dumps(aplicado, ensure_ascii=False)}", flush=True)
    return aplicado


def renderizar():
    print("[3/4] Renderizando com HyperFrames...", flush=True)
    threading.Thread(
        target=compile_project_pipeline,
        args=(PID, "hyperframes"),
        daemon=True,
    ).start()
    for _ in range(240):
        time.sleep(10)
        status = (database.get_project(PID) or {}).get("status")
        print(f"  status: {status}", flush=True)
        if status in ("pronto", "erro"):
            break
    logs = get_compile_logs(PID)
    (PASTA / "render_ia.log").write_text(logs, encoding="utf-8")
    usou_hf = "HyperFrames concluiu" in logs
    print(f"  HyperFrames concluiu: {usou_hf}", flush=True)
    for linha in logs.splitlines():
        if "HyperFrames" in linha or "erro" in linha.lower():
            print("  " + linha[-220:], flush=True)
    if status != "pronto":
        raise RuntimeError(f"Compile terminou com {status}. Veja render_ia.log.")


def finalizar():
    print("[4/4] Copiando e validando...", flush=True)
    origem = Path(LOCAL_STORAGE_DIR) / "projects" / PID / "output" / "final.mp4"
    destino = PASTA / "video_final_ia.mp4"
    shutil.copy2(origem, destino)
    subprocess.run(
        [sys.executable, "/tmp/opencode/validar_video.py", str(destino)],
        check=True,
    )
    print(f"FINAL: {destino}", flush=True)


if __name__ == "__main__":
    base_timeline()
    editar_com_ia()
    renderizar()
    finalizar()
