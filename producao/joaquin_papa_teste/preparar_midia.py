"""Prepara mídia limpa e slides Noir Signal para o teste vertical Joaquín Papa.

Remove marcas/legendas de terceiros por enquadramento e compõe tudo no padrão
vertical 1080x1920 com motion. Nenhum texto de canal/ferramenta é inserido.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

ROOT = Path('/home/fael/Documentos/NatoDark')
BASE = ROOT / 'producao/joaquin_papa_teste'
MIDIA = BASE / 'midia'
PRONTO = BASE / 'pronto'
PRONTO.mkdir(parents=True, exist_ok=True)
FF = ROOT / 'backend/.venv/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2'
FONT_B = '/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf'
FONT_R = '/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf'
W, H = 1080, 1920
BG = (10, 11, 15)
CRIMSON = (196, 28, 43)
GOLD = (221, 178, 92)
INK = (241, 238, 232)
MUTED = (140, 142, 150)


def font(size: int, bold: bool = True):
    return ImageFont.truetype(FONT_B if bold else FONT_R, size)


def fundo_noir() -> Image.Image:
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / max(1, H - 1)
        r = int(10 + 10 * k)
        g = int(11 + 8 * k)
        b = int(15 + 14 * k)
        d.line([(0, y), (W, y)], fill=(r, g, b))
    # detalhe mínimo
    d.rectangle([96, 120, 100, 1800], fill=(120, 34, 44))
    d.rectangle([96, 120, 168, 124], fill=GOLD)
    return img


def texto(draw: ImageDraw.ImageDraw, xy, txt: str, size: int, cor=INK,
          bold: bool = True, spacing: int = 8):
    draw.multiline_text(xy, txt, font=font(size, bold), fill=cor, spacing=spacing)


def quebra(texto_: str, largura: int = 18) -> str:
    palavras = texto_.split()
    linhas, atual, n = [], [], 0
    for p in palavras:
        add = len(p) + (1 if atual else 0)
        if atual and n + add > largura:
            linhas.append(' '.join(atual))
            atual, n = [p], len(p)
        else:
            atual.append(p)
            n += add
    if atual:
        linhas.append(' '.join(atual))
    return '\n'.join(linhas)


def slide(nome: str, foto: Path | None, kicker: str, titulo: str,
          subtitulo: str, rodape: str):
    img = fundo_noir()
    d = ImageDraw.Draw(img)
    texto(d, (130, 170), kicker.upper(), 28, GOLD, spacing=6)

    if foto and foto.exists():
        with Image.open(foto) as f:
            f = f.convert('RGB')
            fw, fh = f.size
            alvo = 4 / 5
            if fw / fh > alvo:
                nw = int(fh * alvo)
                x0 = (fw - nw) // 2
                f = f.crop((x0, 0, x0 + nw, fh))
            else:
                nh = int(fw / alvo)
                y0 = int((fh - nh) * 0.18)
                f = f.crop((0, y0, fw, min(fh, y0 + nh)))
            f = f.resize((860, 980), Image.LANCZOS)
            f = ImageEnhance.Contrast(f).enhance(1.05)
            f = ImageEnhance.Color(f).enhance(0.92)
            img.paste(f, (130, 280))
            d = ImageDraw.Draw(img)
            d.rectangle([130, 280, 990, 1260], outline=(86, 42, 48), width=2)
            d.rectangle([130, 1260, 990, 1600], fill=(16, 17, 22))
            d.rectangle([130, 1260, 990, 1264], fill=CRIMSON)
            texto(d, (160, 1325), quebra(titulo, 14), 72, INK, spacing=10)
            texto(d, (160, 1495), quebra(subtitulo, 28), 34, MUTED, False, spacing=10)
        texto(d, (130, 1700), quebra(rodape, 38), 28, (188, 184, 176), False, spacing=10)
    else:
        d.rectangle([130, 340, 990, 345], fill=CRIMSON)
        texto(d, (130, 520), quebra(titulo, 8), 112, INK, spacing=10)
        texto(d, (130, 980), quebra(subtitulo, 20), 52, GOLD, False, spacing=14)
        d.rectangle([130, 1220, 990, 1224], fill=(86, 42, 48))
        texto(d, (130, 1300), quebra(rodape, 30), 38, (188, 184, 176), False, spacing=14)

    destino = PRONTO / nome
    img.save(destino, optimize=True)
    print('SLIDE', destino, flush=True)


def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-1200:])


def segmento_video(nome: str, origem: Path, inicio: float, duracao: float, tipo: str):
    """Recorta zona limpa, aplica motion e compõe no frame Noir vertical."""
    if tipo == 'papa':
        # HD 1080x1920: corta topo (marca) e base (legendas/lower-thirds), mantém preenchimento vertical
        inner = 'crop=1080:1080:0:240,scale=1188:1188,crop=1080:1188:54:0'
        out_size = '1080x1188'
        overlay = '0:366'
    else:
        # 854x480: recorte mais amplo para preencher a largura sem virar faixa fina
        inner = 'crop=854:300:0:90,scale=1080:760'
        out_size = '1080x760'
        overlay = '0:580'
    # fundo Noir + vídeo recortado por cima
    bg = fundo_noir()
    bg_path = PRONTO / '_fundo.png'
    bg.save(bg_path)
    cmd = [
        str(FF), '-hide_banner', '-loglevel', 'error', '-y',
        '-loop', '1', '-framerate', '30', '-i', str(bg_path),
        '-ss', f'{inicio:.2f}', '-t', f'{duracao:.2f}', '-i', str(origem),
        '-filter_complex',
        f'[1:v]trim=start=0:duration={duracao},setpts=PTS-STARTPTS,{inner},'
        f"zoompan=z='1+0.04*on/{max(1,int(duracao*30))}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={out_size}"
        + '[cli];'
        + f'[0:v][cli]overlay={overlay}:shortest=1,format=yuv420p[out]',
        '-map', '[out]', '-t', f'{duracao:.2f}', '-r', '30',
        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
        '-pix_fmt', 'yuv420p', '-an', str(PRONTO / nome),
    ]
    run(cmd)
    print('CLIPE', nome, inicio, duracao, flush=True)


def main():
    papa = MIDIA / 'ge_papa_hd.mp4'
    super_copa = MIDIA / 'yt_mBV2TsUFTBg.f135.mp4'
    # 8 blocos de vídeo (alternando Papa e lance Flamengo x Palmeiras)
    segmento_video('v01_papa.mp4', papa, 20.0, 6.1, 'papa')
    segmento_video('v02_lance.mp4', super_copa, 105.5, 6.0, 'lance')
    segmento_video('v03_papa.mp4', papa, 88.0, 6.1, 'papa')
    segmento_video('v04_lance.mp4', super_copa, 139.5, 6.0, 'lance')
    segmento_video('v05_papa.mp4', papa, 52.0, 6.1, 'papa')
    segmento_video('v06_papa.mp4', papa, 35.0, 6.1, 'papa')
    segmento_video('v07_papa.mp4', papa, 104.0, 6.1, 'papa')
    segmento_video('v08_papa.mp4', papa, 126.0, 6.1, 'papa')

    # 3 slides (20% do tempo) com motion aplicado pelo compiler
    slide('i01_papa.png', BASE / 'fotos/papa_ge.jpg',
          '11 de dezembro de 2026',
          'Joaquín Papa',
          'Novo técnico do Flamengo',
          'Uruguaio, 40 anos. Contrato de dois anos.')
    slide('i02_estilo.png', BASE / 'fotos/papa_espn.jpg',
          'Ideia de jogo',
          'Jogo de posição',
          'Posse, construção pelo chão e recuperação rápida.',
          'Fã de Bielsa. Pressão vira motivação.')
    slide('i03_supercopa.png', None,
          'Primeiro grande teste',
          '24 de janeiro de 2027',
          'Flamengo x Palmeiras • Brasília',
          'Supercopa do Brasil. 2021: Flamengo nos pênaltis. 2023: Palmeiras 4 a 3.')


if __name__ == '__main__':
    main()
