"""Medidas reais do texto (larguras pelas fontes), iguais ao desenho do Legenda.tsx, para achar a caixa do conjunto."""
import os
from PIL import ImageFont
_FONTES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public", "fontes")
SANS, SER = os.path.join(_FONTES, "InterTight-wght.ttf"), os.path.join(_FONTES, "InstrumentSerif-Italic.ttf")
RETA, GAP_RETA = 70, 0.32
_cache = {}
def _f(path, fs, peso=None):
    k = (path, int(fs), peso)
    if k not in _cache:
        f = ImageFont.truetype(path, int(fs))
        if peso: f.set_variation_by_axes([peso])
        _cache[k] = f
    return _cache[k]
def w_sans(t, fs=RETA):
    ws = [_f(SANS, fs, 700).getlength(x) - 0.02 * fs * len(x) for x in t.split()]
    return sum(ws) + GAP_RETA * fs * (len(ws) - 1)
def w_ser(t, fs):
    return _f(SER, fs).getlength(t) - 0.01 * fs * len(t)
def fs_dest(t):
    return min(190, 940 / (max(len(t), 1) * 0.42))

def bordas_linha(linha):
    """(esquerda, direita) visíveis da linha no quadro de 1080, com x e escala aplicados."""
    x, s = linha.get("x", 0), linha.get("escala", 1)
    ps = linha["palavras"]
    if not linha["destaque"]:
        w = w_sans(" ".join(p["t"] for p in ps)) * s
        c = 540 + x
        return c - w / 2, c + w / 2
    grande = " ".join(p["t"] for p in ps if not p.get("pequena"))
    F = fs_dest(grande)
    if not any(p.get("pequena") for p in ps):
        # várias palavras grandes na mesma linha: largura total com o espaço de 0,2 em
        w = (sum(w_ser(p["t"], F) for p in ps) + 0.2 * F * (len(ps) - 1)) * s
        c = 540 + x
        return c - w / 2, c + w / 2
    # linha com pequena: [pequena 0,42 em, margem −0,3 em] espaço 0,2 em [grande]
    itens = []
    for p in ps:
        if p.get("pequena"):
            fp = 0.42 * F; w = w_ser(p["t"], fp); itens.append((w, w - 0.3 * fp, p))
        else:
            w = w_ser(p["t"], F); itens.append((w, w, p))
    roww = sum(adv for _, adv, _ in itens) + 0.2 * F * (len(itens) - 1)
    pos = 540 + x - roww / 2
    esq, dir_ = 1e9, -1e9
    for w, adv, p in itens:
        c = pos + w / 2 + p.get("dx", 0); sw = w * p.get("escala", 1) * s
        esq, dir_ = min(esq, c - sw / 2), max(dir_, c + sw / 2)
        pos += adv + 0.2 * F
    return esq, dir_

def centralizar(linhas):
    """Desloca todas as linhas juntas para o centro do conjunto ficar em x = 540. Devolve o deslocamento."""
    b = [bordas_linha(l) for l in linhas]
    centro = (min(e for e, _ in b) + max(d for _, d in b)) / 2
    d = round(540 - centro, 1)
    for l in linhas:
        l["x"] = round(l.get("x", 0) + d, 1)
    return d
