# Entrega final — reportagem vídeo → vídeo (Joaquín Papa)

Arquivo final: `producao/joaquin_papa_teste/final/joaquin_papa_reportagem_5s.mp4`
Folha de quadros: `producao/joaquin_papa_teste/final/folha_de_quadros_reportagem.png`
Roteiro/QA: `qa_reportagem.json`

Slides foram cancelados. A montagem usa **apenas vídeo**, com corte seco a cada
5 segundos entre **13 cenas diferentes** (zero repetições), como reportagem.

## Especificação entregue
- Formato: `shorts` 1080×1920, 30 fps, H.264 + AAC, 61,99 s, ~14,4 MB.
- Perfil: `reportagem_video` (100% vídeo / 0% imagem, `corte_segundos=5.0`).
- Voz: `edge-tts` `pt-BR-AntonioNeural`, `rate=+16%`; sem legendas queimadas.
- Timeline: 13 blocos de 5 s (último 1,99 s para fechar na narração), 13 clipes
  distintos validados por OCR, motion sutil de câmera e shader Noir.
- Render: FFmpeg local padrão; palco Three.js disponível na UI para prévia
  animada e gravação WebGL → MP4.
- Nenhum nome de ferramenta/estúdio/canal em vídeo, slides, roteiro ou metadados.

## QC
- `/api/projects/{id}/qc`: `status=ok`, `duracao_segundos=61.99`,
  `resolucao=1080x1920`, `fps=30.0`, `avisos=[]`.
- QA OCR dos clipes preparados (`qa_reportagem.json`): 14 clipes sem marcas
  detectadas; 1 descartado (r03).
- OCR do MP4 final em 13 amostras (1 s a 60 s): **zero** textos detectados —
  sem marcas, legendas de terceiros ou slides.

## Three.js no projeto
- Dependência `three` + `@types/three` no frontend; componente
  `frontend/src/components/ThreeVideoStage.tsx` (WebGLRenderer, câmera
  PerspectiveCamera animada, VideoTexture, ShaderMaterial com cover/grade).
- API: `POST /api/projects/{id}/montar-reportagem`,
  `GET /api/projects/{id}/three-stage`,
  `POST /api/projects/{id}/three-stage/render`.
- UI Noir Signal: botões **Reportagem 5s** e **Palco 3D** no editor.

## Fontes usadas (fatos verificados)
GE (vídeo e matéria 18/12/2026), ESPN (11/12/2026), site oficial do Flamengo
(21/12/2026), VAVEL/GE (Supercopa 2027). Narração: contrato de 2 anos anunciado
em 11/12/2026, Independiente del Valle, início presencial com Eduardo Barroca e
retorno a Montevidéu, jogo de posição/Bielsa, pressão como motivação, Libertadores
e Supercopa x Palmeiras em 24/01/2027 em Brasília, com hook, curiosidade,
pattern interrupt, pergunta final/loop e CTA.

## Revisão final
Aguardando aprovação visual do usuário no MP4 e na folha de quadros.
