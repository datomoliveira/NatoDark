'use client';

import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';

const API_BASE = (
  process.env.NEXT_PUBLIC_API_BASE ||
  (typeof window !== 'undefined' && !/^(localhost|127\.0\.0\.1)$/.test(window.location.hostname)
    ? ''
    : 'http://localhost:8000')
).replace(/\/$/, '');

export interface StageBlock {
  id?: string;
  key: string;
  url: string;
  inicio: number;
  duracao: number;
  trim_start: number;
  efeito: string;
  intensidade: number;
  camera: { x: number; y: number; z: number; rotZ: number };
  transition: string;
}

export interface StageSpec {
  project_id: string;
  formato: string;
  duracao_total: number;
  audio_url: string | null;
  shader: {
    zoom_base: number;
    pan_amplitude: number;
    vignette: number;
    grain: number;
    contrast: number;
    saturation: number;
  };
  blocos: StageBlock[];
}

interface Props {
  spec: StageSpec;
  onClose?: () => void;
}

const VERTEX_SHADER = `
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

const FRAGMENT_SHADER = `
  precision highp float;
  uniform sampler2D uTexture;
  uniform vec2 uTexSize;
  uniform vec2 uResolution;
  uniform float uScale;
  uniform vec2 uPan;
  uniform float uVignette;
  uniform float uGrain;
  uniform float uContrast;
  uniform float uSaturation;
  uniform float uFade;
  uniform float uTime;
  varying vec2 vUv;

  float hash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
  }

  void main() {
    // cover: mantém proporção do vídeo sem distorcer
    float texAspect = uTexSize.x / max(1.0, uTexSize.y);
    float outAspect = uResolution.x / max(1.0, uResolution.y);
    vec2 uv = vUv - 0.5;
    if (texAspect > outAspect) {
      uv.x *= outAspect / texAspect;
    } else {
      uv.y *= texAspect / outAspect;
    }
    uv = uv / uScale + 0.5 + uPan;
    uv = clamp(uv, vec2(0.001), vec2(0.999));

    vec3 cor = texture2D(uTexture, uv).rgb;
    // leve correção Noir: contraste e saturação controlados
    cor = (cor - 0.5) * uContrast + 0.5;
    float luma = dot(cor, vec3(0.299, 0.587, 0.114));
    cor = mix(vec3(luma), cor, uSaturation);

    float d = distance(vUv, vec2(0.5));
    cor *= 1.0 - smoothstep(0.42, 0.88, d) * uVignette;
    cor += (hash(vUv * uResolution + uTime) - 0.5) * uGrain;
    cor *= uFade;
    gl_FragColor = vec4(clamp(cor, 0.0, 1.0), 1.0);
  }
`;

export default function ThreeVideoStage({ spec, onClose }: Props) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const stopRecordingRef = useRef<(() => void) | null>(null);

  const [status, setStatus] = useState('Carregando clipes no palco 3D…');
  const [playing, setPlaying] = useState(false);
  const [recording, setRecording] = useState(false);
  const [playhead, setPlayhead] = useState(0);
  const [activeBlock, setActiveBlock] = useState(0);
  const [erro, setErro] = useState<string | null>(null);

  useEffect(() => {
    const host = hostRef.current;
    if (!host || !spec.blocos.length) return;

    let disposed = false;
    let raf = 0;
    const largura = spec.formato === 'standard' ? 1280 : 720;
    const altura = spec.formato === 'standard' ? 720 : spec.formato === 'square' ? 720 : 1280;

    const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    renderer.setPixelRatio(1);
    renderer.setSize(largura, altura, false);
    renderer.domElement.style.width = '100%';
    renderer.domElement.style.height = '100%';
    renderer.domElement.style.display = 'block';
    host.innerHTML = '';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0a0b0f);
    const camera = new THREE.PerspectiveCamera(45, largura / altura, 0.1, 100);
    camera.position.set(0, 0, 3.0);

    const visH = 2 * Math.tan((45 * Math.PI) / 360) * 3.0;
    const visW = visH * (largura / altura);
    const geometry = new THREE.PlaneGeometry(visW * 1.08, visH * 1.08, 1, 1);

    const uniforms = {
      uTexture: { value: null as THREE.Texture | null },
      uTexSize: { value: new THREE.Vector2(1280, 720) },
      uResolution: { value: new THREE.Vector2(largura, altura) },
      uScale: { value: spec.shader.zoom_base },
      uPan: { value: new THREE.Vector2(0, 0) },
      uVignette: { value: spec.shader.vignette },
      uGrain: { value: spec.shader.grain },
      uContrast: { value: spec.shader.contrast },
      uSaturation: { value: spec.shader.saturation },
      uFade: { value: 1.0 },
      uTime: { value: 0 },
    };
    const material = new THREE.ShaderMaterial({
      uniforms,
      vertexShader: VERTEX_SHADER,
      fragmentShader: FRAGMENT_SHADER,
    });
    const malha = new THREE.Mesh(geometry, material);
    scene.add(malha);

    const videos = new Map<string, HTMLVideoElement>();
    const textures = new Map<string, THREE.VideoTexture>();
    const unique = Array.from(new Map(spec.blocos.map((b) => [b.key, b])).values());
    let carregados = 0;

    for (const bloco of unique) {
      const video = document.createElement('video');
      video.crossOrigin = 'anonymous';
      video.muted = true;
      video.loop = true;
      video.playsInline = true;
      video.preload = 'auto';
      video.src = `${API_BASE}${bloco.url}`;
      video.addEventListener('loadeddata', () => {
        carregados += 1;
        if (!disposed) setStatus(`Clipes prontos: ${carregados}/${unique.length}`);
      });
      video.addEventListener('error', () => {
        if (!disposed) setErro(`Falha ao carregar ${bloco.url}`);
      });
      video.load();
      const texture = new THREE.VideoTexture(video);
      texture.minFilter = THREE.LinearFilter;
      texture.magFilter = THREE.LinearFilter;
      texture.colorSpace = THREE.SRGBColorSpace;
      videos.set(bloco.key, video);
      textures.set(bloco.key, texture);
    }

    const audio = spec.audio_url ? new Audio(`${API_BASE}${spec.audio_url}`) : null;
    if (audio) {
      audio.crossOrigin = 'anonymous';
      audio.preload = 'auto';
      audioRef.current = audio;
    }

    let tempo = 0;
    let ultimo = performance.now();
    let ativo = -1;
    let rodando = true;

    const frame = (agora: number) => {
      if (disposed) return;
      const dt = Math.min(0.1, (agora - ultimo) / 1000);
      ultimo = agora;
      if (rodando) {
        if (audio && !audio.paused) {
          tempo = audio.currentTime;
        } else {
          tempo += dt;
        }
        if (tempo >= spec.duracao_total) {
          tempo = spec.duracao_total;
          rodando = false;
          setPlaying(false);
          if (recorderRef.current && recorderRef.current.state === 'recording') {
            recorderRef.current.stop();
          }
        }
      }

      let idx = spec.blocos.findIndex(
        (b) => tempo >= b.inicio && tempo < b.inicio + b.duracao
      );
      if (idx < 0) idx = spec.blocos.length - 1;
      const bloco = spec.blocos[idx];

      if (idx !== ativo) {
        if (ativo >= 0) {
          const ant = videos.get(spec.blocos[ativo].key);
          ant?.pause();
        }
        ativo = idx;
        const vid = videos.get(bloco.key);
        if (vid) {
          try {
            if (vid.readyState >= 1) vid.currentTime = bloco.trim_start;
          } catch { /* ainda carregando */ }
          if (rodando) vid.play().catch(() => {});
        }
        const tex = textures.get(bloco.key);
        if (tex) {
          uniforms.uTexture.value = tex;
          uniforms.uTexSize.value.set(
            vid?.videoWidth || 1280,
            vid?.videoHeight || 720
          );
        }
        setActiveBlock(idx);
      }

      const p = Math.max(0, Math.min(1, (tempo - bloco.inicio) / Math.max(0.01, bloco.duracao)));
      const e = p * p * (3 - 2 * p);
      const inten = bloco.intensidade || 1;
      const cam = bloco.camera || { x: 0, y: 0, z: 3, rotZ: 0 };
      const dir = bloco.efeito === 'pan_left' ? -1 : bloco.efeito === 'pan_right' ? 1 : 0;
      const zoomDir = bloco.efeito === 'zoom_out' ? -1 : 1;

      camera.position.x = cam.x * (2 * e - 1) * inten * 2.0;
      camera.position.y = cam.y * (2 * e - 1) * inten * 2.0;
      camera.position.z = 3.0 + (cam.z - 3.0) * e + zoomDir * 0.08 * (e - 0.5) * inten;
      camera.rotation.z = cam.rotZ * (2 * e - 1) * inten * 3.0;
      camera.lookAt(dir * 0.03 * (2 * e - 1), 0, 0);

      uniforms.uScale.value = spec.shader.zoom_base + 0.035 * e * inten;
      uniforms.uPan.value.set(dir * 0.02 * (2 * e - 1), 0);
      uniforms.uFade.value = 1.0;
      uniforms.uTime.value = agora / 1000;

      renderer.render(scene, camera);
      setPlayhead(tempo);
      raf = requestAnimationFrame(frame);
    };
    raf = requestAnimationFrame(frame);

    return () => {
      disposed = true;
      cancelAnimationFrame(raf);
      videos.forEach((v) => { v.pause(); v.removeAttribute('src'); v.load(); });
      textures.forEach((t) => t.dispose());
      geometry.dispose();
      material.dispose();
      renderer.dispose();
      audio?.pause();
      if (host.innerHTML) host.innerHTML = '';
    };
  }, [spec]);

  const tocar = () => {
    const audio = audioRef.current;
    if (audio && audio.currentTime >= spec.duracao_total - 0.1) audio.currentTime = 0;
    audio?.play().catch(() => {});
    setPlaying(true);
  };

  const gravar = async () => {
    const canvas = hostRef.current?.querySelector('canvas');
    if (!canvas || recording) return;
    setErro(null);
    try {
      const stream = canvas.captureStream(30);
      const audio = audioRef.current;
      if (audio) {
        const ctx = new AudioContext();
        const source = ctx.createMediaElementSource(audio);
        const dest = ctx.createMediaStreamDestination();
        source.connect(dest);
        dest.stream.getAudioTracks().forEach((t) => stream.addTrack(t));
        audio.currentTime = 0;
        await audio.play();
      }
      setPlaying(true);
      const mime = MediaRecorder.isTypeSupported('video/webm;codecs=vp9,opus')
        ? 'video/webm;codecs=vp9,opus'
        : 'video/webm';
      const rec = new MediaRecorder(stream, { mimeType: mime });
      chunksRef.current = [];
      rec.ondataavailable = (e) => { if (e.data.size) chunksRef.current.push(e.data); };
      rec.onstop = async () => {
        setRecording(false);
        const blob = new Blob(chunksRef.current, { type: 'video/webm' });
        try {
          setStatus('Convertendo gravação 3D para MP4…');
          const form = new FormData();
          form.append('file', blob, 'palco_three.webm');
          const res = await fetch(`${API_BASE}/api/projects/${spec.project_id}/three-stage/render`, {
            method: 'POST',
            body: form,
          });
          const data = await res.json();
          if (!res.ok) throw new Error(data.detail || 'Falha ao salvar render');
          setStatus(`MP4 final pronto (${data.duracao_segundos}s). Baixe na aba do projeto.`);
        } catch (e: unknown) {
          setErro(e instanceof Error ? e.message : 'Erro ao enviar render');
        }
      };
      recorderRef.current = rec;
      rec.start(500);
      setRecording(true);
      setStatus('Gravando palco Three.js…');
    } catch (e: unknown) {
      setErro(e instanceof Error ? e.message : 'Não foi possível gravar');
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/85 p-6">
      <div className="nd-panel w-full max-w-4xl max-h-[94vh] overflow-auto p-6">
        <div className="flex items-center justify-between gap-4 mb-4">
          <div>
            <span className="nd-kicker">Palco Three.js · vídeo → vídeo</span>
            <h3 className="nd-section-title mt-1">Animação WebGL dos clipes</h3>
          </div>
          {onClose && <button type="button" onClick={onClose} className="nd-btn nd-btn-quiet">Fechar</button>}
        </div>

        <div className="flex flex-col md:flex-row gap-6">
          <div
            ref={hostRef}
            className="nd-media-frame mx-auto"
            style={{ width: spec.formato === 'standard' ? '100%' : 320, aspectRatio: spec.formato === 'standard' ? '16/9' : spec.formato === 'square' ? '1/1' : '9/16' }}
          />
          <div className="flex-1 flex flex-col gap-3 text-sm">
            <p className="nd-hint">{status}</p>
            {erro && <p className="text-[var(--danger)]">{erro}</p>}
            <div className="nd-inset p-3 flex flex-col gap-2">
              <span className="nd-meta">Cena {activeBlock + 1} de {spec.blocos.length} · {playhead.toFixed(1)}s / {spec.duracao_total.toFixed(1)}s</span>
              <span className="nd-meta">Corte a cada 5s · sem slides · sem repetição</span>
            </div>
            <div className="flex flex-wrap gap-2">
              <button type="button" onClick={tocar} className="nd-btn">Reproduzir</button>
              <button type="button" onClick={gravar} disabled={recording} className="nd-btn nd-btn-accent">
                {recording ? 'Gravando…' : 'Gravar com Three.js → MP4'}
              </button>
            </div>
            <p className="nd-hint">
              A câmera 3D e o shader aplicam o mesmo movimento determinístico do render local.
              A gravação é convertida para MP4 e publicada como vídeo final do projeto.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
