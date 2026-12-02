"""O recorte em pé de um quadro do vídeo, igual ao da composição (mesmo centro do enquadramento, mesmo passo lateral)."""
import json
from comum import sondar


def centro_em(enq, t):
    v = enq["centroInicial"]
    for m in enq["movimentos"]:
        if t >= m["ate"]:
            v = m["c1"]
        elif t > m["de"]:
            p = (t - m["de"]) / (m["ate"] - m["de"])
            if not m.get("lin"):
                p = p * p * (3 - 2 * p)
            return m["c0"] + (m["c1"] - m["c0"]) * p
    return v


def filtro_recorte(video, caminho_enq, t):
    """Filtro do ffmpeg que deixa o quadro em 1080×1920 como a composição mostra (antes do zoom)."""
    info = sondar(video)
    enq = json.load(open(caminho_enq))
    larg = info["largura"] * 1920 / info["altura"]          # largura com a altura em 1920
    if larg < 1080:                                          # mais estreito que 9:16: preenche a largura
        return "scale=1080:-2,crop=1080:1920:0:(ih-1920)/2"
    larg = int(round(larg / 2) * 2)
    x = min(max(0, larg * centro_em(enq, t) - 540), larg - 1080) - enq.get("lado", 0)
    x = int(round(min(max(0, x), larg - 1080)))
    return f"scale={larg}:1920,crop=1080:1920:{x}:0"
