#!/usr/bin/env python3
"""Gera o icone do launcher e a tela de entrada (presplash) do Atenas.

O Android nao le SVG: o buildozer (icon.filename / presplash.filename no
buildozer.spec) exige PNG. O desenho e o mesmo da logo da tela do chat,
redesenhado aqui com Pillow sobre o verde escuro do tema (#0e1214).

Rode da raiz do repositorio:  python3 tools/gerar_icones.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

try:  # Pillow novo
    LANCZOS = Image.Resampling.LANCZOS
except AttributeError:  # Pillow antigo
    LANCZOS = Image.LANCZOS

FUNDO = "#0e1214"  # o --fundo do body.tela-chat (css/tema.css)
DEST = Path(__file__).resolve().parent.parent / "www" / "icones"
SS = 4  # supersampling: desenha em 4x e reduz (faz o antialias)

COL_CLARA = [(0.0, "#E4E4E7"), (0.45, "#A1A1AA"), (1.0, "#3F3F46")]
COL_SALVIA = [(0.0, "#A3B8A8"), (0.5, "#6B8E76"), (1.0, "#28382D")]
FRONTao = [(0.0, "#D4D4D8"), (0.6, "#71717A"), (1.0, "#3F3F46")]


def hex2rgb(cor):
    cor = cor.lstrip("#")
    return tuple(int(cor[i:i + 2], 16) for i in (0, 2, 4))


def rgba(cor, alpha=1.0):
    r, g, b = hex2rgb(cor)
    return (r, g, b, round(255 * alpha))


def cor_em(stops, t):
    """Cor do gradiente na posicao t (0..1)."""
    if t <= stops[0][0]:
        return hex2rgb(stops[0][1])
    if t >= stops[-1][0]:
        return hex2rgb(stops[-1][1])
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        if t <= p1:
            f = 0.0 if p1 == p0 else (t - p0) / (p1 - p0)
            a, b = hex2rgb(c0), hex2rgb(c1)
            return tuple(round(a[k] + (b[k] - a[k]) * f) for k in range(3))
    return hex2rgb(stops[-1][1])


def grad_h(larg, alt, stops):
    """Gradiente horizontal (como objectBoundingBox x1=0 x2=1)."""
    larg, alt = max(larg, 1), max(alt, 1)
    linha = Image.new("RGB", (larg, 1))
    px = linha.load()
    for x in range(larg):
        px[x, 0] = cor_em(stops, x / max(larg - 1, 1))
    return linha if alt == 1 else linha.resize((larg, alt))


def grad_proj(caixa, p0, p1, stops):
    """Gradiente ao longo do vetor p0->p1 (caso userSpaceOnUse)."""
    x0, y0, x1, y1 = caixa
    vx, vy = p1[0] - p0[0], p1[1] - p0[1]
    den = (vx * vx + vy * vy) or 1
    img = Image.new("RGB", (x1 - x0, y1 - y0))
    px = img.load()
    for y in range(y0, y1):
        for x in range(x0, x1):
            t = ((x - p0[0]) * vx + (y - p0[1]) * vy) / den
            px[x - x0, y - y0] = cor_em(stops, t)
    return img


def desenhar_templo():
    """O desenho da logo em 240x240, transparente, pronto para receber o verde."""
    S = 240 * SS
    cv = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(cv)

    def P(pts):
        return [(x * SS, y * SS) for x, y in pts]

    def rect(x, y, w, h, cor, alpha=1.0):
        d.rectangle([x * SS, y * SS, (x + w) * SS - 1, (y + h) * SS - 1],
                    fill=rgba(cor, alpha))

    def colar(mask, stops, alpha=1.0):
        caixa = mask.getbbox()
        if not caixa:
            return
        g = grad_h(caixa[2] - caixa[0], caixa[3] - caixa[1], stops)
        recorte = mask.crop(caixa)
        if alpha < 1.0:
            recorte = recorte.point(lambda v: int(v * alpha))
        cv.paste(g, (caixa[0], caixa[1]), recorte)

    def forma(pts, stops, alpha=1.0):
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).polygon(P(pts), fill=255)
        colar(mask, stops, alpha)

    # celula: sombra escura e faixa clara dentro do templo
    d.polygon(P([(56, 88), (184, 88), (190, 178), (50, 178)]), fill=rgba("#09090B", 0.72))
    d.polygon(P([(118, 88), (158, 88), (164, 178), (112, 178)]), fill=rgba("#7D9E87", 0.14))

    # frontao (gradiente na diagonal, em coordenadas do desenho)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).polygon(P([(36, 82), (120, 44), (204, 82)]), fill=255)
    caixa = mask.getbbox()
    if caixa:
        g = grad_proj(caixa, (40 * SS, 45 * SS), (200 * SS, 90 * SS), FRONTao)
        cv.paste(g, (caixa[0], caixa[1]), mask.crop(caixa))

    # timpano e cornija
    d.polygon(P([(52, 79), (120, 50), (188, 79)]), fill=rgba("#3F3F46"))
    d.line(P([(52, 79), (120, 50), (188, 79), (52, 79)]),
           fill=rgba("#71717A"), width=SS, joint="curve")
    rect(42, 82, 156, 6, "#A1A1AA")
    rect(45, 88, 150, 4, "#52525B")

    def coluna(tx, clara=True):
        if clara:
            rect(tx, 92, 18, 3.5, "#D4D4D8")
            d.polygon(P([(tx + 2, 95.5), (tx + 16, 95.5),
                         (tx + 14.5, 99), (tx + 3.5, 99)]), fill=rgba("#A1A1AA"))
            stops, sombra = COL_CLARA, "#18181B"
        else:
            rect(tx, 92, 18, 3.5, "#B7CBB8")
            d.polygon(P([(tx + 2, 95.5), (tx + 16, 95.5),
                         (tx + 14.5, 99), (tx + 3.5, 99)]), fill=rgba("#6B8E76"))
            stops, sombra = COL_SALVIA, "#152119"
        forma([(tx + 2, 176), (tx + 16, 176),
               (tx + 14.5, 99), (tx + 3.5, 99)], stops)
        traco = max(1, round(0.9 * SS))
        d.line(P([(tx + 6.5, 100), (tx + 5.8, 175)]), fill=rgba(sombra, 0.45), width=traco)
        d.line(P([(tx + 10.5, 100), (tx + 10.2, 175)]), fill=rgba(sombra, 0.55), width=traco)

    coluna(54)
    coluna(92)
    coluna(130, clara=False)

    # quarta coluna: so a quina do fuste entra no quadro
    forma([(171.2, 118), (177, 114), (183.2, 120), (184, 176), (170, 176)],
          COL_CLARA, alpha=0.85)
    traco = max(1, round(0.9 * SS))
    d.line(P([(174.5, 118), (173.8, 175)]), fill=rgba("#18181B", 0.45), width=traco)
    d.line(P([(178.5, 117), (178.2, 175)]), fill=rgba("#18181B", 0.55), width=traco)

    # estilobata: os degraus da base
    rect(44, 176, 152, 5, "#A1A1AA")
    rect(44, 180, 152, 1.5, "#3F3F46")
    rect(38, 181.5, 164, 5.5, "#71717A")
    rect(38, 186, 164, 1.5, "#27272A")
    rect(32, 187.5, 176, 6.5, "#52525B")

    return cv.resize((240, 240), LANCZOS)


def main():
    templo = desenhar_templo()
    fundo = hex2rgb(FUNDO)
    DEST.mkdir(parents=True, exist_ok=True)

    # icone do launcher: 512x512 e o que o p4a/mipmap espera
    icone = Image.new("RGB", (512, 512), fundo)
    icone.paste(templo, (136, 136), templo)
    icone.save(DEST / "ic_launcher.png")

    # maskable: logo menor (zona segura), para launchers que recortam
    maskable = Image.new("RGB", (512, 512), fundo)
    pequeno = templo.resize((163, 163), LANCZOS)
    maskable.paste(pequeno, (174, 174), pequeno)
    maskable.save(DEST / "ic_launcher_maskable.png")

    # tela de entrada: 1080x1920 (9:16), logo no centro e longe das bordas
    splash = Image.new("RGB", (1080, 1920), fundo)
    grande = templo.resize((420, 420), LANCZOS)
    splash.paste(grande, ((1080 - 420) // 2, (1920 - 420) // 2), grande)
    splash.save(DEST / "presplash.png")

    for nome in ("ic_launcher.png", "ic_launcher_maskable.png", "presplash.png"):
        p = DEST / nome
        print(f"{p.name}  {Image.open(p).size}  {p.stat().st_size} bytes")


if __name__ == "__main__":
    main()
