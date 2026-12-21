# Repositórios avaliados (dez/2026) — decisão registrada

Analisamos `o-dev-oculto/volktra-editor` e `Suaviiiii/PANDORA-Studio` como
possíveis bases para o NatoDark. **Decisão:** não copiar/colar código nem
incorporar os motores. O NatoDark continua sendo a base; absorvemos apenas
ideias, reimplementadas do zero dentro da nossa arquitetura.

| Repo | O que tem de bom | Por que não integrar | O que aproveitamos |
|---|---|---|---|
| Volktra 2.0.1 | Transcrição word-level, render incremental por 5s, QC de LUFS/ritmo, folha de quadros, perfis de canal, skills bem organizadas | AGPL-3.0, Windows-first (DPAPI/.bat), kit Premium pago fora do repo, queima legenda por padrão, voz gravada obrigatória, IA editora paga em alguns caminhos, Playwright paralelo pesado | Ideias de QC final, folha de quadros, perfil com “vídeo aprovado” e checagem de ritmo — agora em `backend/render_qc.py`, `backend/production_profile.py`, UI de perfil/QC |
| PANDORA Studio | Pipeline por etapas com hash/artefatos, gates de aprovação, validação do MP4 final, MCP maduro, Voice TTS local | Licença própria não OSI (proíbe redistribuição paga e exige vídeo de crédito), desktop Windows/GPU/PyTorch pesado, duplicação total com nosso pipeline | Ideias de perfil reutilizável, QC de saída e retomada consistente — implementadas como config/QC leve no backend FastAPI, sem trazer o stack desktop |

## Regras que permanecem

- Nada de código copiado: licença de terceiros não some porque não estamos vendendo a ferramenta. Se um dia o NatoDark virar open source ou produto, a implementação limpa evita travar o futuro.
- Render local com FFmpeg padrão; HyperFrames opcional; nunca migrar render para Workers do plano gratuito.
- Máquina de 8 GB: um job por vez, sem subprocessos paralelos de render, modelos pesados desligados até ativação explícita.
- Voz e legendas são **opções**: padrão aprovado continua sem legendas queimadas e com `edge-tts`; `burn` e clonagem local existem quando você pedir.
- Nunca citar “NATO DARK” ou nome da fábrica em vídeo/thumbnail/metadado visível.
