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
    # Alguns modelos respondem com uma frase antes/depois do JSON, ou com mais
    # de um objeto. raw_decode pega o primeiro bloco válido sem engasgar.
    decodificador = json.JSONDecoder()
    for match in re.finditer(r"[\[{]", dados):
        try:
            objeto, _ = decodificador.raw_decode(dados[match.start():])
        except json.JSONDecodeError:
            continue
        if isinstance(objeto, dict):
            return objeto
    raise ValueError("O modelo não devolveu JSON.")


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


# ---------------------------------------------------------------------------
# Direção de edição: as IAs dos Secrets decidem COMO cortar; o PC executa.
# ---------------------------------------------------------------------------

AGENTES = {
    "roteiro": "Dr. Gancho da Silva Corte Seco",
    "titulos": "Capitao Clickbait Pereira",
    "hype": "Dona Curiosidade AlmeidaTrend",
    "legendas": "Zé Legendinha Santos",
    "revisao": "Prof. Pattern Interrupt Gomes",
    "reserva": "Tio fallback Ribeiro",
}


def fontes_do_projeto(project_id: str) -> List[Dict[str, Any]]:
    """Clipes de vídeo já presentes no projeto (timeline + storage local)."""
    from database import get_project
    from storage import LOCAL_STORAGE_DIR, generate_download_url
    from compiler import get_media_duration

    projeto = get_project(project_id)
    if not projeto:
        raise ValueError("Projeto não encontrado.")

    vistos = set()
    fontes: List[Dict[str, Any]] = []

    def adicionar(key: str, descricao: str) -> None:
        if not key or key in vistos or not key.lower().endswith(
            (".mp4", ".mov", ".webm", ".mkv")
        ):
            return
        local = os.path.join(LOCAL_STORAGE_DIR, key)
        if not os.path.isfile(local):
            return
        dur = float(get_media_duration(local) or 0)
        if dur < 0.8:
            return
        vistos.add(key)
        fontes.append({
            "id": os.path.splitext(os.path.basename(key))[0],
            "key": key,
            "url": generate_download_url(key),
            "dur": round(dur, 2),
            "descricao": descricao,
        })

    for item in projeto.get("timeline") or []:
        if item.get("type") == "video" and item.get("key"):
            adicionar(str(item["key"]), str(item.get("name") or ""))

    media_dir = os.path.join(LOCAL_STORAGE_DIR, "projects", project_id, "media")
    if os.path.isdir(media_dir):
        for nome in sorted(os.listdir(media_dir)):
            if nome.lower().endswith((".mp4", ".mov", ".webm", ".mkv")):
                adicionar(
                    f"projects/{project_id}/media/{nome}",
                    nome,
                )
    return fontes


def _chamar_agente(servico: str, prompt: str, max_tokens: int = 3072):
    resposta = texto(
        prompt,
        system=(
            f"Você é {AGENTES.get(servico, AGENTES['reserva'])}, consultor de edição "
            "de um estúdio de vídeos dark para YouTube. Responda SOMENTE com JSON "
            "válido, sem markdown e sem explicação fora do JSON."
        ),
        temperatura=0.6 if servico == "hype" else 0.35,
        max_tokens=max_tokens,
    )
    return extrair_json(resposta["texto"]), resposta


def _dividir(duracao: float, partes: int) -> List[float]:
    partes = max(1, min(6, int(partes)))
    base = round(float(duracao) / partes, 2)
    vals = [base] * (partes - 1)
    vals.append(round(float(duracao) - sum(vals), 2))
    return [v for v in vals if v >= 0.3]


def gerar_plano_edicao(
    tema: str,
    blocos: List[Dict[str, Any]],
    fontes: List[Dict[str, Any]],
    *,
    titulo_atual: str = "",
    thumbnail_atual: str = "",
    motor: str = "hyperframes",
) -> Dict[str, Any]:
    """Três agentes da Cloudflare decidem ritmo, títulos e ganchos.

    O resultado é um plano de edição (cortes por bloco, fonte, efeito e
    intensidade) que o backend local converte em timeline e renderiza.
    """
    if not ativo():
        raise RuntimeError("Ponte Cloudflare desligada (NATODARK_USE_CLOUDFLARE_AI=0).")
    if not fontes:
        raise ValueError("Nenhum clipe disponível no projeto para a IA editar.")

    resumo_blocos = [
        {
            "i": i,
            "tipo": b.get("tipo") or b.get("name") or "",
            "fala": str(b.get("fala") or "")[:220],
            "duracao": float(
                b.get("duracao_segundos") or b.get("duracao") or b.get("duration") or 0
            ),
        }
        for i, b in enumerate(blocos)
    ]
    resumo_fontes = [
        {
            "id": f["id"],
            "dur": f.get("dur", 0),
            "descricao": str(f.get("descricao") or "")[:90],
        }
        for f in fontes
    ]

    prompt_revisao = (
        "Você é o diretor de edição. Escolha, para CADA bloco, quantos cortes "
        "fazer e qual clipe usar. Priorize lances de futebol reais quando o texto "
        "fala de gol, jogada, estádio ou campeão. Use 2 a 4 cortes por bloco; "
        "blocos de cliffhanger/hook merecem mais cortes. "
        "'inicio' é uma fração de 0 a 0.8 dentro do clipe. "
        "'efeito' é um de: zoom_in, pan_left, pan_right, tilt, none. "
        "'intensidade' vai de 0.7 a 1.4.\n\n"
        f"Tema: {tema}\nFontes: {json.dumps(resumo_fontes, ensure_ascii=False)}\n"
        f"Blocos: {json.dumps(resumo_blocos, ensure_ascii=False)}\n\n"
        'JSON: {"ritmo":"...","cortes":[{"i":0,"cortes":3,"fonte":"id",'
        '"inicio":0.2,"efeito":"zoom_in","intensidade":1.1}]}'
    )

    try:
        dados_rev, resp_rev = _chamar_agente("revisao", prompt_revisao)
    except Exception:
        dados_rev, resp_rev = {}, {}

    try:
        dados_tit, resp_tit = _chamar_agente(
            "titulos",
            f"Crie o título e o texto da thumbnail para: {tema}. "
            f"Título atual: {titulo_atual or '—'}. "
            "Use hype chamativo e provocativo: 'erro', 'gafe', 'segredo', "
            "'ninguém quer que você veja ISSO' são bem-vindos. "
            "NUNCA use 'roubo', 'fraude', 'conspiração' nem invente fato: "
            "o vídeo é jornalístico/esportivo e o título precisa ser verdadeiro. "
            "NUNCA cite marca, estúdio ou nome de canal (ex.: 'NatoDark') no título "
            "nem na thumbnail: a entrega é apenas o conteúdo do vídeo. "
            'JSON: {"titulo":"...","thumbnail_text":"..."}',
            max_tokens=512,
        )
    except Exception:
        dados_tit, resp_tit = {}, {}

    try:
        dados_hype, resp_hype = _chamar_agente(
            "hype",
            "Escolha o lance mais impactante para os 3 primeiros e os 2 últimos "
            "blocos. Use apenas IDs de fontes da lista.\n"
            f"Fontes: {json.dumps(resumo_fontes, ensure_ascii=False)}\n"
            'JSON: {"destaques":[{"i":0,"fonte":"id","efeito":"zoom_in"}]}',
            max_tokens=1024,
        )
    except Exception:
        dados_hype, resp_hype = {}, {}

    por_id = {str(f["id"]): f for f in fontes}
    ids = list(por_id.keys())
    cortes_ia = dados_rev.get("cortes") or []
    cortes = []
    for i, bloco in enumerate(resumo_blocos):
        cfg = next(
            (c for c in cortes_ia if int(c.get("i", -1)) == i),
            {},
        ) if isinstance(cortes_ia, list) else {}
        if not isinstance(cfg, dict):
            cfg = {}
        dur = float(bloco.get("duracao") or 0)
        n = int(cfg.get("cortes") or (2 if dur < 4.5 else 3 if dur < 8 else 4))
        n = max(2, min(4, n))
        fid = str(cfg.get("fonte") or "")
        if fid not in por_id:
            fid = ids[(i + len(cortes)) % len(ids)]
        inicio = max(0.0, min(0.8, float(cfg.get("inicio") or 0.1)))
        efeito = str(cfg.get("efeito") or ["zoom_in", "pan_left", "pan_right", "tilt"][i % 4])
        intensidade = max(0.7, min(1.4, float(cfg.get("intensidade") or 1.0)))
        cortes.append({
            "i": i,
            "cortes": n,
            "fonte": fid,
            "inicio": round(inicio, 2),
            "efeito": efeito,
            "intensidade": round(intensidade, 2),
        })

    for destaque in (dados_hype.get("destaques") or []):
        if not isinstance(destaque, dict):
            continue
        try:
            i = int(destaque.get("i", -1))
        except (TypeError, ValueError):
            continue
        if i < 0 or i >= len(cortes) or not (i < 3 or i >= len(cortes) - 2):
            continue
        fid = str(destaque.get("fonte") or "")
        if fid in por_id:
            cortes[i]["fonte"] = fid
        if destaque.get("efeito"):
            cortes[i]["efeito"] = str(destaque["efeito"])

    def agente_info(servico: str, resp: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "servico": servico,
            "agente": AGENTES[servico],
            "provedor": resp.get("provedor", ""),
            "modelo": resp.get("modelo", ""),
        }

    def sem_marca(texto: str) -> str:
        # A fábrica não é a marca do canal: nunca vaza na entrega.
        return re.sub(r"\b(nato\s*-?\s*dark)\b", "", str(texto or ""), flags=re.IGNORECASE).strip()

    return {
        "origem": "cloudflare-pages-secrets",
        "titulo": sem_marca(dados_tit.get("titulo") or titulo_atual or ""),
        "thumbnail_text": sem_marca(dados_tit.get("thumbnail_text") or thumbnail_atual or ""),
        "motor": motor,
        "ritmo": str(dados_rev.get("ritmo") or "cortes rápidos, sem legendas"),
        "agentes": [
            agente_info("revisao", resp_rev),
            agente_info("titulos", resp_tit),
            agente_info("hype", resp_hype),
        ],
        "cortes": cortes,
        "fontes": fontes,
        "segmentos_previstos": sum(c["cortes"] for c in cortes),
        "observacao": (
            "A IA decidiu cortes, clipes e efeitos na Cloudflare; o PC monta a "
            "timeline e renderiza com HyperFrames (fallback ffmpeg)."
        ),
    }


def aplicar_plano_no_projeto(project_id: str, plano: Dict[str, Any]) -> Dict[str, Any]:
    """Aplica a decisão da IA sem quebrar a proporção 80/20 nem repetir clipes.

    A timeline-base já vem com 80% de vídeo e 20% de imagens. A IA escolhe a
    fonte e o motion de cada trecho; não criamos novos pedaços (isso era o que
    empilhava cortes e duplicava o mesmo lance).
    """
    import uuid
    from collections import Counter, deque

    from database import get_project, update_project_timeline, update_project_script_json
    from storage import generate_download_url

    projeto = get_project(project_id)
    if not projeto:
        raise ValueError("Projeto não encontrado.")
    base = projeto.get("timeline") or []
    if not base:
        raise ValueError("Projeto sem timeline; gere a mídia antes de editar.")

    por_id = {str(f.get("id")): f for f in (plano.get("fontes") or [])}
    fontes = [f for f in por_id.values() if f.get("key")]
    fontes.sort(key=lambda f: str(f.get("id")))
    if not fontes:
        # Fallback: usa as próprias chaves da timeline-base.
        vistos = set()
        for bloco in base:
            if bloco.get("type") == "video" and bloco.get("key") and bloco["key"] not in vistos:
                vistos.add(bloco["key"])
                fontes.append({
                    "id": str(bloco.get("key")).split("/")[-1].rsplit(".", 1)[0],
                    "key": bloco["key"],
                    "url": bloco.get("url") or generate_download_url(str(bloco["key"])),
                    "dur": float(bloco.get("trim_end") or bloco.get("duration") or 4),
                })
        fontes.sort(key=lambda f: str(f.get("id")))
    if not fontes:
        raise ValueError("Nenhuma fonte de vídeo disponível para editar.")

    cortes = plano.get("cortes") or []
    ponteiro = 0
    recentes: deque[str] = deque(maxlen=6)
    uso: Counter[str] = Counter()
    offsets: Counter[str] = Counter()
    nova: List[Dict[str, Any]] = []
    total = 0.0
    janelas = (0.06, 0.38, 0.68)

    for i, bloco in enumerate(base):
        dur = round(float(bloco.get("duration") or 0), 2)
        if dur <= 0:
            continue
        cfg = cortes[i % len(cortes)] if cortes and isinstance(cortes[i % len(cortes)], dict) else {}
        efeito = str(cfg.get("efeito") or "zoom_in")
        try:
            intensidade = max(0.7, min(1.4, float(cfg.get("intensidade") or 1.0)))
        except (TypeError, ValueError):
            intensidade = 1.0

        # Imagens continuam imagens: é isso que garante os 20% de stills motion.
        if bloco.get("type") == "image":
            if not bloco.get("key"):
                continue
            item = dict(bloco)
            item["duration"] = dur
            item["trim_start"] = 0.0
            item["motion_plan"] = {
                "efeito": efeito,
                "intensidade": round(min(1.5, intensidade + 0.2), 2),
            }
            item["ia"] = {
                "agente": AGENTES["revisao"],
                "efeito": efeito,
                "fonte": "imagem",
            }
            item["auto"] = True
            nova.append(item)
            total += dur
            continue

        preferido = por_id.get(str(cfg.get("fonte") or ""))
        if preferido and not preferido.get("key"):
            preferido = None
        candidato = None
        if (
            preferido
            and str(preferido.get("id")) not in recentes
            and float(preferido.get("dur") or 0) >= dur + 0.1
        ):
            candidato = preferido
            ponteiro = (ponteiro + 1) % len(fontes)
        else:
            for tentativa in range(len(fontes) * 2):
                cand = fontes[(ponteiro + tentativa) % len(fontes)]
                if str(cand.get("id")) in recentes and tentativa < len(fontes):
                    continue
                if float(cand.get("dur") or 0) < dur + 0.1 and tentativa < len(fontes):
                    continue
                ponteiro = (ponteiro + tentativa + 1) % len(fontes)
                candidato = cand
                break
            if candidato is None:
                candidato = fontes[ponteiro % len(fontes)]
                ponteiro = (ponteiro + 1) % len(fontes)

        recentes.append(str(candidato.get("id")))
        uso[str(candidato.get("id"))] += 1
        fdur = float(candidato.get("dur") or 0)
        max_start = max(0.0, fdur - dur - 0.05)
        janela = offsets[str(candidato.get("id"))] % 3
        offsets[str(candidato.get("id"))] += 1
        if candidato is preferido:
            try:
                fracao = max(0.0, min(0.8, float(cfg.get("inicio") or 0.1)))
            except (TypeError, ValueError):
                fracao = janelas[janela]
        else:
            fracao = janelas[janela]
        inicio = round(min(max_start, fracao * max_start), 2)
        key = str(candidato["key"])
        nova.append({
            "id": f"ia_{uuid.uuid4().hex[:10]}",
            "name": f"{i + 1:02d} · IA · {candidato.get('id')}",
            "type": "video",
            "key": key,
            "url": candidato.get("url") or generate_download_url(key),
            "duration": dur,
            "trim_start": inicio,
            "trim_end": round(min(fdur, inicio + dur), 2),
            "motion_plan": {"efeito": efeito, "intensidade": intensidade},
            "ia": {
                "agente": AGENTES["revisao"],
                "efeito": efeito,
                "intensidade": intensidade,
                "fonte": str(candidato.get("id")),
            },
            "auto": True,
        })
        total += dur

    update_project_timeline(project_id, nova)

    roteiro = dict(projeto.get("script_json") or {})
    roteiro.update({
        "titulo": plano.get("titulo") or roteiro.get("titulo", ""),
        "thumbnail_text": plano.get("thumbnail_text") or roteiro.get("thumbnail_text", ""),
        "motor": plano.get("motor", "hyperframes"),
        "subtitle_mode": "none",
        "ia_edicao": {
            "origem": plano.get("origem", ""),
            "agentes": plano.get("agentes", []),
            "ritmo": plano.get("ritmo", ""),
            "segmentos": len(nova),
            "videos": sum(1 for t in nova if t["type"] == "video"),
            "imagens_com_motion": sum(1 for t in nova if t["type"] == "image"),
            "segundos_imagens": round(
                sum(float(t.get("duration") or 0) for t in nova if t["type"] == "image"), 2
            ),
            "percentual_imagens": round(
                sum(float(t.get("duration") or 0) for t in nova if t["type"] == "image") / total * 100, 1
            ) if total else 0,
            "duracao_total": round(total, 2),
            "repeticoes_consecutivas": sum(
                1 for a, b in zip(nova, nova[1:])
                if a["type"] == b["type"] == "video" and a["key"] == b["key"]
            ),
        },
    })
    update_project_script_json(project_id, roteiro)

    video_count = sum(1 for t in nova if t["type"] == "video")
    image_count = len(nova) - video_count
    segundos_imagens = sum(
        float(t.get("duration") or 0) for t in nova if t["type"] == "image"
    )
    return {
        "status": "sucesso",
        "segmentos": len(nova),
        "videos": video_count,
        "imagens_com_motion": image_count,
        "segundos_imagens": round(segundos_imagens, 2),
        "percentual_imagens": round(segundos_imagens / total * 100, 1) if total else 0,
        "duracao_total": round(total, 2),
        "motor": plano.get("motor", "hyperframes"),
    }
