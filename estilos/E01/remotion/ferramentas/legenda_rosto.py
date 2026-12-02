"""Legenda NUNCA no rosto (regra do estilo): pode pegar um pouco do peito se o vídeo não der espaço, mas nunca a cara.
Para cada elemento de texto (combinação ou palavra), pega a base do rosto na tela no tempo em que o texto aparece
(src/VideoN/enquadramento.json, já com o zoom aplicado) e, se o texto encostaria no rosto, desce o texto até ficar
abaixo do queixo (folga de 40 px). Os blocos brancos não têm rosto e ficam como estão.
Usado pelo texto.py (função ajustar). Em vídeo longo (milhares de palavras e de amostras de rosto) cada texto só olha as
amostras do seu próprio tempo (busca binária), para não ficar lento."""
import bisect, json

ORIGEM_ZOOM_Y = 0.32 * 1920   # o zoom cresce a partir do rosto (50 % 32 %)
FOLGA = 40
LIMITE_BAIXO = 1700           # abaixo disso a interface dos apps de vídeo vertical cobre


def _freio(p):  # cubic-bezier(0.16, 1, 0.3, 1) aproximada (sobe rápido e freia)
    return 1 - (1 - p) ** 4


def escala_zoom(t, janelas_brancas, zoom=1.18, dur=2.0, volta=0.22, saida=0.14):
    s = 1 + (zoom - 1) * _freio(min(1, t / dur))
    for de, ate in janelas_brancas:
        ini = ate - saida
        if ini <= t < ini + dur:
            s += volta * (1 - _freio((t - ini) / dur))
    return s


def altura(el):
    if el["tipo"] == "palavra":
        return 70
    h = 0
    for l in el["bloco"]["linhas"]:
        if l["destaque"]:
            fs = min(190, 940 / (max(len(" ".join(p["t"] for p in l["palavras"] if not p.get("pequena"))), 1) * 0.42))
            h += 0.8 * fs * l.get("escala", 1)
        else:
            h += 70 * l.get("escala", 1)
    return h


def ajustar(elementos, caminho_enquadramento, centro_padrao=1150):
    enq = json.load(open(caminho_enquadramento))
    rostos = sorted(enq["rostoNaTela"], key=lambda r: r["t"])
    tempos = [r["t"] for r in rostos]
    # vídeo que subiu (enquadramento.py: `subida` em px de tela, crescendo com o zoom de entrada; `zoom` maior)
    zoom, subida = enq.get("zoom", 1.18), enq.get("subida", 0)
    brancas = []
    for i, el in enumerate(elementos):
        if el["tipo"] == "bloco" and el["bloco"].get("branco"):
            prox = elementos[i + 1] if i + 1 < len(elementos) else None
            ini = el["bloco"]["linhas"][0]["palavras"][0]["s"]
            fim = (prox["p"]["s"] if prox and prox["tipo"] == "palavra" else prox["bloco"]["linhas"][0]["palavras"][0]["s"]) if prox else ini + 3
            brancas.append((ini, fim))
    descidos = 0
    for i, el in enumerate(elementos):
        if el["tipo"] == "bloco" and el["bloco"].get("branco"):
            continue
        ini = el["p"]["s"] if el["tipo"] == "palavra" else el["bloco"]["linhas"][0]["palavras"][0]["s"]
        prox = elementos[i + 1] if i + 1 < len(elementos) else None
        fim = (prox["p"]["s"] if prox["tipo"] == "palavra" else prox["bloco"]["linhas"][0]["palavras"][0]["s"]) if prox else ini + 1
        bases = [ORIGEM_ZOOM_Y + (r["base"] - ORIGEM_ZOOM_Y) * escala_zoom(r["t"], brancas, zoom=zoom) - subida * _freio(min(1, max(0, r["t"]) / 2.0))
                 for r in rostos[bisect.bisect_left(tempos, ini - 0.25): bisect.bisect_right(tempos, fim + 0.25)]]
        if not bases:
            continue
        h = altura(el)
        minimo = max(bases) + FOLGA + h / 2          # centro mínimo para o topo do texto ficar abaixo do queixo
        centro = min(max(centro_padrao, minimo), LIMITE_BAIXO - h / 2)
        if centro != centro_padrao:
            descidos += 1
            if el["tipo"] == "palavra":
                el["centroY"] = round(centro)
            else:
                el["bloco"]["centroY"] = round(centro)
    return descidos
