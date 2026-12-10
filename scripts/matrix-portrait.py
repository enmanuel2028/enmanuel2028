"""Retrato estilo Matrix: la foto hecha de caracteres verdes, como SVG animado.

Uso: python matrix_foto.py <foto.jpg> <salida.svg>
"""
import random
import sys
from collections import deque

import numpy as np
from PIL import Image, ImageFilter, ImageOps

random.seed(7)
src, out = sys.argv[1], sys.argv[2]

COLS = 100                   # rejilla de caracteres
CW, CH = 6.6, 9.0            # tamaño de celda (px)
PAD_TOP = 0
GLYPHS = "0123456789ABCDEFZ:.=*+<>|¦$#@%&ﾊﾐﾋｰｳｼﾅﾓﾆｻﾜﾂｵﾘｱﾎﾃﾏｹﾒｴｶｷﾑﾕﾗｾﾈｽﾀﾇﾍ"
SAFE = "0123456789ABCDEFZ:.=*+<>|$#@%&"   # anchos fiables en cualquier monoespaciada

img = Image.open(src).convert("RGB")
iw, ih = img.size
# Recorte: aire sobre la cabeza y hombros abajo; la rejilla sigue su proporción.
x0, x1 = int(iw * 0.04), int(iw * 0.96)
y0 = int(ih * 0.17)
img = img.crop((x0, y0, x1, ih))
ROWS = round(COLS * CW / CH * img.size[1] / img.size[0])
W, H = COLS * CW, ROWS * CH

small = img.resize((COLS, ROWS), Image.LANCZOS)
rgb = np.asarray(small).astype(float)
mn, mx = rgb.min(axis=2), rgb.max(axis=2)
bgish = (mn > 205) & ((mx - mn) < 28)

# Fondo = celdas claras y grises conectadas con el borde (no toca la piel).
bg = np.zeros_like(bgish)
q = deque([(r, c) for r in range(ROWS) for c in (0, COLS - 1) if bgish[r, c]] +
          [(0, c) for c in range(COLS) if bgish[0, c]])
while q:
    r, c = q.popleft()
    if bg[r, c]:
        continue
    bg[r, c] = True
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        rr, cc = r + dr, c + dc
        if 0 <= rr < ROWS and 0 <= cc < COLS and bgish[rr, cc] and not bg[rr, cc]:
            q.append((rr, cc))

# Luminancia con detalle reforzado (cejas, ojos, boca).
gray = ImageOps.grayscale(img).filter(ImageFilter.UnsharpMask(radius=6, percent=180, threshold=2))
lum = np.asarray(gray.resize((COLS, ROWS), Image.LANCZOS)).astype(float)
person = lum[~bg]
lo, hi = np.percentile(person, 2), np.percentile(person, 99.5)
linear = np.clip((lum - lo) / (hi - lo), 0, 1)
# Mezcla con el rango (ecualización): separa ojos, cejas y boca de la piel.
rank = np.zeros_like(lum)
order = np.argsort(person, kind="stable")
ranks = np.empty(len(person)); ranks[order] = np.linspace(0, 1, len(person))
rank[~bg] = ranks
norm = 0.35 * rank + 0.65 * linear
# Contraste local: lo que es más oscuro que su entorno (ojos, cejas, fosas, labios)
# se hunde, y lo más claro sube. Sin esto la cara es una mancha uniforme.
blur = np.asarray(Image.fromarray((norm * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2))).astype(float) / 255
norm = np.clip(norm + 1.6 * (norm - blur), 0, 1)

LEVELS = ["#0a3d1d", "#0f5a2a", "#137033", "#18893e", "#1fa64b", "#22c55e", "#4ade80", "#86efac", "#c7f9d8", "#f0fff4"]
# Glifos de menos a más «tinta»: el brillo se lee también por la densidad.
POOLS = [".", ".:", ":-", "-=+", "+=<>", "*7I1", "?$Z5", "8E&%", "#B@", "@#"]
level = np.minimum((norm * len(LEVELS)).astype(int), len(LEVELS) - 1)

def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

parts = []
parts.append(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}" role="img" aria-label="Retrato de Santos Enmanuel hecho con caracteres estilo Matrix">
<title>Santos Enmanuel · retrato en código</title>
<style>
text{{font-family:'JetBrains Mono','DejaVu Sans Mono',Consolas,monospace;font-size:9px;white-space:pre}}
.row{{opacity:0;animation:in .5s ease-out forwards}}
@keyframes in{{from{{opacity:0}}to{{opacity:1}}}}
.rain{{animation:fall linear infinite}}
@keyframes fall{{from{{transform:translateY(-{H:.0f}px)}}to{{transform:translateY({H:.0f}px)}}}}
.scan{{animation:scan {ROWS * 0.03 + 0.4:.2f}s linear forwards}}
@keyframes scan{{from{{transform:translateY(0);opacity:.9}}95%{{opacity:.9}}to{{transform:translateY({H:.0f}px);opacity:0}}}}
.fl{{animation:fl 3.2s ease-in-out infinite}}
@keyframes fl{{0%,100%{{opacity:1}}50%{{opacity:.55}}}}
</style>
<defs>
<linearGradient id="tail" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#22c55e" stop-opacity="0"/><stop offset="1" stop-color="#22c55e" stop-opacity="1"/></linearGradient>
<mask id="fondo"><rect width="{W:.0f}" height="{H:.0f}" fill="black"/>''')

# Máscara: la lluvia solo cae sobre el fondo, nunca encima de la cara.
for r in range(ROWS):
    c = 0
    while c < COLS:
        if bg[r, c]:
            s = c
            while c < COLS and bg[r, c]:
                c += 1
            parts.append(f'<rect x="{s * CW:.0f}" y="{r * CH:.0f}" width="{(c - s) * CW:.0f}" height="{CH:.0f}" fill="white"/>')
        else:
            c += 1
parts.append('</mask></defs>')
parts.append(f'<rect width="{W:.0f}" height="{H:.0f}" rx="16" fill="#050b08"/>')

# Lluvia de código de fondo.
parts.append('<g mask="url(#fondo)">')
for col in range(0, COLS, 3):
    n = random.randint(10, 26)
    dur = random.uniform(5, 11)
    delay = -random.uniform(0, dur)
    x = col * CW
    spans = []
    for i in range(n):
        g = random.choice(SAFE)
        op = (i + 1) / n
        color = "#d1fae5" if i == n - 1 else "#22c55e"
        spans.append(f'<tspan x="{x:.0f}" y="{i * CH:.0f}" fill="{color}" fill-opacity="{op * 0.55:.2f}">{esc(g)}</tspan>')
    parts.append(f'<g class="rain" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"><text>{"".join(spans)}</text></g>')
parts.append('</g>')

# Retrato: una fila por nivel de brillo; textLength fija el ancho para que cuadre con cualquier fuente.
for r in range(ROWS):
    delay = 0.4 + r * 0.03
    flicker = random.random() < 0.18
    cls = "row"
    parts.append(f'<g class="{cls}" style="animation-delay:{delay:.2f}s">')
    for li, color in enumerate(LEVELS):
        chars = []
        used = False
        for c in range(COLS):
            if not bg[r, c] and level[r, c] == li:
                chars.append(random.choice(POOLS[li]))
                used = True
            else:
                chars.append(" ")
        if not used:
            continue
        line = "".join(chars).rstrip()
        extra = ' class="fl"' if flicker and li >= 4 else ""
        parts.append(
            f'<text x="0" y="{(r + 1) * CH - 2:.0f}" fill="{color}" textLength="{len(line) * CW:.0f}" lengthAdjust="spacing" xml:space="preserve"{extra}>{esc(line)}</text>'
        )
    parts.append('</g>')

# Línea de escaneo que «dibuja» el retrato.
parts.append(f'<g class="scan"><rect x="0" y="-26" width="{W:.0f}" height="26" fill="url(#tail)" opacity=".35"/><rect x="0" y="-2" width="{W:.0f}" height="2" fill="#bbf7d0"/></g>')
parts.append(f'<rect x=".5" y=".5" width="{W - 1:.0f}" height="{H - 1:.0f}" rx="16" fill="none" stroke="#14532d"/>')
parts.append('</svg>')

with open(out, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(parts))
print(f"{out}: {W:.0f}x{H:.0f}, fondo {bg.sum()} celdas, persona {(~bg).sum()} celdas")
