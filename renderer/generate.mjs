// Gera um projeto HyperFrames a partir da timeline do NatoDark.
// Os arquivos originais vão direto: o trim vira data-media-start e o motion
// das imagens vira @keyframes CSS. Isso evita re-encode por segmento.
// Uso: node generate.mjs <spec.json> <pasta-do-projeto>

import fs from "node:fs";
import path from "node:path";

const [specPath, destino] = process.argv.slice(2);
if (!specPath || !destino) {
  console.error("Uso: node generate.mjs <spec.json> <pasta-do-projeto>");
  process.exit(2);
}

const spec = JSON.parse(fs.readFileSync(specPath, "utf8"));
const width = Number(spec.width) || 1920;
const height = Number(spec.height) || 1080;
const fps = Number(spec.fps) || 30;
const itens = Array.isArray(spec.items) ? spec.items : [];
if (!itens.length) throw new Error("A spec nao continha itens para renderizar.");

const assetsDir = path.join(destino, "assets");
fs.mkdirSync(assetsDir, { recursive: true });

// Um mesmo lance aparece dezenas de vezes; copia cada arquivo uma vez só.
const assetByName = new Map();
function nomeAsset(origem, extensao) {
  if (!assetByName.has(origem)) {
    assetByName.set(
      origem,
      `asset_${String(assetByName.size).padStart(3, "0")}${extensao}`,
    );
    fs.copyFileSync(origem, path.join(assetsDir, assetByName.get(origem)));
  }
  return assetByName.get(origem);
}

function keyframesMotion(efeito, intensidade) {
  const forca = Math.max(0.3, Math.min(1.8, Number(intensidade) || 1));
  const z = (1 + 0.12 * forca).toFixed(3);
  const desloc = (2 + 2 * forca).toFixed(1) + "%";
  const mapa = {
    zoom_in: ["scale(1)", `scale(${z})`],
    pan_left: [`scale(${z}) translateX(${desloc})`, `scale(${z}) translateX(-${desloc})`],
    pan_right: [`scale(${z}) translateX(-${desloc})`, `scale(${z}) translateX(${desloc})`],
    tilt: [`scale(${z}) translateY(${desloc})`, `scale(${z}) translateY(-${desloc})`],
    none: ["scale(1)", "scale(1)"],
  };
  return mapa[String(efeito || "zoom_in")] || mapa.zoom_in;
}

let relogio = 0;
const clipes = [];
const animacoes = [];
for (const [indice, item] of itens.entries()) {
  const origem = String(item.path || "");
  if (!fs.existsSync(origem)) throw new Error(`Arquivo de midia nao encontrado: ${origem}`);
  const extensao = path.extname(origem).toLowerCase() || (item.type === "image" ? ".png" : ".mp4");
  const nome = nomeAsset(origem, extensao);
  const duracao = Math.max(0.04, Number(item.duration) || 5);
  const eImagem = item.type === "image";
  clipes.push({
    nome,
    type: eImagem ? "image" : "video",
    start: relogio,
    duration: duracao,
    trim: Math.max(0, Number(item.trim_start) || 0),
  });
  // Motion em TODOS os clipes: vídeos também ganham zoom/pan/tilt no CSS.
  // O trim continua em data-media-start; a animação só move o elemento.
  const [de, para] = keyframesMotion(item.efeito, item.intensidade);
  const nomeAnim = `hf_motion_${indice}`;
  animacoes.push(
    `#clip-${indice} { animation: ${nomeAnim} ${duracao.toFixed(3)}s linear both; will-change: transform; }`,
  );
  animacoes.push(
    `@keyframes ${nomeAnim} { from { transform: ${de}; } to { transform: ${para}; } }`,
  );
  relogio += duracao;
}

const duracao_total = Math.max(0.1, relogio);
const marcas = clipes
  .map((c, i) => {
    let atributos =
      `class="clip" id="clip-${i}" src="assets/${c.nome}" ` +
      `data-start="${c.start.toFixed(3)}" data-duration="${c.duration.toFixed(3)}" ` +
      `data-track-index="0"`;
    if (c.type === "video") {
      atributos += ` data-media-start="${c.trim.toFixed(3)}" data-volume="0"`;
    }
    return c.type === "image"
      ? `      <img ${atributos} alt="" />`
      : `      <video ${atributos} muted playsinline preload="auto"></video>`;
  })
  .join("\n");

const cssAnimacoes = animacoes.length ? "\n      " + animacoes.join("\n      ") + "\n" : "";
const html = `<!doctype html>
<html lang="pt-BR">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=${width}, height=${height}" />
    <title>Composição</title>
    <style>
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { width: ${width}px; height: ${height}px; overflow: hidden; background: #000; }
      #root { position: relative; width: 100%; height: 100%; background: #000; }
      #root .clip { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; transform-origin: center center; }
      #root video { background: #000; }
${cssAnimacoes}    </style>
  </head>
  <body>
    <div id="root" data-composition-id="composition" data-start="0" data-duration="${duracao_total.toFixed(3)}"
         data-fps="${fps}" data-width="${width}" data-height="${height}">
${marcas}
    </div>
    <script>window.__timelines = window.__timelines || {}; window.__timelines["composition"] = { seek() {} };</script>
  </body>
</html>
`;

fs.writeFileSync(path.join(destino, "index.html"), html, "utf8");
fs.writeFileSync(
  path.join(destino, "hyperframes.json"),
  JSON.stringify(
    {
      $schema: "https://hyperframes.com/schema/hyperframes.json",
      paths: { assets: "assets" },
      media: { autoProxy: true },
    },
    null,
    2,
  ) + "\n",
  "utf8",
);
fs.writeFileSync(
  path.join(destino, "package.json"),
  JSON.stringify({ name: "render-local", private: true, type: "module" }, null, 2) + "\n",
  "utf8",
);

console.log(
  `Composicao HyperFrames gerada: ${clipes.length} clipes, ${duracao_total.toFixed(2)}s, ` +
    `${assetByName.size} arquivos unicos em ${destino}`,
);
