"""Densidade dos eventos do E01 pela duração do vídeo (uma regra só, usada pelo texto.py e pela trava etapas.py).

- Vídeo curto (até 2 min): as regras de sempre — combinações a cada frase com palavra forte (uma a cada 3–4 s), 2 a 3 blocos
  brancos com 14 s ou mais entre eles, 1 a 2 desenhos.
- Vídeo longo (anúncio ou VSL acima de ~2 min, até 30 min ou mais): a densidade vira proporcional e espaçada, para não
  cansar. Os primeiros 20 s (o gancho) seguem o ritmo do curto; depois, combinações só nos destaques (~1 a cada 10–20 s),
  blocos brancos ~1 a cada 45–60 s (nas trocas de assunto; a trava aceita 40 s ou mais entre dois) e desenhos ~1 a cada
  2–3 min. Zoom de entrada e piscadas só no começo; os sons seguem cada evento.
"""
import math

CURTO_ATE_S = 120          # acima disso, regras de vídeo longo
GANCHO_S = 20              # no vídeo longo, os primeiros 20 s têm a densidade do curto
COMBINACAO_S = (10, 20)    # vídeo longo: uma combinação a cada 10–20 s (depois do gancho)
BRANCO_S = (45, 60)        # vídeo longo: um bloco branco a cada 45–60 s
BRANCO_DIST_MIN_S = 40     # vídeo longo: a trava aceita no mínimo 40 s entre dois blocos brancos
DESENHO_S = (120, 180)     # vídeo longo: um desenho a cada 2–3 min


def longo(dur):
    return dur > CURTO_ATE_S


def regras(dur):
    """Faixas aceitas (mínimo, máximo) para a duração `dur` em segundos."""
    if not longo(dur):
        return dict(longo=False, brancos=(2, 3), dist_branco=14, desenhos=(1, 2), combinacoes=None)
    resto = max(0.0, dur - GANCHO_S)
    return dict(
        longo=True,
        brancos=(max(2, math.floor(dur / BRANCO_S[1])), max(3, math.ceil(dur / BRANCO_S[0]))),
        dist_branco=BRANCO_DIST_MIN_S,
        desenhos=(max(1, math.floor(dur / DESENHO_S[1])), max(2, math.ceil(dur / DESENHO_S[0]))),
        # combinações depois do gancho (os primeiros 20 s têm as do ritmo curto e não contam aqui)
        combinacoes=(max(1, math.floor(resto / COMBINACAO_S[1])), max(2, math.ceil(resto / COMBINACAO_S[0]))),
    )


def texto_regras(dur):
    r = regras(dur)
    base = f"{r['brancos'][0]} a {r['brancos'][1]} blocos brancos, {r['desenhos'][0]} a {r['desenhos'][1]} desenho(s)"
    if r["longo"]:
        base += f", {r['combinacoes'][0]} a {r['combinacoes'][1]} combinações depois dos primeiros {GANCHO_S} s"
    return f"vídeo {'longo' if r['longo'] else 'curto'} ({dur:.0f} s): {base}"
