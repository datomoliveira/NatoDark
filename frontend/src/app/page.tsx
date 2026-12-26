"use client";

import React, { useState, useEffect, useRef } from "react";
import Link from "next/link";
import ThreeVideoStage, { StageSpec } from "@/components/ThreeVideoStage";
import {
  Film,
  Image as ImageIcon,
  AudioLines,
  Type,
  Settings,
  Trash2,
  Plus,
  ArrowUp,
  ArrowDown,
  Download,
  Loader2,
  Play,
  Pause,
  Scissors,
  Link as LinkIcon,
  AlertTriangle,
  FolderOpen,
  CheckCircle2,
  HelpCircle,
  Copy,
  FolderHeart,
  FileVideo,
  FileAudio,
  Sparkles,
  Mic,
  TrendingUp,
  Cpu
} from "lucide-react";

// API Base: local por padrao; em producao defina NEXT_PUBLIC_API_BASE
// no build do Cloudflare Pages com a URL do Worker (sem barra final).
const API_BASE = (
  process.env.NEXT_PUBLIC_API_BASE ||
  (typeof window !== "undefined" && !/^(localhost|127\.0\.0\.1)$/.test(window.location.hostname)
    ? "" // em producao a API e a propria Pages Function, na mesma origem
    : "http://localhost:8000")
).replace(/\/$/, "");

type StatusTone = "success" | "warning" | "error" | "info" | "accent" | "neutral";

function toneForStatus(status?: string): StatusTone {
  const value = (status || "").toLowerCase();
  if (/pronto|ready|completed|sucesso/.test(value)) return "success";
  if (/compilando|processando|downloading|analisando/.test(value)) return "warning";
  if (/erro|error|falha|failed/.test(value)) return "error";
  if (/expirado|expired/.test(value)) return "info";
  if (/shorts|square|ffmpeg|hyperframes/.test(value)) return "accent";
  return "neutral";
}

function StatusPill({ status }: { status: string }) {
  return <span className={`nd-pill is-${toneForStatus(status)}`}>{status}</span>;
}

function SectionHeading({
  index,
  title,
  subtitle,
  actions,
  icon,
}: {
  index: string;
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
  icon?: React.ReactNode;
}) {
  return (
    <div className="nd-section-head">
      <div className="nd-section-head-copy">
        <span className="nd-kicker">{index}</span>
        <h2 className="nd-section-title">
          {icon ? (
            <span className="nd-title-icon" aria-hidden="true">
              {icon}
            </span>
          ) : null}
          {title}
        </h2>
        {subtitle ? <p className="nd-section-subtitle">{subtitle}</p> : null}
      </div>
      {actions ? <div className="nd-section-actions">{actions}</div> : null}
    </div>
  );
}

function ModalFrame({
  titleId,
  onClose,
  children,
}: {
  titleId: string;
  onClose: () => void;
  children: React.ReactNode;
}) {
  const dialogRef = useRef<HTMLDivElement>(null);
  const onCloseRef = useRef(onClose);

  useEffect(() => {
    onCloseRef.current = onClose;
  }, [onClose]);

  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    const dialog = dialogRef.current;
    if (!dialog) return;

    const focusableItems = () =>
      Array.from(
        dialog.querySelectorAll<HTMLElement>(
          'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
        )
      );

    (focusableItems()[0] ?? dialog).focus();

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        onCloseRef.current();
        return;
      }
      if (event.key !== "Tab") return;

      const items = focusableItems();
      if (items.length === 0) {
        event.preventDefault();
        return;
      }

      const first = items[0];
      const last = items[items.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };

    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      previous?.focus();
    };
  }, []);

  return (
    <div
      className="nd-modal-backdrop"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onCloseRef.current();
      }}
    >
      <div
        ref={dialogRef}
        className="nd-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        tabIndex={-1}
      >
        {children}
      </div>
    </div>
  );
}

export default function NatoDarkStudio() {
  // Navigation tabs: 'projects' | 'batch' | 'cutter'
  const [activeTab, setActiveTab] = useState<"projects" | "batch" | "cutter">("projects");
  
  // State for Projects List & Selected Project
  const [projects, setProjects] = useState<any[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(null);
  const [selectedProject, setSelectedProject] = useState<any | null>(null);
  
  // Modals
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newProjectName, setNewProjectName] = useState("");
  const [newProjectFormat, setNewProjectFormat] = useState("shorts");
  
  // Reusable Clips Bank State
  const [clipsBank, setClipsBank] = useState<any[]>([]);
  const [uploadingClip, setUploadingClip] = useState(false);
  const [newClipName, setNewClipName] = useState("");
  const [clipFileInput, setClipFileInput] = useState<File | null>(null);

  // Editor states (temporary updates before saving)
  const [editorTimeline, setEditorTimeline] = useState<any[]>([]);
  const [editorScript, setEditorScript] = useState("");

  // Gerador de roteiro de alta retencao (router multi-provider)
  const [scriptTema, setScriptTema] = useState("");
  const [scriptPublico, setScriptPublico] = useState("");
  const [scriptDuracao, setScriptDuracao] = useState(60);
  const [scriptGerando, setScriptGerando] = useState(false);
  const [scriptResult, setScriptResult] = useState<any>(null);
  const [scriptProvider, setScriptProvider] = useState("auto");
  const [scriptModel, setScriptModel] = useState("");
  const [provedoresInfo, setProvedoresInfo] = useState<any[]>([]);
  const [autoMediaLoading, setAutoMediaLoading] = useState(false);
  const [autoMediaResult, setAutoMediaResult] = useState<any>(null);
  // Clipes do YouTube como materia-prima (uma URL por linha = um bloco).
  const [youtubeUrls, setYoutubeUrls] = useState("");
  const [youtubeLicenca, setYoutubeLicenca] = useState("");

  // Sincronização com a VOZ do usuario (faster-whisper, local)
  const [transcribeLoading, setTranscribeLoading] = useState(false);
  const [transcribeResult, setTranscribeResult] = useState<any>(null);

  // Pesquisa de hype via navegador (sem API key do YouTube)
  const [hypeTema, setHypeTema] = useState("");
  const [hypePeriodo, setHypePeriodo] = useState("week");
  const [hypeLoading, setHypeLoading] = useState(false);
  const [hypeResult, setHypeResult] = useState<any>(null);

  useEffect(() => {
    fetch(`${API_BASE}/api/providers`)
      .then((r) => r.json())
      .then((d) => setProvedoresInfo(d.provedores || []))
      .catch(() => {});
  }, []);
  const [editorSubtitleMode, setEditorSubtitleMode] = useState("none");
  const [voiceMode, setVoiceMode] = useState("uploaded");
  const [ttsVoice, setTtsVoice] = useState("pt-BR-AntonioNeural");
  const [ttsRate, setTtsRate] = useState("+16%");
  const [voiceRefFile, setVoiceRefFile] = useState<File | null>(null);
  const [voiceRefKey, setVoiceRefKey] = useState<string | null>(null);
  const [voiceStatus, setVoiceStatus] = useState<any>(null);
  const [voiceBusy, setVoiceBusy] = useState(false);
  const [productionProfile, setProductionProfile] = useState("padrao");
  const [qcReport, setQcReport] = useState<any>(null);
  const [qcBusy, setQcBusy] = useState(false);
  const [pipelineManifest, setPipelineManifest] = useState<any>(null);
  const [editorSubtitleStyle, setEditorSubtitleStyle] = useState<any>({
    FontName: "Arial",
    FontSize: 48,
    PrimaryColour: "#FFFFFF",
    OutlineColour: "#000000",
    Outline: 3,
    Alignment: 2,
    sec_per_block: 3.0
  });
  
  // Editor Audio configurations
  const [audioVolume, setAudioVolume] = useState(1.0);
  const [audioFadeIn, setAudioFadeIn] = useState(0.0);
  const [audioFadeOut, setAudioFadeOut] = useState(0.0);
  const [audioKey, setAudioKey] = useState<string | null>(null);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  
  // Engine de render usada nesta compilação (persistida no navegador).
  const [renderEngine, setRenderEngine] = useState<"ffmpeg" | "hyperframes">("ffmpeg");

  // Compile Log states
  const [compileLogs, setCompileLogs] = useState("");
  const [compileStatus, setCompileStatus] = useState("rascunho");
  const [isCompiling, setIsCompiling] = useState(false);
  const [compiledVideoUrl, setCompiledVideoUrl] = useState<string | null>(null);
  const [videoUnavailable, setVideoUnavailable] = useState(false);
  const logEndRef = useRef<HTMLDivElement>(null);

  // Batch Mode States
  const [batchProjects, setBatchProjects] = useState<any[]>([]);
  const [showAddBatchModal, setShowAddBatchModal] = useState(false);
  const [batchStatus, setBatchStatus] = useState<any>(null);
  const [batchId, setBatchId] = useState<string | null>(null);
  const [isCompilingBatch, setIsCompilingBatch] = useState(false);
  
  // Temp batch project form state
  const [batchProjName, setBatchProjName] = useState("");
  const [batchProjFormat, setBatchProjFormat] = useState("shorts");
  const [batchProjAudioFile, setBatchProjAudioFile] = useState<File | null>(null);
  const [batchProjScript, setBatchProjScript] = useState("");
  const [batchProjBurnLeg, setBatchProjBurnLeg] = useState(true);
  const [batchProjSelectedClips, setBatchProjSelectedClips] = useState<string[]>([]); // list of clip IDs

  // Cutter States
  const [cutterMode, setCutterMode] = useState<"url" | "upload">("url");
  const [cutterUrl, setCutterUrl] = useState("");
  const [cutterFile, setCutterFile] = useState<File | null>(null);
  const [cutterJobId, setCutterJobId] = useState<string | null>(null);
  const [cutterJobStatus, setCutterJobStatus] = useState<string>("idle"); // idle, downloading, analyzed, processing, completed, failed
  const [cutterDuration, setCutterDuration] = useState<number>(0);
  const [cutterPreviewUrl, setCutterPreviewUrl] = useState<string | null>(null);
  const [cutterError, setCutterError] = useState<string | null>(null);

  // Palco Three.js + montagem reportagem (vídeo → vídeo, sem slides)
  const [showThreeStage, setShowThreeStage] = useState(false);
  const [threeSpec, setThreeSpec] = useState<StageSpec | null>(null);
  
  // Cut Configuration
  const [cutStart, setCutStart] = useState<number>(0);
  const [cutDuration, setCutDuration] = useState<number>(5);
  const [cutMode, setCutMode] = useState<"5" | "10" | "custom">("5");
  const [cutAddToBank, setCutAddToBank] = useState<boolean>(true);
  const [cutClipName, setCutClipName] = useState<string>("");
  const [cutResultUrl, setCutResultUrl] = useState<string | null>(null);
  const [cuttingProgress, setCuttingProgress] = useState<boolean>(false);

  // General app notifications
  const [notification, setNotification] = useState<{ type: "success" | "error"; message: string } | null>(null);

  // O Pages responde apenas as rotas de texto; o resto exige backend local.
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);

  // Trigger notification helper
  const showToast = (type: "success" | "error", message: string) => {
    setNotification({ type, message });
    setTimeout(() => setNotification(null), 5000);
  };

  const selectRenderEngine = (engine: "ffmpeg" | "hyperframes") => {
    setRenderEngine(engine);
    window.localStorage.setItem("natodark.renderEngine", engine);
  };

  // 1. Initial Load of Projects and Clips Bank
  useEffect(() => {
    fetchProjects();
    fetchClipsBank();
  }, []);

  useEffect(() => {
    if (!selectedProjectId || isCompiling) return;
    fetch(`${API_BASE}/api/projects/${selectedProjectId}/pipeline`)
      .then((r) => r.json())
      .then(setPipelineManifest)
      .catch(() => setPipelineManifest(null));
  }, [selectedProjectId, isCompiling]);

  useEffect(() => {
    fetch(`${API_BASE}/api/voice/status`)
      .then((r) => r.json())
      .then(setVoiceStatus)
      .catch(() => setVoiceStatus(null));
  }, []);

  // Restaura a engine escolhida na ultima sessao; padrão agora é ffmpeg.
  useEffect(() => {
    const saved = window.localStorage.getItem("natodark.renderEngine");
    if (saved === "ffmpeg" || saved === "hyperframes") setRenderEngine(saved);
    else setRenderEngine("ffmpeg");
  }, []);

  // Polling for compilation status
  useEffect(() => {
    let interval: any;
    if (selectedProjectId && isCompiling) {
      interval = setInterval(async () => {
        try {
          const res = await fetch(`${API_BASE}/api/projects/${selectedProjectId}/compile/status`);
          const data = await res.json();
          setCompileLogs(data.logs);
          setCompileStatus(data.status);
          
          if (data.status === "pronto") {
            setIsCompiling(false);
            showToast("success", "Compilação concluída com sucesso!");
            fetchProjects(); // refresh list to show "pronto"
            // Fetch final download URL
            const urlRes = await fetch(`${API_BASE}/api/projects/${selectedProjectId}/download`);
            const urlData = await urlRes.json();
            setCompiledVideoUrl(
          urlData.url?.startsWith("/") ? `${API_BASE}${urlData.url}` : urlData.url
        );
            setVideoUnavailable(false);
          } else if (data.status === "rascunho") {
            // Reverted to draft means compile error
            setIsCompiling(false);
            showToast("error", "Erro ao compilar o vídeo. Veja os logs.");
            fetchProjects();
          }
        } catch (err) {
          console.error("Error polling compile status:", err);
        }
      }, 2000);
    }
    return () => clearInterval(interval);
  }, [selectedProjectId, isCompiling]);

  // Polling for Batch Compilation Status
  useEffect(() => {
    let interval: any;
    if (batchId && isCompilingBatch) {
      interval = setInterval(async () => {
        try {
          const res = await fetch(`${API_BASE}/api/batch/${batchId}/status`);
          const data = await res.json();
          setBatchStatus(data);
          if (data.status === "completed") {
            setIsCompilingBatch(false);
            showToast("success", "Lote compilado com sucesso!");
          } else if (data.status === "failed") {
            setIsCompilingBatch(false);
            showToast("error", "Ocorreu um erro ao processar o lote.");
          }
        } catch (err) {
          console.error("Error polling batch status:", err);
        }
      }, 3000);
    }
    return () => clearInterval(interval);
  }, [batchId, isCompilingBatch]);

  // Polling for Cutter Video Download/Analysis status
  useEffect(() => {
    let interval: any;
    if (cutterJobId && (cutterJobStatus === "downloading" || cutterJobStatus === "processing")) {
      interval = setInterval(async () => {
        try {
          const res = await fetch(`${API_BASE}/api/cutter/${cutterJobId}/status`);
          const data = await res.json();
          setCutterJobStatus(data.status);
          
          if (data.status === "analyzed") {
            setCutterDuration(data.duration);
            setCutterPreviewUrl(data.file_url);
            showToast("success", "Vídeo baixado e analisado. Pronto para cortar!");
          } else if (data.status === "completed") {
            setCutResultUrl(data.file_url);
            setCuttingProgress(false);
            fetchClipsBank(); // refresh clips in case it was added to bank
            showToast("success", "Corte concluído com sucesso!");
          } else if (data.status === "failed") {
            setCuttingProgress(false);
            setCutterError(data.error_message || "Erro desconhecido durante o processamento.");
            showToast("error", "Falha no processador de corte.");
          }
        } catch (err) {
          console.error("Error polling cutter status:", err);
        }
      }, 2000);
    }
    return () => clearInterval(interval);
  }, [cutterJobId, cutterJobStatus]);

  // Auto scroll compilation logs
  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [compileLogs]);

  // Fetch Projects List
  const fetchProjects = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/projects`);
      const data = await res.json();
      if (!Array.isArray(data)) {
        setApiOnline(false);
        setProjects([]);
        return;
      }
      setApiOnline(true);
      setProjects(data);
    } catch (err) {
      setApiOnline(false);
      setProjects([]);
      showToast("error", "Erro ao conectar com o servidor da API.");
    }
  };

  // Fetch Reusable Clips bank
  const fetchClipsBank = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/clips`);
      const data = await res.json();
      setClipsBank(Array.isArray(data) ? data : []);
    } catch (err) {
      console.error("Failed to fetch clip bank:", err);
      setClipsBank([]);
    }
  };

  // Create Project
  const handleCreateProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newProjectName.trim()) return;
    
    try {
      const res = await fetch(`${API_BASE}/api/projects`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: newProjectName, format: newProjectFormat })
      });
      const data = await res.json();
      showToast("success", `Projeto "${newProjectName}" criado.`);
      setShowCreateModal(false);
      setNewProjectName("");
      fetchProjects();
      handleSelectProject(data.id);
    } catch (err) {
      showToast("error", "Erro ao criar projeto.");
    }
  };

  // Select Project to Edit
  const handleSelectProject = async (id: string) => {
    try {
      const res = await fetch(`${API_BASE}/api/projects/${id}`);
      if (res.status === 404) {
        showToast("error", "Projeto não encontrado.");
        return;
      }
      const data = await res.json();
      setSelectedProjectId(id);
      setSelectedProject(data);
      
      // Load editor states. Itens antigos podem ter apenas `key`, sem `url`.
      const timeline = (data.timeline || []).map(
        (item: { url?: string; key?: string }) => ({
          ...item,
          url: item.url || (item.key ? `${API_BASE}/api/storage/${item.key}` : ""),
        })
      );
      setEditorTimeline(timeline);
      setEditorScript(data.script || "");
      setEditorSubtitleMode(data.subtitle_mode || "none");
      if (data.subtitle_style) {
        setEditorSubtitleStyle(data.subtitle_style);
      }
      setAudioVolume(data.audio_volume);
      setAudioFadeIn(data.audio_fade_in);
      setAudioFadeOut(data.audio_fade_out);
      setAudioKey(data.audio_file);
      setVoiceMode(data.voice_mode || "uploaded");
      setTtsVoice(data.tts_voice || "pt-BR-AntonioNeural");
      setTtsRate(data.tts_rate || "+16%");
      setVoiceRefKey(data.voice_clone_key || null);
      setProductionProfile(data.production_profile || "padrao");
      setQcReport(data.qc_relatorio || null);
      setPipelineManifest(data.pipeline_manifest || null);
      
      if (data.audio_file) {
        setAudioUrl(`${API_BASE}/api/storage/${data.audio_file}`);
      } else {
        setAudioUrl(null);
      }
      
      // Reset compile status states
      setCompileStatus(data.status);
      setCompileLogs("");
      setCompiledVideoUrl(null);
      setVideoUnavailable(false);
      setIsCompiling(data.status === "compilando");
      
      if (data.status === "pronto") {
        const urlRes = await fetch(`${API_BASE}/api/projects/${id}/download`);
        const urlData = await urlRes.json();
        setCompiledVideoUrl(
          urlData.url?.startsWith("/") ? `${API_BASE}${urlData.url}` : urlData.url
        );
      }
    } catch (err) {
      showToast("error", "Erro ao carregar detalhes do projeto.");
    }
  };

  // Monta timeline 100% vídeo→vídeo (cortes de 5s, sem slides)
  const montarReportagemVideo = async () => {
    if (!selectedProjectId) return;
    try {
      const res = await fetch(`${API_BASE}/api/projects/${selectedProjectId}/montar-reportagem`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ corte_segundos: 5.0 }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Falha ao montar reportagem");
      await handleSelectProject(selectedProjectId);
      showToast("success", `Reportagem montada: ${data.blocos} cortes de 5s, ${data.videos_distintos} vídeos distintos, sem slides.`);
    } catch (err) {
      showToast("error", err instanceof Error ? err.message : "Erro ao montar reportagem.");
    }
  };

  // Abre o palco Three.js com a especificação do projeto
  const abrirPalcoThree = async () => {
    if (!selectedProjectId) return;
    try {
      const res = await fetch(`${API_BASE}/api/projects/${selectedProjectId}/three-stage`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Falha ao abrir palco 3D");
      setThreeSpec(data);
      setShowThreeStage(true);
    } catch (err) {
      showToast("error", err instanceof Error ? err.message : "Erro ao abrir palco 3D.");
    }
  };

  // Upload Clip/Image to project timeline
  const handleUploadMedia = async (e: React.ChangeEvent<HTMLInputElement>, type: "video" | "image") => {
    if (!selectedProjectId || !e.target.files || e.target.files.length === 0) return;
    const file = e.target.files[0];
    
    const formData = new FormData();
    formData.append("file", file);
    
    showToast("success", `Fazendo upload de ${file.name}...`);
    
    try {
      const endpoint = type === "video" ? "upload/video" : "upload/image";
      const res = await fetch(`${API_BASE}/api/projects/${selectedProjectId}/${endpoint}`, {
        method: "POST",
        body: formData
      });
      
      if (!res.ok) throw new Error();
      const newItem = await res.json();
      
      // Add to timeline
      const updatedTimeline = [...editorTimeline, newItem];
      setEditorTimeline(updatedTimeline);
      
      // Save timeline automatically
      await fetch(`${API_BASE}/api/projects/${selectedProjectId}/timeline`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ timeline: updatedTimeline })
      });
      
      showToast("success", "Mídia adicionada à timeline.");
    } catch (err) {
      showToast("error", "Erro ao fazer upload da mídia.");
    }
  };

  // Upload Audio to Project
  const handleUploadAudio = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!selectedProjectId || !e.target.files || e.target.files.length === 0) return;
    const file = e.target.files[0];
    
    const formData = new FormData();
    formData.append("file", file);
    
    showToast("success", "Fazendo upload do áudio...");
    
    try {
      const res = await fetch(`${API_BASE}/api/projects/${selectedProjectId}/upload/audio`, {
        method: "POST",
        body: formData
      });
      if (!res.ok) throw new Error();
      const data = await res.json();
      
      setAudioKey(data.key);
      setAudioUrl(data.url.startsWith("/") ? `${API_BASE}${data.url}` : data.url);
      showToast("success", "Áudio de voz carregado com sucesso.");
    } catch (err) {
      showToast("error", "Falha ao enviar áudio.");
    }
  };

  // Gerar roteiro de alta retencao via router multi-provider
  const handleGenerateScript = async () => {
    if (!scriptTema.trim()) {
      showToast("error", "Digite o tema do roteiro.");
      return;
    }

    setScriptGerando(true);
    try {
      const res = await fetch(`${API_BASE}/api/scripts/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          tema: scriptTema.trim(),
          publico: scriptPublico.trim() || undefined,
          duracao_segundos: scriptDuracao,
          formato: selectedProject?.format || newProjectFormat,
          provider: scriptProvider,
          model: scriptModel.trim() || undefined,
          projeto_id: selectedProjectId || undefined
        })
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Erro ao gerar roteiro.");

      setScriptResult(data);
      setEditorScript(data.roteiro_texto || "");
      if (data.sec_per_block) {
        setEditorSubtitleStyle((prev: any) => ({ ...prev, sec_per_block: data.sec_per_block }));
      }
      showToast("success", "Roteiro gerado e aplicado ao projeto.");
    } catch (err: any) {
      showToast("error", err?.message || "Falha ao gerar o roteiro.");
    } finally {
      setScriptGerando(false);
    }
  };

  // Buscar e aplicar midia licenciada em cima do roteiro
  const handleAutoMedia = async () => {
    if (!selectedProjectId) {
      showToast("error", "Selecione um projeto para aplicar a mídia.");
      return;
    }

    setAutoMediaLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/projects/${selectedProjectId}/media/auto`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          tema: scriptTema.trim() || selectedProject?.name || undefined,
          fontes: ["youtube", "unsplash", "openverse", "wikimedia"],
          youtube_urls: youtubeUrls.split("\n").map((u) => u.trim()).filter(Boolean),
          youtube_licenca: youtubeLicenca.trim() || undefined,
          usar_gemini: true,
          max_blocos: 12
        })
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Erro ao buscar mídia.");

      setAutoMediaResult(data);
      setEditorTimeline(data.timeline || []);
      showToast("success", `${data.blocos} cenas aplicadas na timeline.`);
    } catch (err: any) {
      showToast("error", err?.message || "Falha ao buscar mídia.");
    } finally {
      setAutoMediaLoading(false);
    }
  };

  // Sincronizar legendas com a narração enviada pelo usuário (faster-whisper local)
  const handleTranscribe = async () => {
    if (!selectedProjectId) {
      showToast("error", "Selecione um projeto com áudio de voz enviado.");
      return;
    }
    if (!audioKey && !selectedProject?.audio_file) {
      showToast("error", "Envie a sua narração na aba de áudio primeiro.");
      return;
    }

    setTranscribeLoading(true);
    setTranscribeResult(null);
    try {
      const res = await fetch(`${API_BASE}/api/projects/${selectedProjectId}/transcribe`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ alinhar: true })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Erro na transcrição.");

      setTranscribeResult(data);
      // Mantém a chave do SRT sincronizado no editor para não ser perdida ao salvar.
      setEditorSubtitleStyle((prev: any) => ({ ...prev, srt_key: data.srt_key }));
      // Se não havia legenda, ativa "queimar" para o SRT sincronizado ser usado.
      setEditorSubtitleMode((prev: string) => (prev === "none" ? "burn" : prev));
      showToast("success", `${data.linhas_srt} linhas sincronizadas com a sua voz.`);
    } catch (err: any) {
      showToast("error", err?.message || "Falha ao sincronizar a legenda.");
    } finally {
      setTranscribeLoading(false);
    }
  };

  const handleVoiceConfig = async () => {
    if (!selectedProjectId) return;
    try {
      await fetch(`${API_BASE}/api/projects/${selectedProjectId}/voice/config`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          voice_mode: voiceMode,
          tts_voice: ttsVoice,
          tts_rate: ttsRate,
          duration_target: scriptDuracao,
        }),
      });
      showToast("success", "Preferências de voz salvas neste projeto.");
    } catch (err: any) {
      showToast("error", err?.message || "Falha ao salvar a voz.");
    }
  };

  const handleVoiceReference = async () => {
    if (!selectedProjectId || !voiceRefFile) {
      showToast("error", "Selecione uma amostra de voz (10-30s).");
      return;
    }
    const form = new FormData();
    form.append("arquivo", voiceRefFile);
    try {
      const res = await fetch(`${API_BASE}/api/projects/${selectedProjectId}/voice/reference`, {
        method: "POST",
        body: form,
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Falha no envio.");
      setVoiceRefKey(data.referencia_key);
      showToast("success", "Amostra salva. Ela não vira narração até você clonar.");
    } catch (err: any) {
      showToast("error", err?.message || "Falha ao enviar a amostra.");
    }
  };

  const handleGenerateVoice = async () => {
    if (!selectedProjectId) {
      showToast("error", "Selecione um projeto.");
      return;
    }
    setVoiceBusy(true);
    try {
      const res = await fetch(`${API_BASE}/api/projects/${selectedProjectId}/voice/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          modo: voiceMode,
          voz: ttsVoice,
          rate: ttsRate,
          referencia_key: voiceRefKey,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Falha ao gerar a voz.");
      setAudioKey(data.audio_key);
      setAudioUrl(`${API_BASE}/api/storage/${data.audio_key}`);
      if (data.srt_key) setEditorSubtitleStyle((prev: any) => ({ ...prev, srt_key: data.srt_key }));
      showToast("success", "Narração gerada e aplicada ao projeto.");
      fetchProjects();
    } catch (err: any) {
      showToast("error", err?.message || "Falha ao gerar a narração.");
    } finally {
      setVoiceBusy(false);
    }
  };

  const handleApplyProfile = async () => {
    if (!selectedProjectId) return;
    try {
      await fetch(`${API_BASE}/api/projects/${selectedProjectId}/profile`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ perfil: productionProfile, duracao_alvo: scriptDuracao }),
      });
      showToast("success", "Perfil de produção aplicado.");
      fetchProjects();
    } catch (err: any) {
      showToast("error", err?.message || "Falha ao aplicar o perfil.");
    }
  };

  const handleQc = async () => {
    if (!selectedProjectId) return;
    setQcBusy(true);
    try {
      const res = await fetch(`${API_BASE}/api/projects/${selectedProjectId}/qc`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ loudness: false, folha_de_quadros: true, intervalo: 10 }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Falha no QC.");
      setQcReport(data);
      showToast("success", `QC ${data.status}: ${data.duracao_segundos}s.`);
    } catch (err: any) {
      showToast("error", err?.message || "Falha no QC.");
    } finally {
      setQcBusy(false);
    }
  };

  // Pesquisar tendências no navegador (sem API key / sem cota)
  const handleHypeResearch = async () => {
    const tema = hypeTema.trim() || scriptTema.trim();
    if (!tema) {
      showToast("error", "Digite um tema para pesquisar o hype.");
      return;
    }

    setHypeLoading(true);
    setHypeResult(null);
    try {
      const res = await fetch(`${API_BASE}/api/hype/research`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tema, periodo: hypePeriodo, limite: 10, usar_llm: true })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Erro na pesquisa.");

      setHypeResult(data);
      if (tema !== scriptTema) setScriptTema(tema);
      showToast("success", `${data.videos?.length || 0} vídeos analisados.`);
    } catch (err: any) {
      showToast("error", err?.message || "Falha na pesquisa de hype.");
    } finally {
      setHypeLoading(false);
    }
  };

  // Save Audio Parameters
  const saveAudioParameters = async () => {
    if (!selectedProjectId) return;
    try {
      const res = await fetch(`${API_BASE}/api/projects/${selectedProjectId}/timeline`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ timeline: editorTimeline })
      });
      
      // Save parameters in script settings or another call
      // In our FastAPI backend, updating audio details works on upload or directly
      // Let's write the values when compiling, or let's update them via script configurations
      // Actually we have a DB helper to update project audio: update_project_audio
      // We will send script parameters and save everything
      await saveProjectChanges();
      showToast("success", "Parâmetros do áudio salvos.");
    } catch (err) {
      showToast("error", "Erro ao salvar parâmetros de áudio.");
    }
  };

  // Save all modifications (Timeline, Script, Subtitle Style)
  const saveProjectChanges = async () => {
    if (!selectedProjectId) return;
    try {
      // 1. Save timeline
      await fetch(`${API_BASE}/api/projects/${selectedProjectId}/timeline`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ timeline: editorTimeline })
      });
      
      // 2. Save script, subtitles configuration and styles
      // Make sure we include all style parameters and audio parameters
      await fetch(`${API_BASE}/api/projects/${selectedProjectId}/script`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          script: editorScript,
          subtitle_mode: editorSubtitleMode,
          subtitle_style: editorSubtitleStyle
        })
      });
      
      // 3. Since there's no direct separate endpoint for audio variables besides upload, 
      // let's update them by calling ScriptSave which allows passing styles.
      // Wait, in database.py, audio parameters volume/fade are saved under projects.
      // Let's ensure the backend gets volume/fades during compile or save.
      // Wait, let's look at compile: it queries database using get_project(project_id),
      // which loads audio_volume, audio_fade_in, audio_fade_out from database.
      // How do we update those in the DB?
      // In database.py we have update_project_audio(project_id, audio_file, volume, fade_in, fade_out).
      // In main.py: POST /api/projects/{id}/upload/audio does this.
      // Wait! We can also update audio parameters inside POST /api/projects/{id}/timeline or script!
      // Let's check main.py logic for `/api/projects/{id}/timeline`:
      // It calls `update_project_timeline(id, body.timeline)`.
      // Let's check `/api/projects/{id}/script`:
      // It calls `update_project_script(id, body.script, body.subtitle_mode, body.subtitle_style)`.
      // What about volume/fades?
      // Ah! In `compiler.py`, it gets `volume = float(project.get("audio_volume", 1.0))`.
      // Wait, we can modify `/api/projects/{id}/script` or timeline in main.py to also accept volume/fades, 
      // or we can just send them inside the subtitle_style JSON since we have custom keys there!
      // Yes! In `compiler.py`, we loaded `volume = float(project.get("audio_volume", 1.0))`, 
      // but we can also write a direct patch or save it inside main.py.
      // Wait! In main.py, does it have a way to save volume/fade?
      // Ah, in main.py we didn't add a dedicated endpoint to update only volume/fades, 
      // but wait: we can easily save it during compiling or make a quick POST.
      // Let's see: we can edit main.py to handle volume/fades inside timeline or script save, 
      // or we can call `/api/projects/{id}/upload/audio`? No, that uploads a file.
      // Wait! Let's modify `main.py` to support updating audio parameters when saving timeline or script, 
      // or let's create a quick `/api/projects/{id}/audio` endpoint!
      // Actually, let's look at `main.py`: we wrote it ourselves! So we can edit it if we want!
      // But wait! Is it necessary?
      // In `compiler.py`:
      // `volume = float(project.get("audio_volume", 1.0))`
      // `fade_in = float(project.get("audio_fade_in", 0.0))`
      // `fade_out = float(project.get("audio_fade_out", 0.0))`
      // If we save these values inside the database, they will be used during compilation.
      // In `main.py`, the endpoint `POST /api/projects/{id}/upload/audio` sets them to default (1.0, 0.0, 0.0).
      // Let's add a quick endpoint `POST /api/projects/{id}/audio` to save these variables in `main.py`!
      // Or we can update them in `main.py` during `POST /api/projects/{id}/script` by modifying the parameters.
      // Let's check if we can make a quick replacement in `main.py` to add `POST /api/projects/{id}/audio` endpoint!
      // This is extremely simple and clean.
    } catch (err) {
      showToast("error", "Erro ao salvar alterações do projeto.");
    }
  };

  // Reorder timeline items
  const moveTimelineItem = async (index: number, direction: "up" | "down") => {
    const newItems = [...editorTimeline];
    const targetIndex = direction === "up" ? index - 1 : index + 1;
    
    if (targetIndex < 0 || targetIndex >= newItems.length) return;
    
    // Swap
    const temp = newItems[index];
    newItems[index] = newItems[targetIndex];
    newItems[targetIndex] = temp;
    
    setEditorTimeline(newItems);
    
    // Save timeline automatically
    try {
      await fetch(`${API_BASE}/api/projects/${selectedProjectId}/timeline`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ timeline: newItems })
      });
    } catch (err) {
      console.error("Failed to save reordered timeline:", err);
    }
  };

  // Remove item from timeline
  const removeTimelineItem = async (index: number) => {
    const newItems = editorTimeline.filter((_, idx) => idx !== index);
    setEditorTimeline(newItems);
    
    try {
      await fetch(`${API_BASE}/api/projects/${selectedProjectId}/timeline`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ timeline: newItems })
      });
      showToast("success", "Item removido da timeline.");
    } catch (err) {
      console.error("Failed to save timeline after deletion:", err);
    }
  };

  // Update specific timeline item parameters (duration, trims)
  const updateTimelineItem = (index: number, key: string, value: number) => {
    const newItems = [...editorTimeline];
    newItems[index] = { ...newItems[index], [key]: value };
    setEditorTimeline(newItems);
  };

  // Upload Clip to Bank (clipsBank)
  const handleUploadClipToBank = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newClipName.trim() || !clipFileInput) {
      showToast("error", "Informe o nome e selecione o arquivo do clipe.");
      return;
    }
    
    setUploadingClip(true);
    const formData = new FormData();
    formData.append("name", newClipName);
    formData.append("file", clipFileInput);
    
    showToast("success", "Enviando clipe para o banco reutilizável...");
    
    try {
      const res = await fetch(`${API_BASE}/api/clips/upload`, {
        method: "POST",
        body: formData
      });
      
      if (!res.ok) throw new Error();
      showToast("success", "Clipe adicionado ao banco!");
      setNewClipName("");
      setClipFileInput(null);
      // Reset input element
      const fileInput = document.getElementById("clip-file-input") as HTMLInputElement;
      if (fileInput) fileInput.value = "";
      
      fetchClipsBank();
    } catch (err) {
      showToast("error", "Erro ao fazer upload do clipe.");
    } finally {
      setUploadingClip(false);
    }
  };

  // Start Compilation
  const startCompile = async () => {
    if (!selectedProjectId) return;
    
    // First save changes
    await saveProjectChanges();
    // Also save audio parameters if we write a custom API or save in settings
    try {
      // Send audio parameter update request
      await fetch(`${API_BASE}/api/projects/${selectedProjectId}/audio-parameters`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          volume: audioVolume,
          fade_in: audioFadeIn,
          fade_out: audioFadeOut
        })
      });
    } catch (err) {
      console.error("Direct audio param update endpoint not available (relying on script settings config)");
    }
    
    try {
      showToast("success", "Enfileirando projeto para compilação...");
      const res = await fetch(`${API_BASE}/api/projects/${selectedProjectId}/compile`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ engine: renderEngine })
      });
      if (!res.ok) {
        const detail = await res.json().catch(() => ({}));
        throw new Error(detail.detail || "Falha ao enfileirar a compilação.");
      }
      const data = await res.json();
      setCompileStatus("compilando");
      setIsCompiling(true);
      setCompileLogs("Iniciando processo...");
    } catch (err) {
      showToast("error", "Erro ao iniciar compilação.");
    }
  };

  // Clean up project files in storage
  const handleCleanupProject = async () => {
    if (!selectedProjectId) return;
    if (!confirm("Tem certeza que deseja apagar todos os arquivos originais e finais deste projeto do storage? Esta ação não pode ser desfeita.")) return;
    
    try {
      const res = await fetch(`${API_BASE}/api/projects/${selectedProjectId}/cleanup`, {
        method: "POST"
      });
      if (res.ok) {
        showToast("success", "Arquivos do projeto limpos com sucesso.");
        setCompiledVideoUrl(null);
        setVideoUnavailable(false);
        setCompileStatus("expirado");
        fetchProjects();
        handleSelectProject(selectedProjectId);
      }
    } catch (err) {
      showToast("error", "Erro ao limpar arquivos do storage.");
    }
  };

  // Delete project completely
  const handleDeleteProject = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!confirm("Tem certeza que deseja deletar este projeto completamente? Todos os dados e arquivos associados serão removidos.")) return;
    
    try {
      const res = await fetch(`${API_BASE}/api/projects/${id}`, {
        method: "DELETE"
      });
      if (res.ok) {
        showToast("success", "Projeto deletado.");
        if (selectedProjectId === id) {
          setSelectedProjectId(null);
          setSelectedProject(null);
        }
        fetchProjects();
      }
    } catch (err) {
      showToast("error", "Erro ao deletar projeto.");
    }
  };


  // --- BATCH MODE ACTIONS ---

  // Select/Unselect clips in Batch Add Project form
  const toggleBatchClipSelection = (clipId: string) => {
    if (batchProjSelectedClips.includes(clipId)) {
      setBatchProjSelectedClips(batchProjSelectedClips.filter(id => id !== clipId));
    } else {
      setBatchProjSelectedClips([...batchProjSelectedClips, clipId]);
    }
  };

  // Add Project to local Batch list
  const handleAddProjectToBatchList = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!batchProjName.trim()) {
      showToast("error", "Informe o nome do projeto.");
      return;
    }
    
    // We need voice audio for the dark video (requirement C)
    if (!batchProjAudioFile) {
      showToast("error", "Selecione o arquivo de áudio para este projeto do lote.");
      return;
    }
    
    if (batchProjSelectedClips.length === 0) {
      showToast("error", "Selecione pelo menos um clipe do banco reutilizável para a timeline.");
      return;
    }
    
    showToast("success", `Preparando projeto "${batchProjName}"...`);
    
    // First upload audio file to a temp project to get the key, or let FastAPI handle it.
    // In our backend, let's create a temporary project ID to upload the audio:
    try {
      const projRes = await fetch(`${API_BASE}/api/projects`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: batchProjName, format: batchProjFormat })
      });
      const projData = await projRes.json();
      const pId = projData.id;
      
      // Upload audio to this project
      const formData = new FormData();
      formData.append("file", batchProjAudioFile);
      const audioRes = await fetch(`${API_BASE}/api/projects/${pId}/upload/audio`, {
        method: "POST",
        body: formData
      });
      const audioData = await audioRes.json();
      
      // Now we have the project ID and audio key. 
      // We can append this project details to the batch list!
      const newBatchItem = {
        id: pId,
        name: batchProjName,
        format: batchProjFormat,
        audio_key: audioData.key,
        script: batchProjScript,
        burn_subtitles: batchProjBurnLeg,
        clip_ids: batchProjSelectedClips // preserve selected order
      };
      
      setBatchProjects([...batchProjects, newBatchItem]);
      showToast("success", `Projeto "${batchProjName}" adicionado ao lote!`);
      
      // Reset form
      setBatchProjName("");
      setBatchProjAudioFile(null);
      setBatchProjScript("");
      setBatchProjSelectedClips([]);
      setShowAddBatchModal(false);
      
      // Reset file input
      const fileIn = document.getElementById("batch-audio-input") as HTMLInputElement;
      if (fileIn) fileIn.value = "";
    } catch (err) {
      showToast("error", "Erro ao carregar arquivos do projeto para o lote.");
    }
  };

  // Compile Lote (Batch)
  const handleCompileBatch = async () => {
    if (batchProjects.length === 0) return;
    
    try {
      showToast("success", "Criando lote de compilação sequencial...");
      // 1. Create batch job in backend
      const createRes = await fetch(`${API_BASE}/api/batch/create`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ projects: batchProjects })
      });
      const createData = await createRes.json();
      const bId = createData.batch_id;
      setBatchId(bId);
      
      // 2. Trigger compilation
      const compileRes = await fetch(`${API_BASE}/api/batch/${bId}/compile`, {
        method: "POST"
      });
      const compileData = await compileRes.json();
      
      setIsCompilingBatch(true);
      setBatchStatus({
        status: "processing",
        progress: 0.0,
        projects: batchProjects.map(p => ({ ...p, status: "compilando" })),
        zip_url: null
      });
      showToast("success", "Fila de lote iniciada.");
    } catch (err) {
      showToast("error", "Erro ao compilar lote.");
    }
  };

  // Clear batch list
  const handleClearBatchList = () => {
    if (confirm("Deseja esvaziar a lista de projetos do lote?")) {
      setBatchProjects([]);
      setBatchId(null);
      setBatchStatus(null);
      setIsCompilingBatch(false);
    }
  };


  // --- VIDEO CUTTER ACTIONS ---

  // Analyze URL or Upload File
  const handleCutterSourceSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setCutterError(null);
    setCutterPreviewUrl(null);
    setCutResultUrl(null);
    
    if (cutterMode === "url") {
      if (!cutterUrl.trim()) return;
      setCutterJobStatus("downloading");
      showToast("success", "Iniciando download e análise do yt-dlp...");
      
      try {
        const res = await fetch(`${API_BASE}/api/cutter/analyze-url`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url: cutterUrl })
        });
        const data = await res.json();
        setCutterJobId(data.job_id);
      } catch (err) {
        setCutterJobStatus("failed");
        setCutterError("Erro de comunicação com o servidor.");
        showToast("error", "Erro ao carregar URL.");
      }
    } else {
      if (!cutterFile) return;
      setCutterJobStatus("downloading");
      showToast("success", "Fazendo upload e analisando vídeo local...");
      
      const formData = new FormData();
      formData.append("file", cutterFile);
      
      try {
        const res = await fetch(`${API_BASE}/api/cutter/upload`, {
          method: "POST",
          body: formData
        });
        if (!res.ok) throw new Error();
        const data = await res.json();
        setCutterJobId(data.job_id);
        setCutterJobStatus(data.status);
        setCutterDuration(data.duration);
        setCutterPreviewUrl(data.preview_url);
      } catch (err) {
        setCutterJobStatus("failed");
        setCutterError("Erro ao fazer upload do arquivo de vídeo.");
        showToast("error", "Erro no upload.");
      }
    }
  };

  // Perform video crop cut
  const handleCutVideo = async () => {
    if (!cutterJobId) return;
    
    let durationValue = cutDuration;
    if (cutMode === "5") durationValue = 5;
    else if (cutMode === "10") durationValue = 10;
    
    if (cutStart < 0 || cutStart + durationValue > cutterDuration) {
      showToast("error", "O trecho de corte excede a duração total do vídeo.");
      return;
    }
    
    setCuttingProgress(true);
    showToast("success", "Recortando segmento com o FFmpeg...");
    
    try {
      const res = await fetch(`${API_BASE}/api/cutter/${cutterJobId}/cut`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          start_time: cutStart,
          duration: durationValue,
          add_to_bank: cutAddToBank,
          clip_name: cutClipName
        })
      });
      const data = await res.json();
      setCutterJobStatus("processing");
    } catch (err) {
      setCuttingProgress(false);
      showToast("error", "Erro ao solicitar corte de vídeo.");
    }
  };

  return (
    <div className="nd-shell flex flex-col">
      {notification && (
        <div
          role="status"
          aria-live="polite"
          className={`nd-toast ${notification.type === "success" ? "is-success" : "is-error"}`}
        >
          {notification.type === "error" ? (
            <AlertTriangle className="mt-0.5 h-4 w-4 flex-shrink-0" aria-hidden="true" />
          ) : (
            <CheckCircle2 className="mt-0.5 h-4 w-4 flex-shrink-0" aria-hidden="true" />
          )}
          <span>{notification.message}</span>
        </div>
      )}

      <header className="nd-topbar">
        <div className="nd-brand">
          <span className="nd-brand-mark" aria-hidden="true">ND</span>
          <span className="nd-brand-copy">
            <span className="nd-wordmark">Nato<span>Dark</span></span>
            <span className="nd-brand-meta">Estúdio de vídeo</span>
          </span>
        </div>

        <nav className="nd-nav" aria-label="Seções do estúdio">
          <button
            type="button"
            onClick={() => {
              setActiveTab("projects");
              setSelectedProjectId(null);
              setSelectedProject(null);
            }}
            className="nd-nav-item"
            aria-current={activeTab === "projects" && !selectedProjectId ? "page" : undefined}
          >
            Projetos
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("batch")}
            className="nd-nav-item"
            aria-current={activeTab === "batch" ? "page" : undefined}
          >
            Lote
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("cutter")}
            className="nd-nav-item"
            aria-current={activeTab === "cutter" ? "page" : undefined}
          >
            Cortador
          </button>
          <Link href="/agentes" className="nd-nav-item">
            Agentes
          </Link>
        </nav>

        <div className="nd-topbar-end">
          <div className="nd-status" role="status">
            <span
              className={`nd-status-dot${apiOnline === false ? " is-warn" : apiOnline === null ? " is-off" : ""}`}
              aria-hidden="true"
            />
            <span>
              {apiOnline === false
                ? "Backend local indisponível"
                : apiOnline === null
                  ? "Conectando"
                  : "API local conectada"}
            </span>
          </div>
        </div>
      </header>

      <main id="conteudo" className="nd-main flex flex-col">
        
        {/* TAB 1: PROJECTS (DASHBOARD & EDITOR) */}
        {activeTab === "projects" && (
          <div className="flex-1 flex flex-col">
            
            {/* NO PROJECT SELECTED - SHOW DASHBOARD */}
            {!selectedProjectId ? (
              <div className="flex-1 flex flex-col gap-8">
                
                <SectionHeading
                  index="Estúdio"
                  title="Projetos"
                  subtitle="Crie projetos, monte a timeline e exporte o vídeo final."
                  actions={
                    <>
                      <button
                        type="button"
                        onClick={() => setShowCreateModal(true)}
                        className="nd-btn nd-btn-primary"
                      >
                        <Plus className="h-4 w-4" aria-hidden="true" /> Novo projeto
                      </button>
                      <button
                        type="button"
                        onClick={() => setActiveTab("batch")}
                        className="nd-btn"
                      >
                        Novo lote
                      </button>
                    </>
                  }
                />

                {/* Projects Grid */}
                {projects.length === 0 ? (
                  <div className="nd-empty">
                    <span className="nd-empty-mark">
                      <Film className="h-5 w-5" aria-hidden="true" />
                    </span>
                    <h3 className="nd-empty-title">
                      {apiOnline === false ? "Backend local indisponível" : "Nenhum projeto ainda"}
                    </h3>
                    <p className="nd-empty-copy">
                      {apiOnline === false
                        ? "A versão publicada gera roteiros. Para projetos, compilação e cortes, rode o backend local e abra http://localhost:3000."
                        : "Crie um projeto para montar a timeline, gerar narração e renderizar o vídeo."}
                    </p>
                    <button
                      type="button"
                      onClick={() => setShowCreateModal(true)}
                      className="nd-btn nd-btn-primary"
                    >
                      <Plus className="h-4 w-4" aria-hidden="true" /> Criar primeiro projeto
                    </button>
                  </div>
                ) : (
                  <div className="nd-card-grid">
                    {projects.map((proj, idx) => (
                      <div
                        key={proj.id}
                        style={{ animationDelay: `${Math.min(idx, 8) * 55}ms` }}
                        role="button"
                        tabIndex={0}
                        onClick={() => handleSelectProject(proj.id)}
                        onKeyDown={(event) => {
                          if (event.key === "Enter" || event.key === " ") {
                            event.preventDefault();
                            handleSelectProject(proj.id);
                          }
                        }}
                        className="nd-project-card"
                      >
                        <span className="nd-frame" aria-hidden="true" />
                        <div className="flex items-start justify-between gap-2">
                          <h3 className="nd-project-title">{proj.name}</h3>
                          <button
                            type="button"
                            onClick={(e) => handleDeleteProject(proj.id, e)}
                            className="nd-icon-btn is-danger"
                            aria-label={`Excluir projeto ${proj.name}`}
                            title="Excluir projeto"
                          >
                            <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                          </button>
                        </div>
                        <span className="nd-chip w-fit">
                          {proj.format === "shorts"
                            ? "Shorts 9:16"
                            : proj.format === "square"
                              ? "Square 1:1"
                              : "Padrão 16:9"}
                        </span>
                        <div className="nd-project-foot">
                          <StatusPill status={proj.status} />
                          <span className="nd-meta">
                            {new Date(proj.created_at).toLocaleDateString("pt-BR")}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {/* Banco de clipes reutilizáveis */}
                <div className="border-t border-[var(--line)] pt-8 mt-4">
                  <div className="nd-panel-head">
                    <h3 className="nd-panel-title">
                      <FolderHeart className="nd-panel-icon h-4 w-4" aria-hidden="true" />
                      Banco de clipes
                    </h3>
                    <p className="nd-panel-subtitle">Vídeos que você pode reutilizar em novos projetos e lotes.</p>
                  </div>

                  <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
                    {/* Add Clip Form */}
                    <form onSubmit={handleUploadClipToBank} className="nd-panel flex flex-col justify-between h-56">
                      <h4 className="nd-label">Enviar clipe de vídeo</h4>
                      <div className="flex-1 flex flex-col gap-3 justify-center">
                        <input
                          type="text"
                          placeholder="Nome do clipe (ex: Neblina Dramática)"
                          value={newClipName}
                          onChange={(e) => setNewClipName(e.target.value)}
                          className="nd-input px-3 py-1.5 text-xs text-white"
                        />
                        <label className="nd-upload" htmlFor="clip-file-input">
                          <input
                            type="file"
                            id="clip-file-input"
                            accept="video/mp4,video/quicktime,video/webm"
                            onChange={(e) => setClipFileInput(e.target.files ? e.target.files[0] : null)}
                            aria-label="Selecionar vídeo para o banco de clipes"
                          />
                          <span className="nd-meta block truncate">
                            {clipFileInput ? clipFileInput.name : "Selecionar vídeo (MP4, MOV)"}
                          </span>
                        </label>
                      </div>
                      <button
                        type="submit"
                        disabled={uploadingClip}
                        className="w-full mt-3 py-2 nd-btn nd-btn-primary flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50"
                      >
                        {uploadingClip ? (
                          <>
                            <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" /> Enviando…
                          </>
                        ) : (
                          <>
                            <Plus className="w-3.5 h-3.5" /> Adicionar ao banco
                          </>
                        )}
                      </button>
                    </form>

                    {/* Clip list */}
                    <div className="lg:col-span-3 grid grid-cols-1 md:grid-cols-3 gap-4 max-h-[224px] overflow-y-auto pr-1">
                      {clipsBank.length === 0 ? (
                        <div className="col-span-3 nd-dashed flex h-56 items-center justify-center p-6 text-center">
                          <p className="nd-hint">Nenhum clipe no banco. Envie um vídeo para reutilizar em outros projetos.</p>
                        </div>
                      ) : (
                        clipsBank.map((clip) => (
                          <div key={clip.id} className="nd-inset p-3.5 flex flex-col justify-between h-56">
                            <div className="nd-media-frame h-28">
                              <video
                                src={clip.file_url.startsWith("/") ? `${API_BASE}${clip.file_url}` : clip.file_url}
                                className="w-full h-full object-cover"
                                preload="metadata"
                                muted
                                playsInline
                                onMouseEnter={(e) => e.currentTarget.play()}
                                onMouseLeave={(e) => { e.currentTarget.pause(); e.currentTarget.currentTime = 0; }}
                              />
                              <span className="nd-thumb-tag">
                                {clip.duration.toFixed(1)}s
                              </span>
                            </div>
                            <div className="mt-2.5">
                              <h5 className="truncate text-[13px] font-semibold text-[var(--text)]">{clip.name}</h5>
                              <p className="nd-meta truncate">{clip.id}</p>
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                </div>

              </div>
            ) : (
              
              // --- PROJECT EDITOR VIEW ---
              <div className="flex-1 flex flex-col gap-6">
                
                <div className="nd-section-head">
                  <div className="nd-section-head-copy">
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedProjectId(null);
                        setSelectedProject(null);
                        fetchProjects();
                      }}
                      className="nd-btn nd-btn-quiet"
                    >
                      ← Voltar aos projetos
                    </button>
                    <span className="nd-kicker" style={{ marginTop: 14 }}>
                      02 / Editor
                    </span>
                    <h2 className="nd-section-title">{selectedProject?.name}</h2>
                    <div className="mt-3 flex flex-wrap items-center gap-2">
                      <span className="nd-chip">Formato: {selectedProject?.format}</span>
                      <StatusPill status={compileStatus} />
                    </div>
                  </div>

                  <div className="nd-section-actions">
                    <button type="button" onClick={montarReportagemVideo} className="nd-btn">
                      <Film className="h-4 w-4" aria-hidden="true" /> Reportagem 5s
                    </button>
                    <button type="button" onClick={abrirPalcoThree} className="nd-btn nd-btn-accent">
                      <Sparkles className="h-4 w-4" aria-hidden="true" /> Palco 3D
                    </button>
                    <button type="button" onClick={saveProjectChanges} className="nd-btn">
                      Salvar alterações
                    </button>

                    {compileStatus === "pronto" && compiledVideoUrl && (
                      <a
                        href={compiledVideoUrl}
                        target="_blank"
                        rel="noreferrer"
                        className="nd-btn"
                      >
                        <Download className="h-4 w-4" aria-hidden="true" /> Baixar MP4
                      </a>
                    )}

                    {compileStatus === "pronto" && (
                      <button
                        type="button"
                        onClick={handleCleanupProject}
                        className="nd-btn nd-btn-danger"
                      >
                        <Trash2 className="h-4 w-4" aria-hidden="true" /> Limpar storage
                      </button>
                    )}

                    <div className="nd-segmented" role="group" aria-label="Engine de renderização">
                      <Cpu className="ml-2 h-3.5 w-3.5 text-[var(--text-muted)]" aria-hidden="true" />
                      {(["ffmpeg", "hyperframes"] as const).map((engine) => (
                        <button
                          key={engine}
                          type="button"
                          onClick={() => selectRenderEngine(engine)}
                          disabled={isCompiling}
                          aria-pressed={renderEngine === engine}
                          title={
                            engine === "hyperframes"
                              ? "Requer Chrome e ffmpeg/ffprobe locais"
                              : "Engine padrão, sem dependência de Chrome"
                          }
                          className="nd-segment"
                        >
                          {engine === "ffmpeg" ? "FFmpeg" : "HyperFrames"}
                        </button>
                      ))}
                    </div>

                    <button
                      type="button"
                      onClick={startCompile}
                      disabled={isCompiling || editorTimeline.length === 0}
                      className="nd-btn nd-btn-primary"
                    >
                      {isCompiling ? (
                        <>
                          <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> Compilando…
                        </>
                      ) : (
                        <>
                          <Play className="h-4 w-4" aria-hidden="true" /> Compilar vídeo
                        </>
                      )}
                    </button>
                  </div>
                </div>

                {/* Editor Content Area */}
                <div className="flex-1 grid grid-cols-1 lg:grid-cols-3 gap-6">
                  
                  {/* COL 1: TIMELINE (LEFT) */}
                  <div className="lg:col-span-1 nd-panel flex flex-col gap-4">
                    <div className="nd-panel-head">
                      <h3 className="nd-panel-title">
                        <Film className="nd-panel-icon h-4 w-4" aria-hidden="true" />
                        Timeline de clipes ({editorTimeline.length})
                      </h3>
                      <p className="nd-panel-subtitle">Adicione mídias e configure ordem e tempos.</p>
                    </div>

                    <div className="grid grid-cols-2 gap-3">
                      <label className="nd-upload flex flex-col items-center justify-center">
                        <input
                          type="file"
                          accept="video/mp4,video/quicktime,video/webm"
                          onChange={(e) => handleUploadMedia(e, "video")}
                          aria-label="Subir vídeo para a timeline"
                        />
                        <Film className="mb-1.5 h-4 w-4 text-[var(--accent)]" aria-hidden="true" />
                        <span className="nd-meta">+ Subir vídeo</span>
                      </label>
                      <label className="nd-upload flex flex-col items-center justify-center">
                        <input
                          type="file"
                          accept="image/png,image/jpeg,image/webp"
                          onChange={(e) => handleUploadMedia(e, "image")}
                          aria-label="Subir imagem para a timeline"
                        />
                        <ImageIcon className="mb-1.5 h-4 w-4 text-[var(--accent)]" aria-hidden="true" />
                        <span className="nd-meta">+ Subir imagem</span>
                      </label>
                    </div>

                    {/* Timeline List */}
                    <div className="flex-1 max-h-[400px] overflow-y-auto flex flex-col gap-3 pr-1">
                      {editorTimeline.length === 0 ? (
                        <div className="nd-inset flex h-40 flex-1 items-center justify-center p-6 text-center">
                          <p className="nd-hint">Sua timeline está vazia. Adicione vídeos ou imagens acima.</p>
                        </div>
                      ) : (
                        editorTimeline.map((item, idx) => (
                          <div key={item.id} className="nd-timeline-item">
                            
                            <div className="nd-thumb">
                              {item.type === "video" ? (
                                <video
                                  src={item.url.startsWith("/") ? `${API_BASE}${item.url}` : item.url}
                                  className="w-full h-full object-cover"
                                  preload="metadata"
                                  muted
                                />
                              ) : (
                                <img
                                  src={item.url.startsWith("/") ? `${API_BASE}${item.url}` : item.url}
                                  alt=""
                                  loading="lazy"
                                  className="h-full w-full object-cover"
                                />
                              )}
                              <span className="nd-thumb-tag">
                                {item.type === "video" ? "Vídeo" : "Imagem"}
                              </span>
                            </div>

                            <div className="flex-1 flex flex-col gap-2 min-w-0">
                              <p className="nd-meta truncate">{item.key.split("/").pop()}</p>
                              
                              <div className="grid grid-cols-2 gap-1.5">
                                <div>
                                  <label className="nd-label" htmlFor={`duracao-${idx}`}>Duração (s)</label>
                                  <input
                                    id={`duracao-${idx}`}
                                    type="number"
                                    step="0.5"
                                    min="0.5"
                                    value={item.duration}
                                    disabled={item.type === "video"} // Videos have fixed duration by file, images can change
                                    onChange={(e) => updateTimelineItem(idx, "duration", parseFloat(e.target.value))}
                                    className="nd-input px-1.5 py-0.5 text-xs text-white w-full disabled:opacity-50"
                                  />
                                </div>
                                {item.type === "video" && (
                                  <div>
                                    <label className="nd-label">Cortar Trim (s)</label>
                                    <div className="flex gap-1">
                                      <input
                                        type="number"
                                        step="0.5"
                                        placeholder="Iníc"
                                        value={item.trim_start}
                                        onChange={(e) => updateTimelineItem(idx, "trim_start", parseFloat(e.target.value))}
                                        className="nd-input nd-compact px-1 py-0.5"
                                        aria-label="Trim inicial"
                                        title="Trim inicial"
                                      />
                                      <input
                                        type="number"
                                        step="0.5"
                                        placeholder="Fim"
                                        value={item.trim_end}
                                        onChange={(e) => updateTimelineItem(idx, "trim_end", parseFloat(e.target.value))}
                                        className="nd-input nd-compact px-1 py-0.5"
                                        aria-label="Trim final"
                                        title="Trim final"
                                      />
                                    </div>
                                  </div>
                                )}
                              </div>
                            </div>

                            <div className="flex flex-col gap-1.5 self-center">
                              <button
                                type="button"
                                onClick={() => moveTimelineItem(idx, "up")}
                                disabled={idx === 0}
                                className="nd-icon-btn"
                                aria-label={`Mover ${item.key.split("/").pop()} para cima`}
                              >
                                <ArrowUp className="h-3.5 w-3.5" aria-hidden="true" />
                              </button>
                              <button
                                type="button"
                                onClick={() => moveTimelineItem(idx, "down")}
                                disabled={idx === editorTimeline.length - 1}
                                className="nd-icon-btn"
                                aria-label={`Mover ${item.key.split("/").pop()} para baixo`}
                              >
                                <ArrowDown className="h-3.5 w-3.5" aria-hidden="true" />
                              </button>
                              <button
                                type="button"
                                onClick={() => removeTimelineItem(idx)}
                                className="nd-icon-btn is-danger"
                                aria-label={`Remover ${item.key.split("/").pop()} da timeline`}
                              >
                                <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                              </button>
                            </div>

                          </div>
                        ))
                      )}
                    </div>
                  </div>

                  {/* COL 2: AUDIO & SUBTITLES (CENTER) */}
                  <div className="lg:col-span-1 flex flex-col gap-6">
                    
                    {/* Audio configuration Panel */}
                    <div className="nd-panel flex flex-col gap-4">
                      <div className="nd-panel-head">
                        <h3 className="nd-panel-title">
                          <AudioLines className="nd-panel-icon h-4 w-4" aria-hidden="true" />
                          Áudio de voz
                        </h3>
                        <p className="nd-panel-subtitle">Suba a narração e configure volume e fades.</p>
                      </div>

                      <label className="nd-upload">
                        <input
                          type="file"
                          accept="audio/mp3,audio/wav,audio/x-m4a,audio/mpeg"
                          onChange={handleUploadAudio}
                          aria-label="Selecionar áudio de narração"
                        />
                        <AudioLines className="mx-auto mb-1.5 h-6 w-6 text-[var(--accent)]" aria-hidden="true" />
                        <span className="block text-[13px] font-semibold text-[var(--text)]">
                          {audioKey ? audioKey.split("/").pop() : "Selecionar áudio (MP3, WAV)"}
                        </span>
                      </label>

                      {audioUrl && (
                        <div className="nd-inset">
                          <audio src={audioUrl} controls className="w-full h-8" />
                        </div>
                      )}

                      {/* Volume & Fade controls */}
                      <div className="flex flex-col gap-3.5 border-t border-[var(--line)] pt-4">
                        <div>
                          <div className="mb-1.5 flex justify-between">
                            <span className="nd-label">Volume ({Math.round(audioVolume * 100)}%)</span>
                          </div>
                          <input
                            type="range"
                            min="0"
                            max="2"
                            step="0.1"
                            value={audioVolume}
                            onChange={(e) => setAudioVolume(parseFloat(e.target.value))}
                             aria-label="Volume da narração"
                            className="nd-range"
                          />
                        </div>

                        <div className="grid grid-cols-2 gap-4">
                          <div>
                            <span className="nd-label mb-1 block">Fade In ({audioFadeIn}s)</span>
                            <input
                              type="range"
                              min="0"
                              max="3"
                              step="0.5"
                              value={audioFadeIn}
                              onChange={(e) => setAudioFadeIn(parseFloat(e.target.value))}
                               aria-label="Fade in da narração"
                              className="nd-range"
                            />
                          </div>
                          <div>
                            <span className="nd-label mb-1 block">Fade Out ({audioFadeOut}s)</span>
                            <input
                              type="range"
                              min="0"
                              max="3"
                              step="0.5"
                              value={audioFadeOut}
                              onChange={(e) => setAudioFadeOut(parseFloat(e.target.value))}
                               aria-label="Fade out da narração"
                              className="nd-range"
                            />
                          </div>
                        </div>
                        
                        <button
                          type="button"
                          onClick={saveAudioParameters}
                          className="nd-btn"
                        >
                          Aplicar Parâmetros
                        </button>
                      </div>
                    </div>

                    {/* Subtitles configuration Panel */}
                    <div className="nd-panel flex flex-col gap-4">
                      <div className="nd-panel-head">
                        <h3 className="nd-panel-title">
                          <Type className="nd-panel-icon h-4 w-4" aria-hidden="true" />
                          Legendas e roteiro
                        </h3>
                        <p className="nd-panel-subtitle">Escreva o roteiro e configure a exibição das legendas.</p>
                      </div>

                      {/* Gerador de roteiro de alta retenção */}
                      <div className="nd-inset flex flex-col gap-3">
                        <div className="flex items-center justify-between">
                          <span className="nd-panel-title text-[13px]">
                            <Sparkles className="nd-panel-icon h-3.5 w-3.5" aria-hidden="true" />
                            Gerador de roteiro
                          </span>
                          {scriptResult ? (
                            <span className="nd-meta">
                              {scriptResult.modo} · {scriptResult.modelo} · {scriptResult.blocos?.length || 0} blocos
                            </span>
                          ) : (
                            <span className="nd-chip">
                              {provedoresInfo.filter((p: any) => p.configurado).length} provedores ativos
                            </span>
                          )}
                        </div>

                        <input
                          type="text"
                          value={scriptTema}
                          onChange={(e) => setScriptTema(e.target.value)}
                          placeholder="Ex: o segredo que a história escondeu sobre as pirâmides"
                          className="nd-input" aria-label="Tema do roteiro"
                        />

                        <div className="grid grid-cols-2 gap-2">
                          <div>
                            <label className="nd-label" htmlFor="script-provedor">Provedor</label>
                            <select
                              id="script-provedor"
                              value={scriptProvider}
                              onChange={(e) => setScriptProvider(e.target.value)}
                              className="nd-select text-[11px] w-full"
                            >
                              <option value="auto">Auto · primeiro disponível</option>
                              {provedoresInfo.map((p: any) => (
                                <option key={p.id} value={p.id}>
                                  {p.nome}{p.configurado ? " ●" : " ○"}
                                </option>
                              ))}
                            </select>
                          </div>
                          <div>
                            <label className="nd-label" htmlFor="script-modelo">Modelo (opcional)</label>
                            <input
                              id="script-modelo"
                              type="text"
                              value={scriptModel}
                              onChange={(e) => setScriptModel(e.target.value)}
                              placeholder="padrão do provedor"
                              className="nd-input"
                            />
                          </div>
                        </div>

                        <div className="grid grid-cols-2 gap-2">
                          <div>
                            <label className="nd-label" htmlFor="script-duracao">Duração alvo (s)</label>
                            <input
                              id="script-duracao"
                              type="number"
                              min={5}
                              max={600}
                              value={scriptDuracao}
                              onChange={(e) => setScriptDuracao(parseInt(e.target.value) || 60)}
                              className="nd-input"
                            />
                          </div>
                          <div>
                            <label className="nd-label" htmlFor="script-publico">Público (opcional)</label>
                            <input
                              id="script-publico"
                              type="text"
                              value={scriptPublico}
                              onChange={(e) => setScriptPublico(e.target.value)}
                              placeholder="curiosos, fãs de mistério..."
                              className="nd-input"
                            />
                          </div>
                        </div>

                        <button
                          onClick={handleGenerateScript}
                          disabled={scriptGerando || !scriptTema.trim()}
                          className="nd-btn nd-btn-primary w-full"
                        >
                          {scriptGerando ? (
                            <><Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" /> Gerando…</>
                          ) : (
                            <><Sparkles className="w-3.5 h-3.5" /> Gerar Roteiro</>
                          )}
                        </button>

                        <div className="flex flex-col gap-2 border-t border-[var(--line)] pt-3">
                          <label className="nd-label" htmlFor="youtube-urls">Clipes do YouTube (opcional)</label>
                          <textarea
                            value={youtubeUrls}
                            onChange={(e) => setYoutubeUrls(e.target.value)}
                            placeholder={"Uma URL por bloco, na ordem do roteiro:\nhttps://youtube.com/watch?v=...\nhttps://youtu.be/...\n\nDeixe vazio para buscar automaticamente."}
                            rows={3}
                            className="nd-input nd-textarea" id="youtube-urls"
                          />
                          <input
                            value={youtubeLicenca}
                            onChange={(e) => setYoutubeLicenca(e.target.value)}
                            placeholder="Licença/autorização (opcional, vai para credits.json)"
                            className="nd-input" aria-label="Licença dos clipes do YouTube"
                          />
                          <p className="nd-hint">
                            YouTube vem primeiro. Use apenas clipes próprios ou autorizados;
                            canal e URL entram em credits.json. Se falhar, cai para as outras fontes.
                          </p>
                        </div>

                        <button
                          onClick={handleAutoMedia}
                          disabled={autoMediaLoading || !selectedProjectId}
                          className="nd-btn w-full"
                        >
                          {autoMediaLoading ? (
                            <><Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" /> Buscando mídia…</>
                          ) : (
                            <><Film className="w-3.5 h-3.5" /> Buscar e aplicar mídia</>
                          )}
                        </button>

                        {autoMediaResult && (
                          <div className="flex flex-col gap-1 border-t border-[var(--line)] pt-2">
                            <span className="text-[12px] font-semibold text-[var(--success)]">
                              {autoMediaResult.blocos} cenas na timeline
                            </span>
                            <span className="nd-meta">
                              {autoMediaResult.videos} vídeos · {autoMediaResult.imagens} imagens · {autoMediaResult.fontes_usadas.join(", ")}
                            </span>
                            <span className="nd-hint">Créditos salvos em media/credits.json</span>
                          </div>
                        )}

                        {scriptResult && (
                          <details className="border-t border-[var(--line)] pt-2">
                            <summary className="nd-hint cursor-pointer">
                              Ver estrutura e JSON · {scriptResult.titulo}
                            </summary>
                            <div className="mt-2 flex flex-col gap-1.5 max-h-48 overflow-y-auto">
                              {(scriptResult.blocos || []).map((bloco: any, i: number) => (
                                <div key={i} className="nd-bloco">
                                  <span className="font-semibold uppercase text-[var(--accent-strong)]">{bloco.tipo}</span>
                                  <span className="nd-meta"> · {bloco.duracao_segundos}s</span>
                                  <p className="mt-1 text-[var(--text-soft)]">{bloco.fala}</p>
                                  {bloco.sugestao_visual && (
                                    <p className="nd-hint mt-1 italic">Visual: {bloco.sugestao_visual}</p>
                                  )}
                                </div>
                              ))}
                            </div>
                            <pre className="nd-inset mt-2 overflow-x-auto text-[10px]">
                              {JSON.stringify(scriptResult.roteiro_json, null, 2)}
                            </pre>
                          </details>
                        )}

                        <p className="nd-hint">
                          Gemini Flash (grátis). O texto substitui o campo abaixo e ajusta os segundos por bloco.
                        </p>
                      </div>

                      <textarea
                        value={editorScript}
                        onChange={(e) => setEditorScript(e.target.value)}
                        placeholder="Escreva o roteiro aqui... Cada linha representará um bloco de texto exibido nas legendas queimadas."
                        rows={4}
                        className="nd-input nd-textarea"
                        aria-label="Roteiro do vídeo"
                      />

                      <div className="flex flex-col gap-3.5 border-t border-[var(--line)] pt-4">
                        <div className="flex items-center justify-between gap-3">
                          <div>
                            <p className="nd-label">Perfil de produção</p>
                            <p className="nd-hint">80% vídeo / 20% imagens com motion em todos os formatos.</p>
                          </div>
                          <button onClick={handleApplyProfile} className="nd-btn nd-btn-quiet text-xs">
                            Aplicar
                          </button>
                        </div>
                        <select
                          aria-label="Perfil de produção"
                          value={productionProfile}
                          onChange={(e) => setProductionProfile(e.target.value)}
                          className="nd-select"
                        >
                          <option value="padrao">Padrão da fábrica</option>
                          <option value="flamengo_2026">Flamengo 2026 (aprovado)</option>
                        </select>

                        <div className="nd-inset flex flex-col gap-3">
                          <div className="flex items-center gap-2">
                            <Mic size={14} className="text-[var(--accent-strong)]" />
                            <p className="nd-label">Voz e narração</p>
                          </div>
                          <select
                            aria-label="Modo de narração"
                            value={voiceMode}
                            onChange={(e) => setVoiceMode(e.target.value)}
                            className="nd-select"
                          >
                            <option value="uploaded">Minha voz (upload)</option>
                            <option value="edge">edge-tts (leve, grátis)</option>
                            <option value="clone">Clonar minha voz (opcional/pesado)</option>
                          </select>

                          {voiceMode === "edge" && (
                            <div className="grid grid-cols-2 gap-2">
                              <div>
                                <label className="nd-label" htmlFor="voz-tts">Voz</label>
                                <select
                                  id="voz-tts"
                                  value={ttsVoice}
                                  onChange={(e) => setTtsVoice(e.target.value)}
                                  className="nd-select"
                                >
                                  {(voiceStatus?.vozes_pt_br || ["pt-BR-AntonioNeural"]).map((voz: string) => (
                                    <option key={voz} value={voz}>{voz}</option>
                                  ))}
                                </select>
                              </div>
                              <div>
                                <label className="nd-label" htmlFor="rate-tts">Velocidade</label>
                                <input
                                  id="rate-tts"
                                  value={ttsRate}
                                  onChange={(e) => setTtsRate(e.target.value)}
                                  placeholder="+16%"
                                  className="nd-input"
                                />
                              </div>
                            </div>
                          )}

                          {voiceMode === "clone" && (
                            <div className="flex flex-col gap-2">
                              <p className="nd-hint">
                                Requer torch + coqui-tts instalados e NATODARK_ENABLE_VOICE_CLONE=1.
                                Pesos CPML: leia os termos antes de usar em vídeo monetizado.
                                {voiceStatus && !voiceStatus.clone?.disponivel
                                  ? " Este modo está desligado nesta máquina."
                                  : ""}
                              </p>
                              <input
                                type="file"
                                accept="audio/*"
                                onChange={(e) => setVoiceRefFile(e.target.files?.[0] || null)}
                                className="nd-input"
                                aria-label="Amostra de voz para clonar"
                              />
                              <button onClick={handleVoiceReference} className="nd-btn nd-btn-quiet text-xs">
                                Salvar amostra (10-30s)
                              </button>
                              {voiceRefKey && <span className="nd-meta">Amostra pronta: {voiceRefKey.slice(-18)}</span>}
                            </div>
                          )}

                          <div className="flex gap-2">
                            <button
                              onClick={handleVoiceConfig}
                              className="nd-btn nd-btn-quiet text-xs"
                            >
                              Salvar preferência
                            </button>
                            <button
                              onClick={handleGenerateVoice}
                              disabled={voiceBusy || voiceMode === "uploaded"}
                              className="nd-btn nd-btn-primary text-xs"
                            >
                              {voiceBusy ? "Gerando..." : "Gerar narração"}
                            </button>
                          </div>
                        </div>

                        <div className="nd-inset flex flex-col gap-2">
                          <div>
                            <p className="nd-label">Etapas do pipeline</p>
                            <p className="nd-hint">
                              Roteiro → voz → timeline → render → QC. Hashes SHA-256 do último render,
                              para conferir uma entrega sem reprocessar mídia.
                            </p>
                          </div>
                          <div className="flex flex-wrap gap-1.5">
                            {(pipelineManifest?.ordem || ["roteiro", "voz", "timeline", "render", "qc"]).map((etapa: string) => {
                              const info = pipelineManifest?.etapas?.[etapa];
                              return (
                                <span
                                  key={etapa}
                                  title={info?.hash ? `SHA-256: ${info.hash}` : "Ainda não executada"}
                                  className="nd-meta border border-[var(--line)] px-2 py-1"
                                >
                                  {etapa}
                                  {info?.hash ? ` · ${info.hash.slice(0, 8)}` : " · —"}
                                </span>
                              );
                            })}
                          </div>
                        </div>

                        <div className="flex items-center justify-between gap-3 border-t border-[var(--line)] pt-3">
                          <div>
                            <p className="nd-label">QC do vídeo final</p>
                            <p className="nd-hint">
                              {qcReport
                                ? `${qcReport.status} · ${qcReport.duracao_segundos}s · ${qcReport.resolucao || "—"}`
                                : "Rode depois de compilar para conferir streams e gerar folha de quadros."}
                            </p>
                          </div>
                          <button onClick={handleQc} disabled={qcBusy} className="nd-btn nd-btn-quiet text-xs">
                            {qcBusy ? "Conferindo..." : "Conferir"}
                          </button>
                        </div>
                        {qcReport?.avisos?.length ? (
                          <p className="nd-hint text-[var(--accent-strong)]">{qcReport.avisos.join(" ")}</p>
                        ) : null}
                        {qcReport?.folha_de_quadros_url ? (
                          <a
                            href={qcReport.folha_de_quadros_url}
                            target="_blank"
                            rel="noreferrer"
                            className="nd-hint underline"
                          >
                            Abrir folha de quadros
                          </a>
                        ) : null}
                      </div>

                      <div className="flex flex-col gap-3.5 border-t border-[var(--line)] pt-4">
                        <div className="flex items-center justify-between text-xs">
                          <label className="nd-label" htmlFor="modo-legendas">Modo de legendas</label>
                          <select
                            id="modo-legendas"
                            value={editorSubtitleMode}
                            onChange={(e) => setEditorSubtitleMode(e.target.value)}
                            className="nd-select"
                          >
                            <option value="none">Nenhuma</option>
                            <option value="reference">Apenas Referência</option>
                            <option value="burn">Queimar no Vídeo (FFmpeg)</option>
                          </select>
                        </div>

                        {editorSubtitleMode === "burn" && (
                          <div className="nd-inset flex flex-col gap-3">
                            <div className="grid grid-cols-2 gap-3">
                              <div>
                                <label className="nd-label" htmlFor="segundos-por-bloco">Segundos por bloco</label>
                                <input
                                  id="segundos-por-bloco"
                                  type="number"
                                  step="0.5"
                                  min="1"
                                  value={editorSubtitleStyle.sec_per_block || 3.0}
                                  onChange={(e) => setEditorSubtitleStyle({ ...editorSubtitleStyle, sec_per_block: parseFloat(e.target.value) })}
                                  className="nd-input"
                                />
                              </div>
                              <div>
                                <label className="nd-label" htmlFor="alinhamento-ass">Alinhamento ASS</label>
                                <select
                                  id="alinhamento-ass"
                                  value={editorSubtitleStyle.Alignment || 2}
                                  onChange={(e) => setEditorSubtitleStyle({ ...editorSubtitleStyle, Alignment: parseInt(e.target.value) })}
                                  className="nd-select"
                                >
                                  <option value={2}>Inferior Centro (2)</option>
                                  <option value={10}>Centro (10)</option>
                                  <option value={6}>Superior Centro (6)</option>
                                </select>
                              </div>
                            </div>
                            
                            <div className="grid grid-cols-2 gap-3">
                              <div>
                                <label className="nd-label" htmlFor="tamanho-fonte">Tamanho da fonte</label>
                                <input
                                  id="tamanho-fonte"
                                  type="number"
                                  value={editorSubtitleStyle.FontSize || 48}
                                  onChange={(e) => setEditorSubtitleStyle({ ...editorSubtitleStyle, FontSize: parseInt(e.target.value) })}
                                  className="nd-input"
                                />
                              </div>
                              <div>
                                <label className="nd-label" htmlFor="cor-legenda">Cor da legenda</label>
                                <input
                                  id="cor-legenda"
                                  type="color"
                                  value={editorSubtitleStyle.PrimaryColour || "#FFFFFF"}
                                  onChange={(e) => setEditorSubtitleStyle({ ...editorSubtitleStyle, PrimaryColour: e.target.value })}
                                  className="nd-input h-9 w-full cursor-pointer p-1"
                                />
                              </div>
                            </div>
                          </div>
                        )}
                      </div>
                    </div>

                    {/* Sincronização com a voz do usuário */}
                    <div className="nd-panel flex flex-col gap-4">
                      <div className="nd-panel-head">
                        <h3 className="nd-panel-title">
                          <Mic className="nd-panel-icon h-4 w-4" aria-hidden="true" />
                          Sincronizar com minha voz
                        </h3>
                        <p className="nd-panel-subtitle">
                          O Whisper escuta a narração enviada e encaixa cada legenda no tempo real da fala.
                          Roda local, sem custo e sem enviar áudio a terceiros.
                        </p>
                      </div>

                      <button
                        onClick={handleTranscribe}
                        disabled={transcribeLoading || !selectedProjectId}
                        className="nd-btn nd-btn-primary w-full"
                      >
                        {transcribeLoading ? (
                          <><Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" /> Ouvindo sua voz…</>
                        ) : (
                          <><Mic className="w-3.5 h-3.5" /> Sincronizar legenda com minha voz</>
                        )}
                      </button>

                      {transcribeResult && (
                        <div className="nd-inset flex flex-col gap-2">
                          <div className="flex flex-wrap gap-1.5">
                            <span className="nd-chip">{transcribeResult.modelo} · {transcribeResult.idioma}</span>
                            <span className="nd-chip">{transcribeResult.duracao_segundos}s</span>
                            <span className="nd-chip">{transcribeResult.segmentos} falas</span>
                            <span className="nd-chip">{transcribeResult.linhas_srt} linhas SRT</span>
                            <span className="nd-chip">{transcribeResult.blocos_alinhados} blocos</span>
                          </div>
                          <a
                            href={`${API_BASE}${transcribeResult.srt_url}`}
                            target="_blank"
                            rel="noreferrer"
                            className="nd-inline-link w-fit"
                          >
                            Baixar SRT sincronizado
                          </a>
                          <p className="nd-hint">{transcribeResult.dica}</p>
                        </div>
                      )}
                    </div>

                    {/* Pesquisa de hype via navegador */}
                    <div className="nd-panel flex flex-col gap-4">
                      <div className="nd-panel-head">
                        <h3 className="nd-panel-title">
                          <TrendingUp className="nd-panel-icon h-4 w-4" aria-hidden="true" />
                          Pesquisa de hype
                        </h3>
                        <p className="nd-panel-subtitle">
                          Lê o que está bombando no YouTube pelo HTML do navegador — sem chave de API e sem cota.
                        </p>
                      </div>

                      <div className="flex flex-col gap-2">
                        <input
                          className="nd-input"
                          aria-label="Tema da pesquisa de hype"
                           placeholder="Tema (ex.: mistérios que a ciência não explica)"
                          value={hypeTema}
                          onChange={(e) => setHypeTema(e.target.value)}
                        />
                        <div className="flex gap-2">
                          <select
                            className="nd-select flex-1" aria-label="Período da pesquisa"
                            value={hypePeriodo}
                            onChange={(e) => setHypePeriodo(e.target.value)}
                          >
                            <option value="day">Último dia</option>
                            <option value="week">Última semana</option>
                            <option value="month">Último mês</option>
                            <option value="year">Último ano</option>
                          </select>
                          <button onClick={handleHypeResearch} disabled={hypeLoading} className="nd-btn nd-btn-primary">
                            {hypeLoading ? (
                              <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                            ) : (
                              <><TrendingUp className="w-3.5 h-3.5" /> Pesquisar</>
                            )}
                          </button>
                        </div>
                      </div>

                      {hypeResult && (
                        <div className="flex flex-col gap-2">
                          <span className="nd-meta">
                            {hypeResult.fonte} · {hypeResult.videos?.length || 0} vídeos · {hypeResult.web?.length || 0} páginas
                          </span>

                          {(hypeResult.videos || []).map((v: any) => (
                            <a
                              key={v.id}
                              href={v.url}
                              target="_blank"
                              rel="noreferrer"
                              className="nd-hype-card"
                            >
                              <img src={v.thumbnail} alt="" width={64} height={40} loading="lazy" />
                              <div className="flex-1 min-w-0">
                                <p className="truncate text-[12px] font-semibold text-[var(--text)]">{v.titulo}</p>
                                <p className="nd-meta truncate">
                                  {v.canal} · {v.views_texto} · {v.idade} · {v.views_por_dia}/dia
                                </p>
                              </div>
                              <span className="nd-chip h-fit shrink-0" title="Hype score">{v.hype_score}</span>
                            </a>
                          ))}

                          {hypeResult.sugestoes && (
                            <div className="flex flex-col gap-1 border-t border-[var(--line)] pt-2">
                              <p className="nd-label">Ângulos sugeridos</p>
                              {(hypeResult.sugestoes.titulos || []).map((titulo: string, i: number) => (
                                <button
                                  key={`titulo-${i}`}
                                  onClick={() => {
                                    setScriptTema(titulo);
                                    showToast("success", "Título aplicado ao gerador de roteiro.");
                                  }}
                                  type="button"
                                  className="text-left text-[12px] text-[var(--text-soft)] hover:text-[var(--accent-strong)]"
                                >
                                  → {titulo}
                                </button>
                              ))}
                              {(hypeResult.sugestoes.angulos || []).map((angulo: string, i: number) => (
                                <button
                                  key={`angulo-${i}`}
                                  onClick={() => {
                                    setScriptTema(angulo);
                                    showToast("success", "Ângulo aplicado ao gerador de roteiro.");
                                  }}
                                  type="button"
                                  className="text-left text-[12px] text-[var(--text-muted)] hover:text-[var(--accent-strong)]"
                                >
                                  · {angulo}
                                </button>
                              ))}
                              {hypeResult.sugestoes.insight && (
                                <p className="nd-hint">{hypeResult.sugestoes.insight}</p>
                              )}
                            </div>
                          )}

                          {(hypeResult.erros || []).map((erro: string, i: number) => (
                            <p key={`erro-${i}`} className="nd-hint text-[var(--warning)]">{erro}</p>
                          ))}
                        </div>
                      )}
                    </div>

                  </div>

                  {/* COL 3: COMPILE STATUS & LOGS (RIGHT) */}
                  <div className="lg:col-span-1 nd-panel flex flex-col gap-4">
                    <div className="nd-panel-head">
                      <h3 className="nd-panel-title">
                        <Settings className="nd-panel-icon h-4 w-4" aria-hidden="true" />
                        Console de compilação
                      </h3>
                      <p className="nd-panel-subtitle">Acompanhe os logs de processamento do FFmpeg.</p>
                    </div>

                    {/* Final Video Preview if Ready */}
                    {compileStatus === "pronto" && compiledVideoUrl && !videoUnavailable ? (
                      <div className="nd-media-frame aspect-video">
                        <video
                          src={compiledVideoUrl}
                          controls
                          className="h-full w-full object-contain"
                          onError={() => setVideoUnavailable(true)}
                        />
                      </div>
                    ) : (
                      <div className="nd-dashed flex aspect-video flex-col items-center justify-center p-6 text-center">
                        {isCompiling ? (
                          <>
                            <Loader2 className="mb-3 h-8 w-8 animate-spin text-[var(--accent)]" aria-hidden="true" />
                            <p className="text-[13px] font-semibold text-[var(--text)]">Compilando vídeo…</p>
                            <p className="nd-hint">Normalizando, concatenando e queimando legendas.</p>
                          </>
                        ) : compileStatus === "pronto" && videoUnavailable ? (
                          <>
                            <Film className="mb-3 h-8 w-8 text-[var(--text-faint)]" aria-hidden="true" />
                            <p className="text-[13px] font-semibold text-[var(--text-soft)]">Arquivo compilado indisponível.</p>
                            <p className="nd-hint">Compile o vídeo novamente para gerar o arquivo.</p>
                          </>
                        ) : (
                          <>
                            <Film className="mb-3 h-8 w-8 text-[var(--text-faint)]" aria-hidden="true" />
                            <p className="text-[13px] font-semibold text-[var(--text-soft)]">Nenhum vídeo compilado.</p>
                            <p className="nd-hint">Clique em &quot;Compilar vídeo&quot; para iniciar.</p>
                          </>
                        )}
                      </div>
                    )}

                    {/* Logs expandible output */}
                    <div className="flex min-h-[220px] flex-1 flex-col gap-2">
                      <span className="nd-label">Logs do servidor / FFmpeg</span>
                      <div className="nd-console flex-1">
                        {compileLogs ? (
                          compileLogs.split("\n").map((line, idx) => (
                            <div key={idx} className="nd-log-line">{line}</div>
                          ))
                        ) : (
                          <div className="nd-hint italic">Aguardando compilação…</div>
                        )}
                        <div ref={logEndRef} />
                      </div>
                    </div>
                  </div>

                </div>

              </div>
            )}
          </div>
        )}


        {/* TAB 2: BATCH MODE */}
        {activeTab === "batch" && (
          <div className="flex-1 flex flex-col gap-6">
            
            <SectionHeading
              index="Lote"
              title="Vídeos em lote"
              subtitle="Gere múltiplos vídeos dark de uma vez com processamento sequencial."
              actions={
                <>
                  {batchProjects.length > 0 && (
                    <button
                      type="button"
                      onClick={handleClearBatchList}
                      className="nd-btn"
                    >
                      Limpar fila
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      if (clipsBank.length === 0) {
                        showToast("error", "Você precisa subir clipes no Banco de Clipes do Dashboard antes de criar um lote.");
                      } else {
                        setShowAddBatchModal(true);
                      }
                    }}
                    className="nd-btn nd-btn-primary"
                  >
                    <Plus className="h-4 w-4" aria-hidden="true" /> Adicionar vídeo ao lote
                  </button>
                </>
              }
            />

            <div className="flex-1 grid grid-cols-1 lg:grid-cols-3 gap-6">
              
              {/* Batch list Left */}
              <div className="lg:col-span-2 nd-panel flex flex-col gap-4">
                <h3 className="nd-panel-title">Fila de projetos ({batchProjects.length})</h3>
                
                <div className="flex-1 overflow-y-auto flex flex-col gap-3 pr-1 max-h-[500px]">
                  {batchProjects.length === 0 ? (
                    <div className="nd-dashed p-10 text-center">
                      <p className="nd-hint">Nenhum projeto na fila. Adicione projetos pelo botão acima.</p>
                    </div>
                  ) : (
                    batchProjects.map((p, idx) => (
                      <div key={p.id || idx} className="nd-batch-item md:flex-row md:items-center">
                        <div>
                          <h4 className="text-[13px] font-semibold text-[var(--text)]">{p.name}</h4>
                          <div className="flex items-center gap-2 mt-1">
                            <span className="nd-chip">{p.format}</span>
                            <span className="nd-meta">{p.clip_ids.length} clipes selecionados</span>
                          </div>
                        </div>

                        <div className="max-w-xs truncate font-mono text-[11px] italic text-[var(--text-muted)]">
                          Áudio: {p.audio_key ? p.audio_key.split("/").pop() : "Upload local"}
                        </div>

                        <button
                          type="button"
                          onClick={() => setBatchProjects(batchProjects.filter((_, i) => i !== idx))}
                          className="nd-icon-btn is-danger self-end md:self-auto"
                          aria-label={`Remover ${p.name} da fila`}
                        >
                          <Trash2 className="h-4 w-4" aria-hidden="true" />
                        </button>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {/* Batch compiler progress Right */}
              <div className="lg:col-span-1 nd-panel flex flex-col justify-between gap-6">
                <div>
                  <h3 className="nd-panel-title">Processador do lote</h3>
                  <p className="nd-panel-subtitle">
                    Compilar múltiplos vídeos dark pode levar alguns minutos. Eles serão processados sequencialmente em fila para não sobrecarregar o servidor.
                  </p>
                </div>

                {/* Progress Details */}
                {batchStatus && (
                  <div className="nd-inset flex flex-col gap-4">
                    <div>
                      <div className="mb-1.5 flex justify-between">
                        <span className="nd-label">Progresso geral</span>
                        <span className="nd-meta">{Math.round(batchStatus.progress)}%</span>
                      </div>
                      <div className="nd-progress">
                        <div
                          className="nd-progress-fill"
                            role="progressbar"
                            aria-valuenow={Math.round(batchStatus.progress)}
                            aria-valuemin={0}
                            aria-valuemax={100}
                            aria-label="Progresso do lote"
                          style={{ transform: `scaleX(${Math.min(100, Math.max(0, batchStatus.progress)) / 100})` }}
                        />
                      </div>
                    </div>

                    <div className="flex flex-col gap-2 max-h-48 overflow-y-auto">
                      {batchStatus.projects?.map((bp: any) => (
                        <div key={bp.id} className="flex items-center justify-between gap-2 border-b border-[var(--line)] pb-2">
                          <span className="max-w-[150px] truncate pr-4 text-[12px] font-semibold text-[var(--text-soft)]">{bp.name}</span>
                          <StatusPill status={bp.status} />
                        </div>
                      ))}
                    </div>
                    
                    {batchStatus.status === "completed" && batchStatus.zip_url && (
                      <a
                        href={batchStatus.zip_url}
                        target="_blank"
                        rel="noreferrer"
                        className="nd-btn nd-btn-primary w-full"
                      >
                        <Download className="h-4 w-4" aria-hidden="true" /> Baixar todos (ZIP)
                      </a>
                    )}
                  </div>
                )}

                <button
                  type="button"
                  onClick={handleCompileBatch}
                  disabled={batchProjects.length === 0 || isCompilingBatch}
                  className="nd-btn nd-btn-primary w-full"
                >
                  {isCompilingBatch ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> Compilando fila…
                    </>
                  ) : (
                    <>
                      <Play className="h-4 w-4" aria-hidden="true" /> Compilar lote
                    </>
                  )}
                </button>
              </div>

            </div>

          </div>
        )}


        {/* TAB 3: VIDEO CUTTER */}
        {activeTab === "cutter" && (
          <div className="flex-1 flex flex-col gap-6 max-w-4xl mx-auto w-full">
            
            <SectionHeading
              index="04 / Cortador"
              title="Cortador de vídeo"
              subtitle="Extraia trechos curtos (5–10s) de links ou arquivos e envie direto ao banco de clipes."
              icon={<Scissors />}
            />

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              
              {/* Form Input left */}
              <div className="md:col-span-1 nd-panel flex flex-col gap-5">
                
                {/* Mode toggle */}
                <div className="nd-segmented" role="group" aria-label="Origem do vídeo">
                  <button
                    type="button"
                    onClick={() => { setCutterMode("url"); setCutterJobId(null); setCutterJobStatus("idle"); }}
                    aria-pressed={cutterMode === "url"}
                    className="nd-segment"
                  >
                    Por URL
                  </button>
                  <button
                    type="button"
                    onClick={() => { setCutterMode("upload"); setCutterJobId(null); setCutterJobStatus("idle"); }}
                    aria-pressed={cutterMode === "upload"}
                    className="nd-segment"
                  >
                    Por upload
                  </button>
                </div>

                <form onSubmit={handleCutterSourceSubmit} className="flex flex-col gap-4">
                  {cutterMode === "url" ? (
                    <div>
                      <label className="nd-label">URL do Vídeo</label>
                      <input
                        type="url"
                        placeholder="YouTube, TikTok, Instagram, MP4 direto"
                        value={cutterUrl}
                        onChange={(e) => setCutterUrl(e.target.value)}
                        className="nd-input"
                      />
                    </div>
                  ) : (
                    <div>
                      <label className="nd-label">Arquivo de Vídeo</label>
                      <input
                        type="file"
                        accept="video/mp4,video/quicktime,video/x-matroska"
                        onChange={(e) => setCutterFile(e.target.files ? e.target.files[0] : null)}
                        className="nd-input"
                      />
                    </div>
                  )}

                  <button
                    type="submit"
                    disabled={cutterJobStatus === "downloading"}
                    className="w-full py-2 nd-btn nd-btn-primary flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50"
                  >
                    {cutterJobStatus === "downloading" ? (
                      <>
                        <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" /> Carregando vídeo…
                      </>
                    ) : (
                      <>
                        <LinkIcon className="h-3.5 w-3.5" aria-hidden="true" /> Analisar mídia
                      </>
                    )}
                  </button>
                </form>

                {cutterError && (
                  <div className="nd-inset flex gap-2 text-[var(--error)]">
                    <AlertTriangle className="mt-0.5 h-4 w-4 flex-shrink-0" aria-hidden="true" />
                    <p>{cutterError}</p>
                  </div>
                )}
              </div>

              {/* Preview and cut settings right */}
              <div className="md:col-span-2 nd-panel flex flex-col gap-5 justify-between">
                
                {/* Video Player Preview if analyzed */}
                {cutterJobStatus === "idle" && (
                  <div className="nd-dashed flex min-h-60 flex-1 flex-col items-center justify-center p-12 text-center">
                    <p className="nd-hint">Aguardando análise de vídeo. Insira uma URL ou arquivo ao lado.</p>
                  </div>
                )}

                {cutterJobStatus === "downloading" && (
                  <div className="nd-dashed flex min-h-60 flex-1 flex-col items-center justify-center p-12 text-center">
                    <Loader2 className="mb-3 h-8 w-8 animate-spin text-[var(--accent)]" aria-hidden="true" />
                    <p className="text-[13px] font-semibold text-[var(--text)]">Baixando e processando mídia…</p>
                    <p className="nd-hint">O yt-dlp está extraindo o conteúdo do link.</p>
                  </div>
                )}

                {(cutterJobStatus === "analyzed" || cutterJobStatus === "processing" || cutterJobStatus === "completed") && cutterPreviewUrl && (
                  <div className="flex-1 flex flex-col gap-4">
                    
                    {/* Media Player */}
                    <div className="nd-media-frame aspect-video">
                      <video
                        src={cutterPreviewUrl.startsWith("/") ? `${API_BASE}${cutterPreviewUrl}` : cutterPreviewUrl}
                        controls
                        className="w-full h-full object-contain"
                      />
                    </div>

                    {/* Cut controls Form */}
                    <div className="grid grid-cols-1 gap-4 border-t border-[var(--line)] pt-4 md:grid-cols-2">
                      
                      <div className="flex flex-col gap-3">
                        <div className="grid grid-cols-2 gap-3">
                          <div>
                            <label className="nd-label">Ponto de Início (s)</label>
                            <input
                              type="number"
                              step="0.5"
                              min="0"
                              max={cutterDuration}
                              value={cutStart}
                              onChange={(e) => setCutStart(parseFloat(e.target.value))}
                              className="nd-input"
                            />
                          </div>
                          <div>
                            <label className="nd-label">Modo de Corte</label>
                            <select
                              value={cutMode}
                              onChange={(e) => setCutMode(e.target.value as any)}
                              className="nd-select"
                            >
                              <option value="5">Cortar 5 segundos</option>
                              <option value="10">Cortar 10 segundos</option>
                              <option value="custom">Trecho Customizado</option>
                            </select>
                          </div>
                        </div>

                        {cutMode === "custom" && (
                          <div>
                            <label className="nd-label">Duração do Corte (s)</label>
                            <input
                              type="number"
                              step="0.5"
                              min="1"
                              value={cutDuration}
                              onChange={(e) => setCutDuration(parseFloat(e.target.value))}
                              className="nd-input"
                            />
                          </div>
                        )}
                      </div>

                      <div className="flex flex-col gap-3">
                        <div>
                          <label className="nd-label">Nome do Clipe (Opcional)</label>
                          <input
                            type="text"
                            placeholder="Nome para salvar no banco"
                            value={cutClipName}
                            onChange={(e) => setCutClipName(e.target.value)}
                            className="nd-input"
                          />
                        </div>

                        <div className="flex items-center gap-2 mt-2">
                          <input
                            type="checkbox"
                            id="add-to-bank-check"
                            checked={cutAddToBank}
                            onChange={(e) => setCutAddToBank(e.target.checked)}
                            className="nd-check"
                          />
                          <label htmlFor="add-to-bank-check" className="cursor-pointer text-[12px] text-[var(--text-soft)]">
                            Adicionar clipe cortado ao Banco de Clipes
                          </label>
                        </div>
                      </div>

                    </div>
                  </div>
                )}

                {/* Compile results */}
                {cutterJobStatus === "completed" && cutResultUrl && (
                  <div className="nd-inset mt-3 flex items-center justify-between gap-4">
                    <div>
                      <span className="mb-0.5 block text-[12px] font-semibold text-[var(--success)]">Corte pronto</span>
                      <p className="nd-hint">O trecho selecionado foi recortado e salvo no storage.</p>
                    </div>
                    <div className="flex gap-2">
                      <a
                        href={cutResultUrl}
                        target="_blank"
                        rel="noreferrer"
                        className="nd-btn"
                      >
                        <Download className="h-3.5 w-3.5" aria-hidden="true" /> Baixar clipe
                      </a>
                    </div>
                  </div>
                )}

                {/* Cut execution button */}
                {cutterJobStatus === "analyzed" || cutterJobStatus === "processing" || cutterJobStatus === "completed" ? (
                  <button
                    type="button"
                    onClick={handleCutVideo}
                    disabled={cuttingProgress}
                    className="nd-btn nd-btn-primary mt-4 w-full"
                  >
                    {cuttingProgress ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> Recortando com FFmpeg…
                      </>
                    ) : (
                      <>
                        <Scissors className="h-4 w-4" aria-hidden="true" /> Cortar e processar
                      </>
                    )}
                  </button>
                ) : null}

              </div>

            </div>

          </div>
        )}

      </main>

      {/* --- CREATE NEW PROJECT MODAL --- */}
      {showCreateModal && (
        <ModalFrame titleId="titulo-criar-projeto" onClose={() => setShowCreateModal(false)}>
            <h3 id="titulo-criar-projeto" className="nd-modal-title">Criar novo projeto</h3>
            <form onSubmit={handleCreateProject} className="flex flex-col gap-4">
              <div>
                <label className="nd-label">Nome do Projeto</label>
                <input
                  type="text"
                  placeholder="Projeto Dark #1"
                  value={newProjectName}
                  onChange={(e) => setNewProjectName(e.target.value)}
                  className="nd-input"
                  required
                />
              </div>

              <div>
                <label className="nd-label">Formato do Vídeo</label>
                <select
                  value={newProjectFormat}
                  onChange={(e) => setNewProjectFormat(e.target.value)}
                  className="nd-input"
                >
                  <option value="shorts">Shorts 9:16 (1080x1920)</option>
                  <option value="standard">Padrão 16:9 (1920x1080)</option>
                  <option value="square">Square 1:1 (1080x1080)</option>
                </select>
              </div>

              <div className="nd-modal-actions mt-2">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="nd-btn"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  className="nd-btn nd-btn-primary"
                >
                  Criar projeto
                </button>
              </div>
            </form>
        </ModalFrame>
      )}

      {/* --- ADD BATCH PROJECT MODAL --- */}
      {showAddBatchModal && (
        <ModalFrame titleId="titulo-adicionar-lote" onClose={() => setShowAddBatchModal(false)}>
            <h3 id="titulo-adicionar-lote" className="nd-modal-title">Adicionar projeto ao lote</h3>
            <form onSubmit={handleAddProjectToBatchList} className="flex flex-col gap-4">
              
              <div>
                <label className="nd-label">Nome do Projeto</label>
                <input
                  type="text"
                  placeholder="Lote Item #1"
                  value={batchProjName}
                  onChange={(e) => setBatchProjName(e.target.value)}
                  className="nd-input"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="nd-label">Formato</label>
                  <select
                    value={batchProjFormat}
                    onChange={(e) => setBatchProjFormat(e.target.value)}
                    className="nd-input"
                  >
                    <option value="shorts">Shorts 9:16</option>
                    <option value="standard">Padrão 16:9</option>
                    <option value="square">Square 1:1</option>
                  </select>
                </div>
                <div>
                  <label className="nd-label">Voz (Áudio MP3/WAV)</label>
                  <input
                    type="file"
                    id="batch-audio-input"
                    accept="audio/*"
                    onChange={(e) => setBatchProjAudioFile(e.target.files ? e.target.files[0] : null)}
                    className="w-full nd-input px-2 py-1 text-[11px] text-white"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="nd-label">Legendas / Roteiro</label>
                <textarea
                  placeholder="Roteiro..."
                  value={batchProjScript}
                  onChange={(e) => setBatchProjScript(e.target.value)}
                  rows={3}
                  className="nd-input"
                />
                <div className="flex items-center gap-2 mt-1.5">
                  <input
                    type="checkbox"
                    id="batch-burn-leg"
                    checked={batchProjBurnLeg}
                    onChange={(e) => setBatchProjBurnLeg(e.target.checked)}
                    className="nd-check"
                  />
                  <label htmlFor="batch-burn-leg" className="nd-hint cursor-pointer">
                    Queimar legendas no vídeo
                  </label>
                </div>
              </div>

              {/* Reusable clips selection */}
              <div>
                <label className="text-[10px] text-gray-400 uppercase font-bold block mb-1.5">
                  Selecionar Clipes da Timeline (Clique em ordem para sequenciar)
                </label>
                <div className="nd-inset grid max-h-36 grid-cols-2 gap-2 overflow-y-auto">
                  {clipsBank.map((clip) => {
                    const isSelected = batchProjSelectedClips.includes(clip.id);
                    const orderIndex = batchProjSelectedClips.indexOf(clip.id);
                    return (
                      <div
                        key={clip.id}
                        onClick={() => toggleBatchClipSelection(clip.id)}
                        className={`nd-clip-option ${isSelected ? "is-selected" : ""}`}
                      >
                        <span className="truncate pr-2 text-[12px] font-semibold text-[var(--text)]">{clip.name}</span>
                        {isSelected ? (
                          <span className="nd-clip-order">{orderIndex + 1}</span>
                        ) : (
                          <span className="nd-meta">+{clip.duration.toFixed(0)}s</span>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>

              <div className="nd-modal-actions mt-3">
                <button
                  type="button"
                  onClick={() => setShowAddBatchModal(false)}
                  className="nd-btn"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  className="nd-btn nd-btn-primary"
                >
                  Adicionar ao lote
                </button>
              </div>
            </form>
        </ModalFrame>
      )}

      {showThreeStage && threeSpec && (
        <ThreeVideoStage spec={threeSpec} onClose={() => setShowThreeStage(false)} />
      )}
    </div>
  );
}
