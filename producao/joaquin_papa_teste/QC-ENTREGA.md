# Entrega — teste vertical ~1 min (Joaquín Papa)

Arquivo final: `producao/joaquin_papa_teste/final/joaquin_papa_teste_shorts.mp4`
Folha de quadros: `producao/joaquin_papa_teste/final/folha_de_quadros.png`

## Especificação entregue
- Formato: `shorts` 1080x1920, 30 fps, H.264 + AAC, 61,99 s, ~13,6 MB.
- Voz: `edge-tts` `pt-BR-AntonioNeural`, `rate=+16%` (padrão aprovado).
- Legendas queimadas: `none` (sem legendas no vídeo).
- Timeline: 12 blocos semânticos fala→lance/slide, 80,0% vídeo / 20,0% imagens, motion em todos os blocos, zero repetições consecutivas.
- Perfil: `flamengo_2026`.
- Render: local FFmpeg, sem marca ou nome de ferramenta/estúdio/canal no vídeo, thumbnail, slides, roteiro ou metadados.

## QC
- `/api/projects/{id}/qc`: `status=ok`, `duracao_segundos=61.99`, `resolucao=1080x1920`, `fps=30.0`, `avisos=[]`.
- QA OCR dos 8 clipes preparados (`qa_clipes_pronto.json`): `marcas_detectadas=[]` em todos; janelas limpas ≥ 1,5 s em cada clipe.
- OCR do MP4 final em 16 amostras (1 s a 60 s): somente texto dos 3 slides Noir Signal; nenhuma marca, legenda de terceiro ou nome de canal/ferramenta detectado.

## Fontes usadas (fatos verificados)
- GE (vídeo e matéria 18/12/2026), ESPN (11/12/2026), site oficial do Flamengo (21/12/2026), VAVEL/GE (Supercopa 2027).
- Roteiro integralmente baseado nesses fatos: contrato de 2 anos anunciado em 11/12/2026; Independiente del Valle (campeão equatoriano 2026); início presencial no Rio com Eduardo Barroca e retorno a Montevidéu; próxima vinda definitiva com a comissão; influência de Bielsa e jogo de posição; promessa de time protagonista e pressão como motivação; duelo anterior nas quartas da Libertadores; Supercopa do Brasil em 24/01/2027 em Brasília contra o Palmeiras; históricos de 2021 (pênaltis) e 2023 (4 a 3).

## Revisão final
- Aguardando aprovação visual do usuário na folha de quadros e no MP4.
