# Padrão aprovado — Flamengo 2026 (referência interna)

Documento de referência do vídeo aprovado pelo usuário em 2026-12-02/03. Use este padrão como base para novos vídeos YouTube da fábrica.

## Identidade e regras fixas

- **Marca**: nunca citar o nome da ferramenta, da fábrica, do estúdio ou do canal no vídeo, thumbnail, slide, prompt, metadata ou entrega. A fábrica só produz o conteúdo.
- **Formato padrão**: `standard` 1920x1080 (também suportados `shorts` 1080x1920 e `square` 1080x1080).
- **Proporção**: **80% vídeo / 20% imagens com motion**, intercaladas conforme narrativa/blocos. Regra calculada por formato em `backend/timeline_ratio.py` (`plano_proporcao`).
- **Motion**: em **todos** os clipes (vídeo e imagem). Sem cortes estáticos.
- **Legendas**: sem legendas queimadas no vídeo final aprovado (`subtitle_mode=none`), apenas narração. SRT pode existir para QA/sincronia interna, mas não é queimado no master final. O estúdio também oferece `subtitle_mode=burn` como **opção explícita** para outros vídeos; isso não muda o padrão aprovado.
- **Voz**: o aprovado é `edge-tts` `pt-BR-AntonioNeural` `+16%`. O estúdio também aceita narração enviada e, como opção pesada desligada por padrão, clonagem local via Coqui XTTS-v2 (ver `docs/FERRAMENTAS.md` antes de usar em vídeo monetizado).
- **Edição**: dinâmica, moderna, sem repetições consecutivas de vídeo. Cooldown/janelas de trim para evitar o mesmo lance em sequência.
- **Fonte visual**: priorizar lances reais do tema (no caso Flamengo, Brasileirão 2026), com QA para evitar marcas de canal/legendas/bordas de outros vídeos quando possível.
- **Tom do roteiro**: humano, narrativo, conversacional, com tensão real; evitar voz editorial/robotizada. Manter retenção: hook, curiosidade distribuída, pattern interrupt, cliffhanger, loop e CTA.

## Projeto aprovado (referência histórica)

Os números abaixo descrevem o vídeo aprovado. A mídia, o storage e os arquivos
de produção foram removidos a pedido; para repetir o modelo use o perfil
`flamengo_2026` no estúdio (`backend/production_profile.py`).

- **Tema**: Flamengo campeão brasileiro de 2026
- **Formato**: standard 1920x1080, 30 fps
- **Duração final**: 300,21s (5:00,21)
- **Timeline**: 133 segmentos, 118 vídeos, 15 imagens, 20,0% imagens, 0 repetições consecutivas
- **Legendas**: `none` (sem queima no master)
- **Voz**: `edge-tts` `pt-BR-AntonioNeural` `rate=+16%`

## Ferramentas e parâmetros

| Etapa | Ferramenta | Parâmetros / observação |
|---|---|---|
| Roteiro | `backend/script_generator.py` / Cloudflare bridge | pt-BR, tom humano/narrativo, hook sem saudação, curiosidade, pattern interrupt, cliffhanger, loop, CTA final |
| Narração | `edge-tts` | Voz `pt-BR-AntonioNeural`, `rate=+16%`, gerada no backend e salva no storage do projeto |
| Download/clipes | `yt-dlp` | Lances do Brasileirão/Flamengo; respeitar autorização/direitos |
| QA visual | `rapidocr_onnxruntime` + ffmpeg | `backend/clipe_qa.py`; detecta texto/marcas em bordas; usar janelas limpas quando possível |
| Slides | Pillow (`PIL`) | Noir Signal, sem marca de fábrica, gerados por bloco-âncora; intercalados dinamicamente |
| Montagem semântica | `backend/script_generator.py` + `backend/compiler.py` | `script_json` mapeia fala → lance/slide; 80/20; cooldown; trims variados; timeline reescalada para a duração real da narração |
| Render final rápido | **FFmpeg** (padrão) | `backend/compiler.py`: concat/encode segments, mux narração AAC, `-shortest -movflags +faststart` |
| Render opcional | HyperFrames | `RENDER_ENGINE=hyperframes`; usar quando Chrome/ffprobe/ambiente estiverem saudáveis; fallback para FFmpeg |
| MCPs auxiliares | `video-tools`, `kinocut` | Configurados em `~/.config/opencode/opencode.jsonc`; uso opcional para inspeção/edição assistida |

## Fluxo de produção aprovado

1. **Roteiro**: gerar blocos com fala curta, âncoras concretas, curiosidade progressiva e tom humano.
2. **Narração**: sintetizar com `edge-tts` (`pt-BR-AntonioNeural`, `rate=+16%`).
3. **Fontes**: selecionar clipes reais do tema; rodar QA OCR (`clipe_qa.py`) para marcas/legendas.
4. **Timeline semântica**: mapear fala/bloco para lance/slide; aplicar 80/20, motion em todos, sem repetição consecutiva.
5. **Slides Noir Signal**: gerar por bloco-âncora, sem marca da fábrica; intercalar dinamicamente.
6. **Render FFmpeg**: gerar master rápido sem legendas queimadas; muxar narração.
7. **QA final**: validar duração, streams, proporção 80/20, motion, ausência de legendas/marcas indevidas e sincronia.

## QA de aprovação

- [ ] Sem nome da ferramenta/fábrica/estúdio/canal em qualquer frame ou metadado visível.
- [ ] 80% vídeo / 20% imagens com motion (tolerância pequena por arredondamento de blocos).
- [ ] Motion em todos os segmentos.
- [ ] Sem repetições consecutivas do mesmo vídeo.
- [ ] Sem legendas queimadas; narração presente e audível.
- [ ] Duração coerente com narração/roteiro.
- [ ] Fontes visuais condizentes com o tema; sem marcas de canal/legendas de terceiros quando evitável.
- [ ] Master gerado localmente e salvo em `backend/storage/projects/<id>/output/final.mp4`.

## Lições operacionais

- FFmpeg é o padrão por velocidade e previsibilidade local. HyperFrames é opcional, mas pode falhar por `/tmp`, browser/captura ou ambiente.
- Não migrar render pesado para Cloudflare Workers free; Workers ficam para texto/decisão.
- Antes de reusar fontes, rodar QA OCR e registrar janelas limpas. Aprovação visual final do usuário continua obrigatória.
- Ao ajustar roteiro, preservar retenção sem sacrificar naturalidade: escrever como fala humana, não como artigo.
