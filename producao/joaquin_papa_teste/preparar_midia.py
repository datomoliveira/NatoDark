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
    # degradê sutil e linhas de estrutura
    for y in range(0, H, 4):
        k = y / H
        c = (int(10 + 8 * k), int(11 + 9 * k), int(15 + 11 * k))
        d.line([(0, y), (W, y)], fill=c, width=4)
    d.rectangle([96, 110, 102, 1810], fill=CRIMSON)
    d.rectangle([96, 110, 160, 116], fill=GOLD)
    d.line([(120, 286), (W - 96, 286)], fill=(58, 34, 40), width=2)
    d.line([(120, 1634), (W - 96, 1634)], fill=(58, 34, 40), width=2)
    d.rectangle([W - 110, 1634, W - 96, 1648], fill=CRIMSON)
    return img


def texto(draw: ImageDraw.ImageDraw, xy, txt: str, size: int, cor=INK,
          bold: bool = True, spacing: int = 8):
    draw.multiline_text(xy, txt, font=font(size, bold), fill=cor, spacing=spacing)


def slide(nome: str, foto: Path | None, kicker: str, titulo: str,
          subtitulo: str, rodape: str):
    img = fundo_noir()
    d = ImageDraw.Draw(img)
    texto(d, (130, 150), kicker, 30, GOLD)
    if foto and foto.exists():
        with Image.open(foto) as f:
            f = f.convert('RGB')
            fw, fh = f.size
            # recorta foto em 4:5, sem bordas de terceiros
            alvo = 4 / 5
            if fw / fh > alvo:
                nw = int(fh * alvo)
                x0 = (fw - nw) // 2
                f = f.crop((x0, 0, x0 + nw, fh))
            else:
                nh = int(fw / alvo)
                y0 = int((fh - nh) * 0.25)
                f = f.crop((0, y0, fw, min(fh, y0 + nh)))
            f = f.resize((880, 1050), Image.LANCZOS)
            f = ImageEnhance.Contrast(f).enhance(1.06)
            img.paste(f, (130, 350))
            d = ImageDraw.Draw(img)
            d.rectangle([130, 350, 1010, 1400], outline=(86, 42, 48), width=3)
            d.rectangle([130, 1388, 300, 1396], fill=CRIMSON)
            texto(d, (130, 1445), titulo, 68, INK)
            texto(d, (130, 1540), subtitulo, 34, MUTED, False)
    else:
        d.rectangle([130, 400, 1010, 405], fill=CRIMSON)
        texto(d, (130, 520), titulo, 92, INK, spacing=14)
        texto(d, (130, 930), subtitulo, 48, GOLD, False, spacing=18)
        d.rectangle([130, 1160, 1010, 1165], fill=(86, 42, 48))
        texto(d, (130, 1230), rodape, 36, MUTED, False, spacing=14)
    if foto and foto.exists():
        texto(d, (130, 1680), rodape, 28, MUTED, False)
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
        # HD 1080x1920: corta topo (marca) e base (legendas/lower-thirds)
        inner = 'crop=1080:979:0:269,scale=1456:1320,crop=1080:1320:188:0'
    else:
        # 854x480: corta placar/ads no topo e marca no rodapé, letterbox Noir
        inner = 'crop=854:221:0:154,scale=1080:280'
    # fundo Noir com linhas de acento + vídeo recortado por cima
    bg = fundo_noir()
    bg_path = PRONTO / '_fundo.png'
    bg.save(bg_path)
    cmd = [
        str(FF), '-hide_banner', '-loglevel', 'error', '-y',
        '-loop', '1', '-framerate', '30', '-i', str(bg_path),
        '-ss', f'{inicio:.2f}', '-t', f'{duracao:.2f}', '-i', str(origem),
        '-filter_complex',
        f'[1:v]trim=start=0:duration={duracao},setpts=PTS-STARTPTS,{inner},'
        f"zoompan=z='1+0.05*on/{max(1,int(duracao*30))}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s="
        + ('1080x1320' if tipo == 'papa' else '1080x280')
        + '[cli];'
        + ('[0:v][cli]overlay=0:300:shortest=1,format=yuv420p[out]' if tipo == 'papa'
           else '[0:v][cli]overlay=0:820:shortest=1,format=yuv420p[out]'),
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
          '11.12.2026  /  CONTRATO DE DOIS ANOS',
          'JOAQUÍN PAPA', 'NOVO TÉCNICO DO FLAMENGO',
          'URUGUAI  •  40 ANOS  •  VINHA DO INDEPENDIENTE DEL VALLE')
    slide('i02_estilo.png', BASE / 'fotos/papa_espn.jpg',
          'IDENTIDADE  /  FÃ DE BIELSA',
          'JOGO DE POSIÇÃO', 'POSSE  •  CONSTRUÇÃO PELO CHÃO  •  RECUPERAÇÃO RÁPIDA',
          'PROTAGONISMO E PRESSÃO TRANSFORMADA EM MOTIVAÇÃO')
    slide('i03_supercopa.png', None,
          'PRIMEIRO GRANDE TESTE  /  2027',
          '24.01.2027', 'FLAMENGO × PALMEIRAS',
          'SUPERCOPA DO BRASIL  •  BRASÍLIA\n2021: FLA NOS PÊNALTIS  •  2023: PAL 4 × 3')


if __name__ == '__main__':
    main()
