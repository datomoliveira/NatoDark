"""
Ponte IA: o backend local usa as chaves guardadas nos Secrets do Cloudflare Pages
sem nunca receber/armazenar essas chaves.

Fluxo:
  PC (ffmpeg, yt-dlp, TTS, storage)  ->  POST https://natodark.pages.dev/api/ai/text
                                     <-  JSON com a decisão textual do LLM

A Pages Function lê os Secrets e devolve só texto/JSON. O render continua 100%
local. Se o Pages estiver fora ou sem chave, o chamador usa o router local
(llm_router.py) como fallback — o vídeo nunca trava por causa da nuvem.

Variáveis de ambiente opcionais no backend local:
  NATODARK_PAGES_URL        (default https://natodark.pages.dev)
  NATODARK_PAGES_API_KEY    (só se o Pages tiver API_TOKEN configurado)
  NATODARK_USE_CLOUDFLARE_AI=0 desliga a ponte e força o router local
  NATODARK_PAGES_TIMEOUT    (default 120s)
"""
from __future__ import annotations

import json
import os
import re
import time
from typing import Any, Dict, List, Optional

import requests

PAGES_URL = os.environ.get("NATODARK_PAGES_URL", "https://natodark.pages.dev").rstrip("/")
API_KEY = os.environ.get("NATODARK_PAGES_API_KEY", "").strip()
TIMEOUT = float(os.environ.get("NATODARK_PAGES_TIMEOUT", "120"))

SYSTEM_PADRAO = "Voce responde SOMENTE com JSON valido, sem markdown e sem explicacao."


def ativo() -> bool:
    return os.environ.get("NATODARK_USE_CLOUDFLARE_AI", "1").strip().lower() not in (
        "0", "false", "no", "off",
    )


def _headers() -> Dict[str, str]:
    # Cloudflare bloqueia User-Agent de clientes Python/urllib; usar um UA comum
    # evita 403 sem mudar autenticação nem expor segredos.
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (compatible; NatoDarkStudio/1.0)",
    }
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"
    return headers


def _post(caminho: str, corpo: Dict[str, Any]) -> Dict[str, Any]:
    resposta = requests.post(
        PAGES_URL + caminho,
        json=corpo,
        headers=_headers(),
        timeout=TIMEOUT,
    )
    if resposta.status_code >= 400:
        raise RuntimeError(
            f"Pages {caminho} -> HTTP {resposta.status_code}: {resposta.text[:300]}"
        )
    dados = resposta.json()
    if isinstance(dados, dict) and dados.get("erro"):
        raise RuntimeError(f"Pages {caminho}: {dados['erro']}")
    return dados


def texto(
    prompt: str,
    *,
    system: str = SYSTEM_PADRAO,
    provider: str = "auto",
    modelo: Optional[str] = None,
    temperatura: float = 0.4,
    max_tokens: int = 4096,
) -> Dict[str, Any]:
    """Decisão textual genérica usando os Secrets do Pages."""
    corpo: Dict[str, Any] = {
        "prompt": prompt,
        "system": system,
        "provider": provider,
        "temperatura": temperatura,
        "max_tokens": max_tokens,
        "fallback": True,
    }
    if modelo:
        corpo["model"] = modelo
    return _post("/api/ai/text", corpo)


def gerar_roteiro(
    tema: str,
    *,
    publico: str,
    duracao_segundos: float,
    formato: str,
    tom: str,
    provider: str = "auto",
) -> Dict[str, Any]:
    """Roteiro estruturado, com a mesma saída do gerador local."""
    return _post("/api/scripts/generate", {
        "tema": tema,
        "publico": publico,
        "duracao_segundos": duracao_segundos,
        "formato": formato,
        "tom": tom,
        "provider": provider,
        "fallback": True,
    })


def extrair_json(bruto: str) -> Dict[str, Any]:
    dados = bruto.strip()
    dados = re.sub(r"^```(?:json)?\s*", "", dados, flags=re.IGNORECASE)
    dados = re.sub(r"\s*```$", "", dados)
    inicio, fim = dados.find("{"), dados.rfind("}")
    if inicio < 0 or fim <= inicio:
        raise ValueError("O modelo não devolveu JSON.")
    return json.loads(dados[inicio : fim + 1])


def planejar_queries(blocos: List[Dict[str, Any]], tema: str) -> Optional[List[Dict[str, str]]]:
    """
    Usa os Secrets do Pages para escolher, bloco a bloco, o que filmar/fotografar.
    Devolve o formato esperado por media_scout._queries_com_llm.
    """
    if not ativo():
        return None

    resumo = [
        {
            "i": i,
            "tipo": b.get("tipo", ""),
            "fala": b.get("fala", ""),
            "visual": b.get("sugestao_visual", ""),
        }
        for i, b in enumerate(blocos)
    ]
    prompt = (
        "Voce prepara a busca de metragem para um video de YouTube. "
        "Para CADA bloco abaixo, devolva uma query curta em INGLES para stock video "
        "e outra para stock photo. Use termos visuais concretos (lugares, objetos, "
        "emocoes, acoes), nao traducao literal. Evite marcas e nomes de pessoas.\n\n"
        f"Tema: {tema}\nBlocos: {json.dumps(resumo, ensure_ascii=False)}\n\n"
        'Responda JSON: {"queries":[{"query_video":"...","query_image":"...","tipo":"video|image"}]}'
    )
    resposta = texto(prompt, system=SYSTEM_PADRAO, temperatura=0.4, max_tokens=2048)
    dados = extrair_json(resposta["texto"])
    itens = dados.get("queries") or []
    if len(itens) != len(blocos):
        return None

    saida = []
    for item in itens:
        tipo = str(item.get("tipo", "video")).lower()
        saida.append({
            "query_video": str(item.get("query_video", "")).strip(),
            "query_image": str(item.get("query_image", "")).strip(),
            "tipo": "image" if tipo == "image" else "video",
        })
    return saida


def plano_de_edicao(
    tema: str,
    *,
    publico: str,
    duracao_segundos: float,
    formato: str = "standard",
    tom: str = "dark, dramático e direto",
) -> Dict[str, Any]:
    """
    Roteiro + decisão de mídia + ritmo de corte, tudo decidido na Cloudflare
    e pronto para o montador local transformar em timeline/ffmpeg.
    """
    if not ativo():
        raise RuntimeError("Ponte Cloudflare desligada (NATODARK_USE_CLOUDFLARE_AI=0).")

    inicio = time.monotonic()
    roteiro = gerar_roteiro(
        tema,
        publico=publico,
        duracao_segundos=duracao_segundos,
        formato=formato,
        tom=tom,
    )
    blocos = roteiro.get("blocos") or []
    queries = planejar_queries(blocos, tema) or []

    plano_blocos = []
    for i, bloco in enumerate(blocos):
        item = dict(bloco)
        if i < len(queries):
            # Mantem o papel narrativo (hook/giro/cliffhanger) e registra a
            # decisao de midia sem sobrescrever o campo "tipo" do roteiro.
            item["tipo_bloco"] = item.get("tipo", "")
            midia = dict(queries[i])
            item["midia_tipo"] = midia.pop("tipo", "video")
            item.update(midia)
        plano_blocos.append(item)

    total = sum(float(b.get("duracao_segundos") or 0) for b in plano_blocos)
    return {
        "origem": "cloudflare-pages-secrets",
        "titulo": roteiro.get("titulo", ""),
        "thumbnail_text": roteiro.get("thumbnail_text", ""),
        "provedor": roteiro.get("modo", ""),
        "modelo": roteiro.get("modelo", ""),
        "formato": formato,
        "duracao_total_segundos": round(total, 2),
        "cortes": len(plano_blocos),
        "blocos": plano_blocos,
        "tempo_decisao_segundos": round(time.monotonic() - inicio, 2),
        "observacao": "Texto e queries vem dos Secrets do Pages; midia e render ficam no PC.",
    }


def salvar_plano_no_projeto(project_id: str, plano: Dict[str, Any]) -> Dict[str, Any]:
    """Grava o plano como roteiro do projeto, mantendo legendas desligadas."""
    from database import get_project, update_project_script, update_project_script_json

    projeto = get_project(project_id)
    if not projeto:
        raise ValueError("Projeto não encontrado.")

    blocos = plano.get("blocos") or []
    texto_roteiro = "\n".join(str(b.get("fala", "")) for b in blocos if b.get("fala"))
    sec = round(float(plano.get("duracao_total_segundos") or 0) / max(len(blocos), 1), 2)
    estilo = dict(projeto.get("subtitle_style") or {})
    estilo["sec_per_block"] = sec

    update_project_script(
        project_id,
        texto_roteiro,
        projeto.get("subtitle_mode") or "none",
        estilo,
    )
    update_project_script_json(project_id, {
        "titulo": plano.get("titulo", ""),
        "thumbnail_text": plano.get("thumbnail_text", ""),
        "formato": plano.get("formato", "standard"),
        "duracao_estimada_segundos": plano.get("duracao_total_segundos", 0),
        "sec_per_block": sec,
        "blocos": blocos,
        "origem": plano.get("origem", ""),
        "provedor": plano.get("provedor", ""),
    })
    return {
        "status": "sucesso",
        "blocos": len(blocos),
        "duracao_segundos": plano.get("duracao_total_segundos", 0),
        "provedor": plano.get("provedor", ""),
    }
