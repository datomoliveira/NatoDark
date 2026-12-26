# Padrão Reportagem (vídeo → vídeo, sem slides)

Substitui os slides no teste vertical: apenas vídeo real, com corte seco entre
cenas diferentes a cada **5 segundos**, como uma reportagem. Sem imagens estáticas,
sem lower-thirds de terceiros, sem nome de ferramenta/estúdio/canal.

## Regras
- `perfil = reportagem_video` (100% vídeo / 0% imagem).
- Corte fixo de `corte_segundos = 5.0` (ajustável por projeto via API).
- Cada cena usa um clipe **diferente** quando o catálogo cobre os blocos; se o
  catálogo for menor, os clipes alternam sem **nenhuma repetição consecutiva**.
- Narração `edge-tts` `pt-BR-AntonioNeural` `rate=+16%`, sem legendas queimadas.
- Câmera 3D e shader determinísticos: movimento sutil (zoom/pan, vignette,
  contraste e granulação leves) compartilhados entre o palco Three.js e o
  render local FFmpeg.

## API local
- `POST /api/projects/{id}/profile` com `{"perfil":"reportagem_video","duracao_alvo":62}`
- `POST /api/projects/{id}/montar-reportagem` com `{"corte_segundos":5.0}` ou
  `{"keys":[...],"corte_segundos":5.0}` para escolher explicitamente os clipes.
  Monta a timeline 100% vídeo e devolve `blocos`, `videos_distintos` e
  `repeticoes_consecutivas`.
- `GET /api/projects/{id}/three-stage` devolve a especificação determinística
  (timings, câmera por cena, shader, URL de áudio) consumida pelo componente
  WebGL/Three.js do frontend.
- `POST /api/projects/{id}/three-stage/render` recebe o WebM gravado no palco
  Three.js, converte localmente para MP4 com FFmpeg e publica como vídeo final
  do projeto (compatível com `/download` e `/qc`).

## UI Noir Signal
- Botão **Reportagem 5s** no editor: remonta a timeline sem slides.
- Botão **Palco 3D** no editor: abre o palco Three.js com prévia animada e
  gravação do resultado como MP4 final.

## Render
O caminho padrão continua sendo FFmpeg local (leve em 8 GB RAM). O palco
Three.js roda no navegador (GPU do cliente) e sua gravação é transcodificada
localmente; não há render WebGL headless pesado no servidor.
