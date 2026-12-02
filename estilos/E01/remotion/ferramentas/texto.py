"""Linha do tempo do texto de um vídeo (skill habilidades/legenda.md), pela transcrição:
  - frases pela pontuação e pelas pausas (> 0,4 s), no máximo 7 palavras;
  - blocos brancos: frases de 6 a 12 palavras, nunca nos primeiros 4 s (ou os escolhidos à mão no 2º argumento).
    Vídeo curto (até 2 min): 2 a 3, com 14 s ou mais entre eles. Vídeo longo: ~1 a cada 45–60 s, de preferência na
    frase que abre um assunto (depois de ponto final ou de pausa), nunca nos últimos 8 s (densidade.py);
  - combinações (reta em cima + a palavra mais forte na serifada) em frases alternadas com palavra forte, fora dos blocos;
    no vídeo longo, assim só nos primeiros 20 s (o gancho); depois, só nos destaques: ~1 a cada 10–20 s, a frase com a
    palavra mais forte de cada janela;
  - o resto, uma palavra por vez;
  - encaixe calculado (encaixar.py), o conjunto centralizado (medidas.centralizar) e o texto descido para baixo do queixo
    onde o rosto estiver baixo (legenda_rosto.ajustar).

  ../../../py ferramentas/texto.py VideoN                     # escolha automática dos blocos brancos
  ../../../py ferramentas/texto.py VideoN "12.4-15.1,38-41.6" # blocos brancos à mão: palavras que começam nesses intervalos (s)

Lê public/VideoN/transcricao.json e src/VideoN/enquadramento.json; grava src/VideoN/texto.json e mostra cada combinação.
"""
import json, os, re, sys
from comum import duracao_do_video, no_projeto, nome_video
from densidade import BRANCO_S, COMBINACAO_S, GANCHO_S, regras, texto_regras
from medidas import centralizar, fs_dest, w_ser, RETA
from encaixar import combinar, bloco_branco
from legenda_rosto import ajustar

v = nome_video(sys.argv[1]) if len(sys.argv) > 1 else sys.exit(__doc__)
no_projeto()
for f in (f"public/{v}/transcricao.json", f"src/{v}/enquadramento.json"):
    if not os.path.exists(f):
        sys.exit(f"PAROU: falta {f}")


def juntar(palavras):
    """Junta pedaços que a transcrição separa: 'e' + '-book', 'R' + '$200' + ',00', '$1' + '.000' + ',00', '%'."""
    out = []
    for p in palavras:
        w = p["w"]
        if out and (w == "%" or w.startswith("-") or re.match(r"^[.,]\d", w) or (w.startswith("$") and out[-1]["w"] == "R")):
            q = out[-1]
            q["w"] = q["w"] + w if not w.startswith("$") else "R" + w
            q["e"] = p["e"]
        else:
            out.append(dict(p))
    for q in out:
        q["w"] = re.sub(r"^R\$", "R$ ", q["w"]).replace(",00", "")
    return out


brutas = [p for p in json.load(open(f"public/{v}/transcricao.json"))["palavras"] if p["w"].strip()]
J = juntar([dict(p) for p in brutas])
P = [dict(t=re.sub(r"[.,;:!?]", "", p["w"]) if not p["w"].startswith("R$") else p["w"].rstrip(".,;:!?"), s=p["s"], e=p["e"]) for p in J]
keep = [i for i, p in enumerate(P) if p["t"]]
J = [J[i] for i in keep]; P = [P[i] for i in keep]

# ---- frases e escolha ----
PARADAS = set("a o e é as os um uma uns umas de do da dos das no na nos nas em pra pro por que se ele ela eles elas eu você te me mais só aí isso essa esse aqui lá tá vai ser ter dá faz assim não sim então mas ou com sua seu meu minha mesmo mesma porque quem qual esta este nada tudo coisa já também muito quando como foi são era tem tinha".split())
frases, atual = [], []
for i, p in enumerate(J):
    atual.append(i)
    prox = J[i + 1] if i + 1 < len(J) else None
    if not prox or re.search(r"[.?!]$", p["w"]) or (prox["s"] - p["e"] > 0.4) or (p["w"].endswith(",") and len(atual) >= 4) or len(atual) >= 7:
        frases.append(atual); atual = []


def forte(fr, minimo=5):
    """A palavra mais forte da frase: a mais longa fora das palavras de ligação."""
    c = [k for k in fr if P[k]["t"].lower() not in PARADAS and len(P[k]["t"]) >= minimo]
    return max(c, key=lambda k: len(P[k]["t"])) if c else None


try:
    DUR = duracao_do_video(v)
except Exception:  # noqa: BLE001
    DUR = P[-1]["e"] if P else 0
R = regras(DUR)


def abre_assunto(fi):
    """Frase que abre uma ideia: a primeira, ou a que vem depois de ponto final ou de uma pausa de 0,6 s ou mais."""
    if fi == 0:
        return True
    ant, ini = frases[fi - 1][-1], frases[fi][0]
    return bool(re.search(r"[.?!]$", J[ant]["w"])) or P[ini]["s"] - P[ant]["e"] >= 0.6


def na_janela(cands, lo, hi, nota):
    """Da lista (fi, tempo), a de maior nota dentro de [lo, hi]; sem nenhuma, a primeira depois de hi."""
    dentro = [c for c in cands if lo <= c[1] <= hi]
    if dentro:
        return max(dentro, key=nota)
    depois = [c for c in cands if c[1] > hi]
    return depois[0] if depois else None


BLOCOS, ultimo = [], -99
if not R["longo"]:
    for fr in frases:
        if 6 <= len(fr) <= 12 and P[fr[0]]["s"] > 4 and P[fr[0]]["s"] - ultimo >= 14 and len(BLOCOS) < 3:
            BLOCOS.append(fr); ultimo = P[fr[0]]["s"]
else:
    # um bloco a cada 45–60 s: na janela, a frase que abre assunto e fica mais perto do meio da janela
    cands = [(fi, P[fr[0]]["s"]) for fi, fr in enumerate(frases) if 6 <= len(fr) <= 12 and 4 < P[fr[0]]["s"] < DUR - 8]
    lo, hi = GANCHO_S, BRANCO_S[1]
    while True:
        meio = (lo + hi) / 2
        c = na_janela(cands, lo, hi, lambda c: (abre_assunto(c[0]), -abs(c[1] - meio)))
        if not c:
            break
        BLOCOS.append(frases[c[0]])
        lo, hi = c[1] + BRANCO_S[0], c[1] + BRANCO_S[1]
if len(sys.argv) > 2:
    BLOCOS = []
    for faixa in sys.argv[2].split(","):
        lo, hi = (float(x) for x in faixa.split("-"))
        BLOCOS.append([k for k, p in enumerate(P) if lo - 0.01 <= p["s"] <= hi + 0.01])
bl_idx = {j for fr in BLOCOS for j in fr}
COMBINACOES, possiveis = [], []
for fi, fr in enumerate(frases):
    if set(fr) & bl_idx:
        continue
    k = forte(fr)
    antes = [j for j in fr if j < k][-3:] if k is not None else []
    if k is None or not antes:
        continue
    if not R["longo"] or P[fr[0]]["s"] < GANCHO_S:
        if fi % 2 == 1 and fi != 0:
            continue
        COMBINACOES.append((str(len(COMBINACOES) + 1), [("r", antes), ("d", [k])]))
    else:
        possiveis.append((fi, P[fr[0]]["s"], antes, k))
if R["longo"]:
    # depois do gancho, só nos destaques: em cada janela de 10–20 s, a frase com a palavra forte mais longa
    lo = max([P[sp[0][1][0]]["s"] for _, sp in COMBINACOES] + [GANCHO_S - COMBINACAO_S[0]]) + COMBINACAO_S[0]
    while True:
        c = na_janela(possiveis, lo, lo + COMBINACAO_S[1] - COMBINACAO_S[0], lambda c: len(P[c[3]]["t"]))
        if not c:
            break
        COMBINACOES.append((str(len(COMBINACOES) + 1), [("r", c[2]), ("d", [c[3]])]))
        lo = c[1] + COMBINACAO_S[0]


def spec_bloco(fr):
    """Bloco branco: as palavras antes do clímax em linhas retas de até 3 palavras, o clímax na serifada (a maior, até
    900 px de largura), o resto em linhas retas embaixo."""
    k = forte(fr, 4) or fr[0]
    antes, depois = [j for j in fr if j < k], [j for j in fr if j > k]
    ch = lambda L: [L[i:i + 3] for i in range(0, len(L), 3)]
    s = []
    for n, g in enumerate(ch(antes)):
        s.append((["r", g], dict(px=84, sobrepor=-30 if n else 0)))
    tk = P[k]["t"]; Fk = fs_dest(tk)
    px = min(230, int(900 * Fk / w_ser(tk, Fk)))
    s.append((["d", [k]], dict(px=px, sobrepor=6 if antes else 0, sombra=bool(antes))))
    for g in ch(depois):
        s.append((["r", g], dict(px=84, sobrepor=-30)))
    return s


BLOCOS = [(f"B{i + 1}", fr, spec_bloco(fr)) for i, fr in enumerate(BLOCOS) if fr]

texto = lambda idx: " ".join(P[i]["t"] for i in idx)
usadas, elementos, relatorio = set(), [], []
for n, spec in COMBINACOES:
    aj = combinar([(t, texto(idx)) for t, idx in spec])
    linhas = []
    for (t, idx), a in zip(spec, aj):
        linhas.append(dict(destaque=(t == "d"), palavras=[dict(P[i]) for i in idx], x=a["x"], y=a["y"], escala=a["escala"], sombra=a.get("sombra", False)))
        usadas.update(idx)
    centralizar(linhas)
    relatorio.append(f"{n}: " + " / ".join(("[" if l["destaque"] else "") + " ".join(p["t"] for p in l["palavras"]) + ("]" if l["destaque"] else "")
                                         + f" {round((fs_dest(' '.join(p['t'] for p in l['palavras'])) if l['destaque'] else RETA) * l['escala'])}px"
                                         + (" sombra" if l["sombra"] else "") for l in linhas))
    elementos.append(dict(tipo="bloco", bloco=dict(linhas=linhas), _ini=P[spec[0][1][0]]["s"]))

for n, idx_frase, spec in BLOCOS:
    aj = bloco_branco([dict(tipo=t, texto=texto(idx), **o) for (t, idx), o in spec])
    linhas = []
    for ((t, idx), o), a in zip(spec, aj):
        linhas.append(dict(destaque=(t == "d"), palavras=[dict(P[i]) for i in idx], x=a["x"], y=a["y"], escala=a["escala"], sombra=a.get("sombra", False)))
    usadas.update(idx_frase)
    dl = centralizar(linhas)
    elementos.append(dict(tipo="bloco", bloco=dict(linhas=linhas, branco=True, centroY=960), _ini=P[idx_frase[0]]["s"]))
    relatorio.append(f"{n} (bloco branco, {P[idx_frase[0]]['s']:.2f}–{P[idx_frase[-1]]['e']:.2f} s): {texto(idx_frase)} · deslocado {dl:+.0f} px")

for i, p in enumerate(P):
    if i not in usadas:
        elementos.append(dict(tipo="palavra", p=p, _ini=p["s"]))
elementos.sort(key=lambda e: e.pop("_ini"))
print(texto_regras(DUR))
print("\n".join(relatorio))
print("textos descidos para não pegar o rosto:", ajustar(elementos, f"src/{v}/enquadramento.json"))
json.dump(elementos, open(f"src/{v}/texto.json", "w"), ensure_ascii=False, indent=1)
print(f"ok: src/{v}/texto.json · {len(COMBINACOES)} combinações, {len(BLOCOS)} blocos brancos, "
      f"{sum(e['tipo'] == 'palavra' for e in elementos)} palavras soltas")
