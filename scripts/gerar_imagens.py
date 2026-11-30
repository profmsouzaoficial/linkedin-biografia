#!/usr/bin/env python3
"""
Gera os cards da série "Biografia Profissional" para o LinkedIn.

Entrada : conteudo/posts.json
Saída   : imagens/NN-slug.jpg  (1200x1200, RGB, qualidade 88)
          imagens/NN-slug.png  (master sem perdas, para reuso)

Cada card tem:
  - fundo em gradiente (navy) + textura de grade
  - motivo generativo sorteado por capítulo (rede, curvas de nível, onda, treliça)
  - hierarquia tipográfica: período > título > instituição
  - barra de progresso da série na base

Uso:
  python3 scripts/gerar_imagens.py            # gera todas
  python3 scripts/gerar_imagens.py 3 7        # gera só os capítulos 3 e 7
"""

from __future__ import annotations

import json
import math
import random
import re
import sys
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ─────────────────────────────────────────────────────────────────────────────
# Caminhos
# ─────────────────────────────────────────────────────────────────────────────
RAIZ = Path(__file__).resolve().parent.parent
POSTS = RAIZ / "conteudo" / "posts.json"
SAIDA = RAIZ / "imagens"
SAIDA.mkdir(parents=True, exist_ok=True)

FONT_DIR = Path("/usr/share/fonts/opentype/inter")

# ─────────────────────────────────────────────────────────────────────────────
# Identidade visual
# ─────────────────────────────────────────────────────────────────────────────
LADO = 1200
MARGEM = 96

BG_TOPO = (7, 20, 38)
BG_BASE = (14, 39, 64)
TEXTO = (244, 247, 251)
APAGADO = (143, 166, 191)
APAGADO_ESCURO = (96, 116, 138)
ACENTO = (53, 208, 186)      # teal — usado em filetes, progresso, chips
ACENTO2 = (245, 185, 66)     # âmbar — usado no período

MOTIVOS = ("rede", "curvas", "onda", "trelica")


def fonte(peso: str, tamanho: int) -> ImageFont.FreeTypeFont:
    """Carrega uma fonte Inter do sistema.

    peso: "Thin".."Black" (família Inter) ou "Display-Bold" (família Inter Display,
    com métricas mais justas — usada nos títulos grandes).
    """
    nome = f"Inter{peso}.otf" if peso.startswith("Display-") else f"Inter-{peso}.otf"
    caminho = FONT_DIR / nome
    if not caminho.exists():
        raise FileNotFoundError(f"fonte ausente: {caminho}")
    return ImageFont.truetype(str(caminho), tamanho)


# ─────────────────────────────────────────────────────────────────────────────
# Fundo
# ─────────────────────────────────────────────────────────────────────────────
def fundo_gradiente() -> Image.Image:
    """Gradiente vertical suave + brilho radial no canto superior esquerdo."""
    img = Image.new("RGB", (1, LADO))
    px = img.load()
    for y in range(LADO):
        t = y / (LADO - 1)
        # curva suave (ease) para o gradiente não ficar "duro"
        tt = t ** 0.85
        px[0, y] = tuple(
            round(BG_TOPO[i] + (BG_BASE[i] - BG_TOPO[i]) * tt) for i in range(3)
        )
    img = img.resize((LADO, LADO), Image.BILINEAR)

    # brilho radial discreto
    brilho = Image.new("L", (LADO, LADO), 0)
    d = ImageDraw.Draw(brilho)
    d.ellipse((-420, -520, 900, 620), fill=42)
    brilho = brilho.filter(ImageFilter.GaussianBlur(180))
    camada = Image.new("RGB", (LADO, LADO), (34, 72, 112))
    img = Image.composite(camada, img, brilho.point(lambda v: int(v * 0.55)))
    return img


def grade(img: Image.Image) -> None:
    """Grade de pontos muito discreta — textura de 'papel técnico'."""
    d = ImageDraw.Draw(img, "RGBA")
    passo = 40
    for x in range(passo, LADO, passo):
        for y in range(passo, LADO, passo):
            d.point((x, y), fill=(255, 255, 255, 12))


# ─────────────────────────────────────────────────────────────────────────────
# Motivos generativos
# ─────────────────────────────────────────────────────────────────────────────
def _campo_de_trabalho() -> tuple[int, int, int, int]:
    """Área onde o motivo pode aparecer (canto inferior direito, sem competir com o texto)."""
    return (LADO * 0.40, LADO * 0.48, LADO + 120, LADO * 0.84)


def motivo_rede(d: ImageDraw.ImageDraw, rnd: random.Random, caixa) -> None:
    x0, y0, x1, y1 = caixa
    nos = [(rnd.uniform(x0, x1), rnd.uniform(y0, y1)) for _ in range(rnd.randint(16, 22))]
    for i, a in enumerate(nos):
        dist = sorted(((math.dist(a, b), b) for j, b in enumerate(nos) if j != i), key=lambda t: t[0])
        for dist_, b in dist[:2]:
            alfa = int(max(14, 46 - dist_ / 14))
            d.line([a, b], fill=ACENTO + (alfa,), width=1)
    for a in nos:
        r = rnd.choice((2, 2, 3, 4))
        d.ellipse((a[0] - r, a[1] - r, a[0] + r, a[1] + r), fill=ACENTO + (rnd.randint(70, 150),))


def motivo_curvas(d: ImageDraw.ImageDraw, rnd: random.Random, caixa) -> None:
    """Curvas de nível concêntricas — território, relevo, rio."""
    cx = rnd.uniform(caixa[0] - 120, caixa[2] - 240)
    cy = rnd.uniform(caixa[1] + 60, caixa[3] - 120)
    base_r = rnd.uniform(90, 130)
    for k in range(rnd.randint(9, 13)):
        r = base_r + k * rnd.uniform(26, 34)
        pontos = []
        for i in range(181):
            ang = math.radians(i * 2)
            deform = 1 + 0.10 * math.sin(ang * 3 + k * 0.55) + 0.055 * math.cos(ang * 5 - k * 0.3)
            pontos.append((cx + math.cos(ang) * r * deform, cy + math.sin(ang) * r * deform * 0.86))
        alfa = int(max(10, 40 - k * 2.4))
        d.line(pontos, fill=ACENTO + (alfa,), width=1, joint="curve")


def motivo_onda(d: ImageDraw.ImageDraw, rnd: random.Random, caixa) -> None:
    """Soma de senoides — sinal, série temporal, espectro."""
    x0, y0, x1, y1 = caixa
    linhas = rnd.randint(10, 14)
    fase = rnd.uniform(0, 6.28)
    for k in range(linhas):
        ybase = y0 + (y1 - y0) * (k + 1) / (linhas + 1)
        amp = rnd.uniform(8, 26)
        freq = rnd.uniform(2.2, 4.4)
        pontos = []
        for i in range(121):
            x = x0 + (x1 - x0) * i / 120
            y = ybase + amp * math.sin(i / 120 * freq * math.pi * 2 + fase + k * 0.42)
            pontos.append((x, y))
        alfa = int(max(12, 44 - abs(k - linhas / 2) * 4))
        d.line(pontos, fill=ACENTO + (alfa,), width=1, joint="curve")


def motivo_trelica(d: ImageDraw.ImageDraw, rnd: random.Random, caixa) -> None:
    """Treliça de traços curtos em ângulo — estrutura, malha, instrumentação."""
    x0, y0, x1, y1 = caixa
    passo = rnd.uniform(34, 44)
    ang = math.radians(rnd.choice((30, 45, 60, 120, 135)))
    dx, dy = math.cos(ang) * 15, math.sin(ang) * 15
    y = y0
    while y < y1:
        x = x0
        while x < x1:
            alfa = rnd.randint(8, 30)
            d.line([(x - dx, y - dy), (x + dx, y + dy)], fill=ACENTO + (alfa,), width=1)
            x += passo
        y += passo


DESENHOS = {
    "rede": motivo_rede,
    "curvas": motivo_curvas,
    "onda": motivo_onda,
    "trelica": motivo_trelica,
}


# ─────────────────────────────────────────────────────────────────────────────
# Tipografia
# ─────────────────────────────────────────────────────────────────────────────
def largura(texto: str, f: ImageFont.FreeTypeFont) -> float:
    return f.getlength(texto)


def quebrar(texto: str, f: ImageFont.FreeTypeFont, max_largura: float) -> list[str]:
    palavras, linhas, atual = texto.split(), [], ""
    for p in palavras:
        teste = f"{atual} {p}".strip()
        if largura(teste, f) <= max_largura or not atual:
            atual = teste
        else:
            linhas.append(atual)
            atual = p
    if atual:
        linhas.append(atual)
    return linhas


def ajustar_titulo(texto: str, max_largura: float, max_altura: float, max_linhas: int):
    """Reduz o corpo até o título caber na caixa, mantendo hierarquia."""
    for tamanho in range(92, 51, -4):
        f = fonte("Display-Bold", tamanho)
        linhas = quebrar(texto, f, max_largura)
        altura_linha = round(tamanho * 1.13)
        if len(linhas) <= max_linhas and len(linhas) * altura_linha <= max_altura:
            return f, linhas, altura_linha
    f = fonte("Display-Bold", 52)
    linhas = quebrar(texto, f, max_largura)[:max_linhas]
    return f, linhas, round(52 * 1.13)


def texto_espacado(d: ImageDraw.ImageDraw, xy, texto: str, f, preenchimento, espaco: float) -> float:
    """Desenha texto com letter-spacing (Pillow não tem nativo). Retorna a largura final."""
    x, y = xy
    for ch in texto:
        d.text((x, y), ch, font=f, fill=preenchimento)
        x += largura(ch, f) + espaco
    return x - xy[0]


def slug(texto: str) -> str:
    s = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return s[:48].rstrip("-")


# ─────────────────────────────────────────────────────────────────────────────
# Card
# ─────────────────────────────────────────────────────────────────────────────
def _overlay() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """Camada RGBA separada: só assim os alfas realmente se misturam com o fundo."""
    l = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
    return l, ImageDraw.Draw(l, "RGBA")


def desenhar_card(post: dict, total: int) -> Image.Image:
    n = post["n"]
    img = fundo_gradiente()
    grade(img)
    img = img.convert("RGBA")

    # ── 1. motivo generativo (fundo, baixo contraste) ────────────────────────
    camada, d = _overlay()
    rnd = random.Random(1000 + n)
    motivo = post.get("motivo") or MOTIVOS[(n - 1) % len(MOTIVOS)]
    DESENHOS[motivo](d, rnd, _campo_de_trabalho())
    camada.putalpha(camada.getchannel("A").point(lambda v: int(v * 0.75)))
    img = Image.alpha_composite(img, camada)

    # ── 2. numeral gigante do capítulo, sangrando à direita ──────────────────
    camada, d = _overlay()
    f_num = fonte("Display-ExtraBold", 460)
    num = f"{n:02d}"
    larg_num = largura(num, f_num)
    d.text((LADO - larg_num + 70, LADO * 0.50 - 300), num, font=f_num, fill=ACENTO + (26,))
    img = Image.alpha_composite(img, camada)

    # ── 3. elementos de UI translúcidos ──────────────────────────────────────
    camada, d = _overlay()
    y_cab = MARGEM
    d.line([(MARGEM, y_cab + 44), (LADO - MARGEM, y_cab + 44)], fill=(255, 255, 255, 24), width=1)
    for i in range(total):  # trilha do progresso
        passo = (LADO - 2 * MARGEM) / total
        x0 = MARGEM + i * passo
        altura = 5 if i == n - 1 else 3
        cor = ACENTO + ((235 if i == n - 1 else 130),) if i < n else (255, 255, 255, 34)
        d.rounded_rectangle((x0, LADO - MARGEM - 74, x0 + passo - 5, LADO - MARGEM - 74 + altura),
                            radius=2, fill=cor)
    img = Image.alpha_composite(img, camada)

    # ── 4. texto (opaco, direto sobre a imagem) ──────────────────────────────
    d = ImageDraw.Draw(img, "RGBA")

    f_eyebrow = fonte("SemiBold", 19)
    texto_espacado(d, (MARGEM, y_cab), "BIOGRAFIA PROFISSIONAL", f_eyebrow, APAGADO + (255,), 3.4)
    f_cap = fonte("Medium", 19)
    rotulo = f"CAP. {n:02d}/{total:02d}"
    d.text((LADO - MARGEM - largura(rotulo, f_cap), y_cab), rotulo, font=f_cap,
           fill=APAGADO_ESCURO + (255,))

    y = y_cab + 44 + 40
    f_periodo = fonte("SemiBold", 40)
    d.text((MARGEM, y), post["periodo"], font=f_periodo, fill=ACENTO2)
    y += 40 + 50

    max_larg = LADO - 2 * MARGEM
    f_titulo, linhas, alt_linha = ajustar_titulo(
        post["titulo"], max_larg, LADO - y - 360, max_linhas=4
    )
    for linha in linhas:
        d.text((MARGEM, y), linha, font=f_titulo, fill=TEXTO)
        y += alt_linha

    # títulos curtos ganham respiro para o bloco de informação não ficar órfão no topo
    y += 30 + (3 - len(linhas)) * 30
    d.rounded_rectangle((MARGEM, y, MARGEM + 88, y + 6), radius=3, fill=ACENTO + (255,))
    y += 6 + 36

    f_inst = fonte("SemiBold", 29)
    for linha in quebrar(post.get("instituicao", ""), f_inst, max_larg - 40)[:2]:
        d.text((MARGEM, y), linha, font=f_inst, fill=TEXTO)
        y += 37
    if post.get("local"):
        y += 4
        d.text((MARGEM, y), post["local"], font=fonte("Regular", 24), fill=APAGADO + (255,))
        y += 32

    if post.get("sinopse"):
        y += 22
        f_sin = fonte("Light", 25)
        for linha in quebrar(post["sinopse"], f_sin, max_larg - 30)[:2]:
            d.text((MARGEM, y), linha, font=f_sin, fill=(186, 203, 221, 255))
            y += 33

    chips = post.get("chips") or []
    if chips:
        y += 26
        f_chip = fonte("Medium", 20)
        x = MARGEM
        for c in chips[:4]:
            w = largura(c, f_chip) + 40
            if x + w > LADO - MARGEM:
                break
            d.rounded_rectangle((x, y, x + w, y + 42), radius=21,
                                fill=(19, 62, 74, 255), outline=ACENTO + (150,), width=1)
            d.text((x + 20, y + 9), c, font=f_chip, fill=(150, 228, 215, 255))
            x += w + 12

    # rodapé
    y_ass = LADO - MARGEM - 38
    d.text((MARGEM, y_ass), "Prof. Dr. Márcio Luís Moreira de Souza",
           font=fonte("Medium", 22), fill=(210, 222, 236, 255))
    direita = "UFJF/GV  ·  Ciência de Dados & IA"
    f_dir = fonte("Regular", 21)
    d.text((LADO - MARGEM - largura(direita, f_dir), y_ass + 1), direita,
           font=f_dir, fill=APAGADO_ESCURO + (255,))

    return img.convert("RGB")


def main(argv: list[str]) -> int:
    dados = json.loads(POSTS.read_text(encoding="utf-8"))
    posts = dados["posts"] if isinstance(dados, dict) else dados
    alvo = {int(a) for a in argv[1:]} if len(argv) > 1 else None
    total = len(posts)

    for p in posts:
        if alvo and p["n"] not in alvo:
            continue
        img = desenhar_card(p, total)
        nome = f"{p['n']:02d}-{slug(p['titulo'])}"
        img.save(SAIDA / f"{nome}.png", optimize=True)
        img.save(SAIDA / f"{nome}.jpg", quality=88, optimize=True, progressive=True)
        p["imagem"] = f"{nome}.jpg"
        print(f"  ✓ {nome}.jpg")

    # grava o nome de arquivo de volta no plano (usado pelo fluxo do n8n)
    if isinstance(dados, dict):
        dados["posts"] = posts
        POSTS.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
