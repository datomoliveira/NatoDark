"""Gera clipes vídeo→vídeo distintos (sem slides) para a reportagem de ~1 min.

Cada bloco de 5s vem de um trecho diferente das fontes, com enquadramento
limpo (sem marcas/legendas de terceiros) e sem repetição de cena.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import preparar_midia as pm

OUT = pm.BASE / 'pronto_v3'
OUT.mkdir(parents=True, exist_ok=True)
pm.PRONTO = OUT

PAPA = pm.MIDIA / 'ge_papa_hd.mp4'
SUPER = pm.MIDIA / 'yt_mBV2TsUFTBg.f135.mp4'

TRECHOS = [
    ('r01_papa.mp4', PAPA, 20.0, 5.3, 'papa'),
    ('r02_lance.mp4', SUPER, 105.5, 5.3, 'lance'),
    ('r03_papa.mp4', PAPA, 35.0, 5.3, 'papa'),
    ('r04_lance.mp4', SUPER, 120.0, 5.3, 'lance'),
    ('r05_papa.mp4', PAPA, 52.0, 5.3, 'papa'),
    ('r06_papa.mp4', PAPA, 65.0, 5.3, 'papa'),
    ('r07_lance.mp4', SUPER, 139.5, 5.3, 'lance'),
    ('r08_papa.mp4', PAPA, 75.0, 5.3, 'papa'),
    ('r09_papa.mp4', PAPA, 88.0, 5.3, 'papa'),
    ('r10_papa.mp4', PAPA, 104.0, 5.3, 'papa'),
    ('r11_lance.mp4', SUPER, 150.0, 5.3, 'lance'),
    ('r12_papa.mp4', PAPA, 115.0, 5.3, 'papa'),
    ('r13_papa.mp4', PAPA, 126.0, 5.3, 'papa'),
    ('r14_lance.mp4', SUPER, 158.0, 5.3, 'lance'),
    ('r15_papa.mp4', PAPA, 136.0, 5.3, 'papa'),
    ('r16_papa.mp4', PAPA, 28.0, 5.3, 'papa'),
    ('r17_papa.mp4', PAPA, 44.0, 5.3, 'papa'),
    ('r18_papa.mp4', PAPA, 96.0, 5.3, 'papa'),
    ('r19_papa.mp4', PAPA, 142.0, 5.3, 'papa'),
]

if __name__ == '__main__':
    for nome, origem, ini, dur, tipo in TRECHOS:
        pm.segmento_video(nome, origem, ini, dur, tipo)
