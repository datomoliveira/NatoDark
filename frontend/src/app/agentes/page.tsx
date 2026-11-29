"use client";

import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import {
  AudioLines,
  CheckCircle2,
  Download,
  FileText,
  Mic,
  Pause,
  PenLine,
  Play,
  Search,
  Scissors,
} from "lucide-react";
import styles from "./agentes.module.css";

type Tool =
  | "script"
  | "title"
  | "download"
  | "inspect"
  | "sync"
  | "cut"
  | "voice"
  | "render";

type Stage = {
  id: string;
  shop: string;
  agent: string;
  role: string;
  task: string;
  output: string;
  tool: Tool;
  color: string;
  detail: [string, string][];
  message: string;
};

const STAGES: Stage[] = [
  {
    id: "roteiro",
    shop: "Roteiro",
    agent: "Dr. Gancho da Silva Corte Seco",
    role: "Arquiteto de retenção",
    task: "Escreve o hook, espalha curiosidade e planta o cliffhanger.",
    output: "45 blocos · 300,21s",
    tool: "script",
    color: "#ff4d3f",
    detail: [
      ["Modelo", "gemini-3.5-flash-lite"],
      ["Origem", "Cloudflare Secrets"],
      ["Entrega", "script_json"],
    ],
    message: "roteiro travado: 45 blocos com gancho e loop",
  },
  {
    id: "hype",
    shop: "Hype",
    agent: "Capitão Clickbait Pereira",
    role: "Título e promessa",
    task: "Testa ângulos, mede a provocação e escolhe o título.",
    output: "1 título · 1 thumbnail",
    tool: "title",
    color: "#f5c86b",
    detail: [
      ["Título", "NINGUÉM QUER QUE VOCÊ VEJA ISSO…"],
      ["Thumb", "O ERRO SECRETO DO JOGO!"],
      ["Regra", "sem nome de canal"],
    ],
    message: "título e thumbnail aprovados sem marca",
  },
  {
    id: "midia",
    shop: "Mídia",
    agent: "Engenheira Captação",
    role: "Scout local de lances",
    task: "Baixa só lances do Brasileirão com yt-dlp e grava créditos.",
    output: "21 fontes · 36 arquivos únicos",
    tool: "download",
    color: "#8ab4ff",
    detail: [
      ["Fila", "YouTube → CC → slide"],
      ["Filtro", "Flamengo / Brasileirão"],
      ["Créditos", "manifest.json"],
    ],
    message: "lances do Brasileirão separados por rodada",
  },
  {
    id: "qa",
    shop: "QA visual",
    agent: "Detetive Varredura",
    role: "Caça marcas e legendas",
    task: "Lê quadros com OCR e descarta logos de canal e texto queimado.",
    output: "0 marcas nas janelas limpas",
    tool: "inspect",
    color: "#6ee7a8",
    detail: [
      ["OCR", "RapidOCR local"],
      ["Zonas", "topo / rodapé / bordas"],
      ["Ação", "janelas limpas only"],
    ],
    message: "janelas com marca de canal reprovadas",
  },
  {
    id: "sync",
    shop: "Sincronismo",
    agent: "Prof. Pattern Interrupt Gomes",
    role: "Fala casada com lance",
    task: "Liga cada termo da narração ao lance correspondente.",
    output: "45 blocos casados 1:1",
    tool: "sync",
    color: "#ff8a65",
    detail: [
      ["Âncora", "termo citado na fala"],
      ["Mapa", "preferências por bloco"],
      ["Resultado", "sem clipe fora de contexto"],
    ],
    message: "Samuel Lino → gol do título; Arrascaeta → drible",
  },
  {
    id: "corte",
    shop: "Edição",
    agent: "Mestre Keyframe",
    role: "Ritmo e 80/20",
    task: "Intercala 15 stills com motion entre 121 trechos de vídeo.",
    output: "136 segmentos · 20% imagem",
    tool: "cut",
    color: "#c792ea",
    detail: [
      ["Imagem", "60,05s / 300,21s"],
      ["Vídeo", "240,16s"],
      ["Repetições", "0 consecutivas"],
    ],
    message: "timeline 80/20 montada com cooldown anti-repetição",
  },
  {
    id: "voz",
    shop: "Narração",
    agent: "Voz Antonio Neural",
    role: "Tempo real da fala",
    task: "Respira o texto em pt-BR e define a duração exata de cada bloco.",
    output: "300,19s · AAC 192k",
    tool: "voice",
    color: "#7ec8e3",
    detail: [
      ["Voz", "pt-BR-AntonioNeural"],
      ["Velocidade", "+16%"],
      ["Legendas", "desligadas"],
    ],
    message: "narração mixada; nenhuma legenda queimada",
  },
  {
    id: "render",
    shop: "Render",
    agent: "Engenheira HyperFrames",
    role: "Motion e entrega",
    task: "Anima todos os clipes no Chrome e valida o MP4 final.",
    output: "1920x1080 · H.264",
    tool: "render",
    color: "#ff4d3f",
    detail: [
      ["Motor", "HyperFrames"],
      ["Keyframes", "136 @keyframes"],
      ["Fallback", "ffmpeg local"],
    ],
    message: "MP4 final validado: 300,19s, 2 streams, sem legenda",
  },
];

const METRICS: { value: string; label: string; tone?: "accent" | "good" }[] = [
  { value: "136", label: "segmentos" },
  { value: "80/20", label: "vídeo / imagem", tone: "accent" },
  { value: "0", label: "clipes repetidos", tone: "good" },
  { value: "300s", label: "de narração" },
];

const ICONS: Record<Tool, ReactNode> = {
  script: <FileText size={21} strokeWidth={1.6} />,
  title: <PenLine size={21} strokeWidth={1.6} />,
  download: <Download size={21} strokeWidth={1.6} />,
  inspect: <Search size={21} strokeWidth={1.6} />,
  sync: <AudioLines size={21} strokeWidth={1.6} />,
  cut: <Scissors size={21} strokeWidth={1.6} />,
  voice: <Mic size={21} strokeWidth={1.6} />,
  render: <CheckCircle2 size={21} strokeWidth={1.6} />,
};

function Worker({ stage, large = false }: { stage: Stage; large?: boolean }) {
  const c = stage.color;
  return (
    <svg
      className={large ? undefined : styles.worker}
      viewBox="0 0 116 122"
      role="img"
      aria-label={`Boneco do agente ${stage.agent}`}
    >
      <ellipse cx="58" cy="115" rx="34" ry="5" fill="rgba(0,0,0,0.5)" />
      <path d="M36 112 L40 86 M80 112 L76 86" stroke="#4a4a55" strokeWidth="6" strokeLinecap="round" />
      <rect x="39" y="62" width="38" height="34" rx="12" fill="#1a1a21" stroke={c} strokeWidth="1.5" />
      <path d="M43 76 h30" stroke={c} strokeWidth="1" opacity="0.55" />
      <circle cx="58" cy="43" r="21" fill="#24242d" stroke={c} strokeWidth="1.6" />
      <path d="M37 39 Q58 13 79 39" fill="none" stroke={c} strokeWidth="2" opacity="0.75" />
      <circle cx="50" cy="43" r="2.6" fill={c} />
      <circle cx="66" cy="43" r="2.6" fill={c} />
      <path d="M51 53 Q58 58 65 53" fill="none" stroke="#c9c6c2" strokeWidth="1.4" strokeLinecap="round" />
      <g className={styles.workerArm}>
        <path d="M40 70 L24 82" stroke="#6a6a76" strokeWidth="6" strokeLinecap="round" />
        <circle cx="22" cy="84" r="5" fill="#d7d4d0" />
      </g>
      <path d="M76 70 L88 79" stroke="#6a6a76" strokeWidth="6" strokeLinecap="round" />
      <circle cx="90" cy="81" r="5" fill="#d7d4d0" />
      <g transform="translate(20 82)">
        {stage.tool === "script" && (
          <>
            <rect x="-8" y="-2" width="17" height="22" rx="2" fill="#e9e6e1" stroke={c} />
            <path d="M-4 4 h9 M-4 9 h9 M-4 14 h5" stroke="#464650" strokeWidth="1.2" />
          </>
        )}
        {stage.tool === "title" && (
          <>
            <rect x="-9" y="-1" width="20" height="13" rx="2" fill="#111116" stroke={c} />
            <path d="M-5 5 h11" stroke={c} strokeWidth="2" />
          </>
        )}
        {stage.tool === "download" && (
          <>
            <path d="M0 -4 v12 M-5 4 l5 5 5-5" stroke={c} strokeWidth="2.4" fill="none" strokeLinecap="round" />
            <path d="M-8 12 h16" stroke={c} strokeWidth="2" strokeLinecap="round" />
          </>
        )}
        {stage.tool === "inspect" && (
          <>
            <circle cx="0" cy="3" r="7" fill="none" stroke={c} strokeWidth="2.2" />
            <path d="M5 8 l7 8" stroke={c} strokeWidth="2.4" strokeLinecap="round" />
          </>
        )}
        {stage.tool === "sync" && (
          <>
            <path d="M-9 6 v-5 M-4 9 v-11 M1 5 v-7 M6 10 v-12 M11 6 v-5" stroke={c} strokeWidth="2" strokeLinecap="round" />
          </>
        )}
        {stage.tool === "cut" && (
          <>
            <circle cx="-5" cy="10" r="3.5" fill="none" stroke={c} strokeWidth="1.8" />
            <circle cx="6" cy="10" r="3.5" fill="none" stroke={c} strokeWidth="1.8" />
            <path d="M-3 7 L5 -3 M3 7 L-5 -3" stroke={c} strokeWidth="1.8" />
          </>
        )}
        {stage.tool === "voice" && (
          <>
            <rect x="-4" y="-4" width="8" height="12" rx="4" fill={c} />
            <path d="M-8 4 a8 8 0 0 0 16 0 M0 7 v5" stroke={c} strokeWidth="1.6" fill="none" />
          </>
        )}
        {stage.tool === "render" && (
          <>
            <rect x="-9" y="-4" width="18" height="14" rx="2" fill="#111116" stroke={c} />
            <path d="M-3 1 l4 3 -4 3 z" fill={c} />
          </>
        )}
      </g>
      <circle className={styles.workerSpark} cx="96" cy="48" r="2.6" fill={c} />
    </svg>
  );
}

function clock(offset: number) {
  const base = new Date();
  base.setSeconds(base.getSeconds() - (8 - offset) * 3);
  return base.toLocaleTimeString("pt-BR", { hour12: false });
}

export default function AgentPipelinePage() {
  const [active, setActive] = useState(0);
  const [playing, setPlaying] = useState(true);
  const [speed, setSpeed] = useState(1);
  const [logs, setLogs] = useState<{ time: string; message: string }[]>(() =>
    [0, 1, 2].map((i) => ({ time: "--:--:--", message: STAGES[i].message })),
  );

  const stage = STAGES[active];
  const progress = Math.round(((active + 1) / STAGES.length) * 100);

  useEffect(() => {
    // Horários são gerados apenas no cliente para evitar hydration mismatch.
    setLogs((current) =>
      current.map((entry, i) => ({ ...entry, time: clock(i) })),
    );
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setPlaying(false);
    }
  }, []);

  useEffect(() => {
    if (!playing) return;
    const id = window.setTimeout(() => {
      setActive((current) => (current + 1) % STAGES.length);
    }, 3200 / speed);
    return () => window.clearTimeout(id);
  }, [active, playing, speed]);

  useEffect(() => {
    setLogs((current) => [
      ...current.slice(-7),
      { time: new Date().toLocaleTimeString("pt-BR", { hour12: false }), message: stage.message },
    ]);
  }, [active, stage.message]);

  const selectStage = useCallback((index: number) => {
    setActive(index);
    setPlaying(false);
  }, []);

  const steps = useMemo(
    () => STAGES.map((_, i) => (i < active ? "done" : i === active ? "active" : "idle")),
    [active],
  );

  return (
    <main className={styles.page} id="conteudo">
      <div className={styles.inner}>
        <div className={styles.top}>
          <div>
            <span className={styles.kicker}>Linha de montagem · 08 postos</span>
            <h1 className={styles.title}>
              A fábrica <em>em movimento</em>
            </h1>
            <p className={styles.lede}>
              Cada bonequinho é um agente de verdade no pipeline: roteiro, hype,
              captura, QA visual, sincronismo, corte, narração e render. Acompanhe
              o produto de cada posto passando pela esteira.
            </p>
          </div>
          <div className={styles.controls} aria-label="Controles da esteira">
            <button
              type="button"
              className={styles.controlButton}
              onClick={() => setPlaying((v) => !v)}
              aria-label={playing ? "Pausar esteira" : "Reproduzir esteira"}
            >
              {playing ? <Pause size={15} /> : <Play size={15} />}
              {playing ? "Pausar" : "Reproduzir"}
            </button>
            {[1, 2, 4].map((value) => (
              <button
                key={value}
                type="button"
                className={styles.speedButton}
                aria-pressed={speed === value}
                onClick={() => setSpeed(value)}
              >
                {value}x
              </button>
            ))}
          </div>
        </div>

        <section className={styles.floor} aria-label="Esteira dos agentes">
          <div className={styles.floorHead}>
            <div className={styles.floorLabel}>
              <span className={styles.liveDot} aria-hidden="true" />
              Setor ativo · {stage.shop}
            </div>
            <span className={styles.floorHint}>
              Clique num posto para inspecionar · a esteira para ao inspecionar
            </span>
          </div>

          <div className={styles.beltWrap}>
            <div className={styles.belt}>
              {STAGES.map((item, index) => (
                <button
                  key={item.id}
                  type="button"
                  className={styles.station}
                  data-active={index === active}
                  data-done={index < active}
                  onClick={() => selectStage(index)}
                  aria-current={index === active ? "step" : undefined}
                >
                  <span className={styles.stationNumber}>
                    {String(index + 1).padStart(2, "0")} / 08
                  </span>
                  <div className={styles.workerStage}>
                    <Worker stage={item} />
                    <span className={styles.artifact} aria-hidden="true">
                      {ICONS[item.tool]}
                    </span>
                  </div>
                  <div className={styles.stationName}>{item.shop}</div>
                  <div className={styles.agentName}>{item.agent}</div>
                  <p className={styles.stationTask}>{item.task}</p>
                  <div className={styles.stationOutput}>
                    <CheckCircle2 size={12} /> {item.output}
                  </div>
                </button>
              ))}
            </div>
          </div>
          <div className={styles.rail} aria-hidden="true">
            <div className={styles.railFill} style={{ width: `${progress}%` }} />
          </div>
        </section>

        <div className={styles.nextStrip} aria-hidden="true">
          {steps.map((state, i) => (
            <span key={STAGES[i].id} className={styles.nextStep} data-state={state} />
          ))}
        </div>

        <section className={styles.telemetry} aria-label="Telemetria do processo">
          <div className={styles.panel}>
            <div className={styles.panelKicker}>Posto {String(active + 1).padStart(2, "0")} · em execução</div>
            <div className={styles.agentPortrait}>
              <Worker stage={stage} large />
              <div>
                <div className={styles.agentHeading}>{stage.agent}</div>
                <div className={styles.agentRole}>{stage.role}</div>
              </div>
            </div>
            <div className={styles.progressRow}>
              <span>{stage.task}</span>
              <span>{progress}%</span>
            </div>
            <div className={styles.progressTrack}>
              <div className={styles.progressFill} style={{ width: `${progress}%` }} />
            </div>
            <ul className={styles.detailList}>
              {stage.detail.map(([label, value]) => (
                <li key={label}>
                  <span>{label}</span>
                  <strong>{value}</strong>
                </li>
              ))}
            </ul>
          </div>

          <div className={styles.panel}>
            <div className={styles.panelKicker}>Log da esteira · tempo real</div>
            <ol className={styles.log} aria-live="polite" aria-relevant="additions">
              {logs.slice(-6).map((entry, i) => (
                <li key={`${entry.time}-${i}-${entry.message}`}>
                  <time>{entry.time}</time>
                  <span>{entry.message}</span>
                </li>
              ))}
            </ol>
          </div>

          <div className={styles.panel}>
            <div className={styles.panelKicker}>Estado do projeto</div>
            <div className={styles.metrics}>
              {METRICS.map((metric) => (
                <div
                  key={metric.label}
                  className={
                    metric.tone === "accent"
                      ? `${styles.metric} ${styles.isAccent}`
                      : metric.tone === "good"
                        ? `${styles.metric} ${styles.isGood}`
                        : styles.metric
                  }
                >
                  <div className={styles.metricValue}>{metric.value}</div>
                  <div className={styles.metricLabel}>{metric.label}</div>
                </div>
              ))}
            </div>
            <ul className={styles.detailList}>
              <li><span>Formato</span><strong>standard · 1920x1080</strong></li>
              <li><span>Motor</span><strong>HyperFrames</strong></li>
              <li><span>Entrega</span><strong>video_final_ia.mp4</strong></li>
            </ul>
          </div>
        </section>

        <p className={styles.footnote}>
          Painel ilustrativo · os números refletem o projeto carregado na fábrica
        </p>
      </div>
    </main>
  );
}
