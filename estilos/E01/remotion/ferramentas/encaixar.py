"""Encaixe das combinações de texto (reta + serifada) pelos princípios do estilo (PRINCIPIOS-DE-ENCAIXE.md), com a largura
real das letras (medidas.py):
  - a reta de cima começa na borda esquerda da serifada (+10 px, pela inclinação do itálico) e para antes da primeira
    letra alta (t, i, j, acentos, maiúsculas, b d f h k l, números), na lacuna que deixa a reta maior;
  - se nenhuma lacuna comporta a reta com pelo menos 77 px, ela passa por cima e a serifada (a palavra da frente) ganha a
    sombra mínima;
  - a reta de baixo termina na borda direita da serifada;
  - tamanhos visíveis: reta 77–125 px (padrão 86), serifada 144–190 px, conjunto perto de 760 px;
  - as linhas se encaixam ~30 px na vertical (a reta de baixo só encosta).
Depois, quem chama centraliza o CONJUNTO (medidas.centralizar), não cada linha.

combinar(linhas)      → ajustes {x, y, escala[, sombra]} de uma combinação (formatos d · r/d · d/r · r/d/r)
bloco_branco(linhas)  → ajustes do bloco branco (a frase inteira empilhada; cada linha com px, sobrepor, lado, direita, sombra)
"""
from medidas import w_sans, w_ser, fs_dest, _f, SER, RETA

ALTAS = set("tijbdfhklTIJBDFHKLáàâãéêíóôõúçÁÉÍÓÚ0123456789") | set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
SOBREPOR, SOBREPOR_BAIXO = 30, -4          # as linhas se encaixam ~30 px; a reta de baixo só encosta
RETA_MIN, RETA_PADRAO, RETA_TETO = 77, 86, 125
SER_MIN, SER_MAX, BLOCO = 144, 190, 760


def serifada(t):
    """Fonte (F) e escala da serifada: largura perto de 760 px, tamanho visível entre 144 e 190 px."""
    F = fs_dest(t)
    w = w_ser(t, F)
    s = min(max(BLOCO / w, SER_MIN / F), SER_MAX / F)
    return F, s, w


def lacunas(t, F):
    """Lacunas da serifada (px na fonte F, sem escala): do começo até a 1ª letra alta, entre as altas e da última até o fim.
    Devolve [(início, fim, lado)], lado = 'esq' | 'meio' | 'dir' | 'toda'."""
    f = _f(SER, F)
    x = lambda i: f.getlength(t[:i]) - 0.01 * F * i
    altas = [(x(i), x(i + 1)) for i, c in enumerate(t) if c in ALTAS]
    W = x(len(t))
    if not altas:
        return [(0, W, "toda")]
    out = [(0, altas[0][0], "esq")]
    out += [(a[1], b[0], "meio") for a, b in zip(altas, altas[1:])]
    out.append((altas[-1][1], W, "dir"))
    return out


def caixa_dest(F):
    return 0.04 * F, 0.8 * F, 0.12 * F    # margem em cima, altura, margem embaixo (como o Legenda.tsx empilha)


def combinar(linhas):
    """linhas: lista de (tipo 'r'/'d', texto). Devolve os ajustes {x, y, escala[, sombra]} de cada linha."""
    tipos = "".join(t for t, _ in linhas)
    di = tipos.index("d")
    td = linhas[di][1]
    F, sd, wd = serifada(td)
    if di > 0:
        # a serifada pode crescer até 190 px se é isso que faz a reta caber numa lacuna
        wr0 = w_sans(linhas[di - 1][1])
        cabe = lambda s_: max((b - a) * s_ - 18 for a, b, _ in lacunas(td, F)) * RETA / wr0 >= RETA_MIN
        if not cabe(sd) and cabe(SER_MAX / F):
            sd = SER_MAX / F
    esq, dir_ = 540 - wd * sd / 2, 540 + wd * sd / 2
    out = [None] * len(linhas)
    dest = dict(x=0, y=0, escala=round(sd, 3))
    out[di] = dest
    topo, lay = 0, []
    for t, _ in linhas:
        if t == "r":
            lay.append((topo + RETA / 2, RETA / 2)); topo += RETA
        else:
            mt, h, mb = caixa_dest(F); lay.append((topo + mt + h / 2, h / 2)); topo += mt + h + mb
    cd, hd = lay[di]
    hdv = hd * sd
    if di > 0:  # reta em cima
        tr = linhas[di - 1][1]
        wr = w_sans(tr)
        melhor = None   # a lacuna que deixa a reta maior (a da esquerda começa na borda; a da direita termina na borda)
        for a, b, lado in lacunas(td, F):
            ini = esq + a * sd + (10 if lado in ("esq", "toda") else 8)
            fim = esq + b * sd - (8 if lado in ("esq", "meio") else 6)
            pxl = RETA * (fim - ini) / wr
            if melhor is None or pxl > melhor[0]:
                melhor = (pxl, ini, fim, lado)
        px, ini, fim, lado = melhor
        if px >= RETA_MIN:
            px, sombra = min(px, RETA_TETO), False
        else:
            px, sombra, ini, lado = RETA_PADRAO, True, esq + 10, "esq"   # não cabe: por cima, com sombra na da frente
        s = px / RETA
        cr, hr = lay[di - 1]
        # por cima (sombra): a reta só encosta no topo das letras altas (passa ~6 px); na lacuna, entra os 30 px
        y = (6 if sombra else SOBREPOR) + (cd - hdv) - cr - hr * s
        x = ((fim - wr * s / 2) if lado == "dir" else (ini + wr * s / 2) if lado in ("esq", "toda") else (ini + fim) / 2) - 540
        out[di - 1] = dict(x=round(x, 1), y=round(y, 1), escala=round(s, 3))
        if sombra:
            dest["sombra"] = True
    if di < len(linhas) - 1:  # reta embaixo, terminando na borda direita da serifada
        tr = linhas[di + 1][1]
        wr = w_sans(tr)
        s = RETA_PADRAO / RETA
        cr, hr = lay[di + 1]
        y = (cd + hdv) - SOBREPOR_BAIXO - (cr - hr * s)
        x = (dir_ - 6 - wr * s / 2) - 540
        out[di + 1] = dict(x=round(x, 1), y=round(y, 1), escala=round(s, 3))
    return out


def bloco_branco(linhas, esquerda=140):
    """linhas: [{tipo 'r'/'d', texto, px (tamanho visível), sobrepor (px que entra na de cima), lado (ao lado da serifada
    anterior), direita (embaixo, terminando na borda direita da serifada anterior), sombra}]. Devolve os ajustes."""
    cur, lay = 0, []
    for l in linhas:
        if l["tipo"] == "r":
            lay.append(cur + RETA / 2); cur += RETA
        else:
            Fb = fs_dest(l["texto"]); cur += 0.04 * Fb; lay.append(cur + 0.4 * Fb); cur += 0.92 * Fb
    out, fundo, ant = [], 0, None
    for i, l in enumerate(linhas):
        if l["tipo"] == "r":
            s = l["px"] / RETA; w = w_sans(l["texto"]) * s; h = l["px"]
        else:
            Fb = fs_dest(l["texto"]); s = l["px"] / Fb; w = w_ser(l["texto"], Fb) * s; h = 0.8 * l["px"]
        if l.get("direita") and ant:
            esq = ant["dir"] - w - 6
            topo = fundo - l.get("sobrepor", 0)
            centro = topo + h / 2
        elif l.get("lado") and ant:
            esq = ant["dir"] + 0.25 * l["px"]
            centro = ant["fundo"] - 0.1 * ant["px"] - h / 2
        else:
            esq = esquerda + (10 if l["tipo"] == "r" else 0)
            topo = 0 if i == 0 else fundo - l.get("sobrepor", 0)
            centro = topo + h / 2
        info = dict(esq=esq, dir=esq + w, fundo=centro + h / 2, px=l["px"])
        if not l.get("lado"):
            fundo = info["fundo"]
        if l["tipo"] == "d":
            ant = info
        x = esq + w / 2 - 540
        d = dict(x=round(x, 1), y=round(centro - lay[i], 1), escala=round(s, 3))
        if l.get("sombra"):
            d["sombra"] = True
        out.append(d)
    return out
