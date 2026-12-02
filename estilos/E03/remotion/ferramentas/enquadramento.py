#!/usr/bin/env python3
"""Emendas do bruto (cortes secos já gravados no vídeo) + onde está a cabeça a cada 0,5 s → src/VideoN/enquadramento.json.

  ../../../py ferramentas/enquadramento.py VideoN          (rodar de estilos/E03/remotion; o preparar.py já chama)

Tudo no Mac e leve: o ffmpeg decodifica o bruto em 160 px de largura para achar as emendas (diferença entre quadros
seguidos) e tira 2 quadros por segundo em 640 px para o detector de rosto do macOS (<raiz>/ferramentas/bin/rostos).
Cada amostra = mediana de 2,5 s (±1,25 s) sem atravessar emenda. Coordenadas em px do bruto.
"""
import bisect, os, subprocess, sys, tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comum as C  # noqa: E402


def emendas_do_bruto(bruto, info):
    """Diferença média entre quadros seguidos (160 px, cinza), lida do ffmpeg em blocos: a memória fica pequena mesmo
    num bruto de 30 min (o vídeo inteiro em 160 px passaria de 700 MB)."""
    w = 160
    h = int(round(w * info["h"] / info["w"] / 2) * 2)
    tam = w * h
    proc = subprocess.Popen(C.NICE + [C.ferramenta("ffmpeg"), "-v", "error", "-hwaccel", "videotoolbox", "-i", bruto, "-an", "-vf",
                                      f"fps={C.FPS},scale={w}:{h},format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    d, ant = [0.0], None
    while True:
        buf = proc.stdout.read(tam * 600)  # 20 s por vez
        n = len(buf) // tam
        if n == 0:
            break
        g = np.frombuffer(buf[: n * tam], np.uint8).reshape(n, h, w).astype(np.int16)
        if ant is not None:
            g = np.concatenate([ant[None], g])
        d += list(np.abs(np.diff(g, axis=0)).mean(axis=(1, 2)))
        ant = g[-1]
    if proc.wait() != 0:
        sys.exit("PAROU: o ffmpeg não leu o bruto (enquadramento)")
    d = np.array(d)
    base = float(np.median(d[d > 0])) if np.any(d > 0) else 1.0
    achadas = []
    for i in range(1, len(d)):
        viz = np.concatenate([d[max(1, i - 6):i], d[i + 1:i + 7]])
        ref = max(float(np.median(viz)) if len(viz) else base, base, 0.5)
        if d[i] > 4 * ref and d[i] > 3.0:
            achadas.append(round(i / C.FPS, 3))
    em = []
    for e in achadas:
        if not em or e - em[-1] > 0.2:
            em.append(e)
    return em, base


def rostos_a_cada_meio_segundo(bruto, info):
    tmp = tempfile.mkdtemp(prefix="e03-enq-")
    subprocess.run(C.NICE + [C.ferramenta("ffmpeg"), "-v", "error", "-hwaccel", "videotoolbox", "-i", bruto, "-an", "-vf", "fps=2,scale=640:-2",
                             "-q:v", "3", os.path.join(tmp, "q%05d.jpg")], check=True)
    arqs = sorted(f for f in os.listdir(tmp) if f.endswith(".jpg"))
    subprocess.run([C.binario("rostos"), tmp, os.path.join(tmp, "r.json")], check=True, capture_output=True)
    rs = sorted(C.ler_json(os.path.join(tmp, "r.json")), key=lambda r: r.get("i", 0))
    W, H = info["w"], info["h"]
    brutas = []
    for k, r in enumerate(rs[: len(arqs)]):
        t = round(k * 0.5, 3)
        if t > info["dur"]:
            break
        if "x" in r:
            brutas.append({"t": t, "cx": (r["x"] + r["w"] / 2) * W, "cy": (r["y"] + r["h"] / 2) * H, "rl": r["w"] * W})
        else:
            brutas.append({"t": t})
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    return brutas


def main(v):
    C.validar_video(v)
    bruto = os.path.join(C.PUBLIC, v, "bruto.mp4")
    if not os.path.exists(bruto):
        sys.exit(f"PAROU: falta {bruto} (rode o preparar.py)")
    info = C.sondar(bruto)
    em, base = emendas_do_bruto(bruto, info)
    print(f"emendas: {len(em)} ({em[:20]}{' …' if len(em) > 20 else ''}) | diferença típica {base:.2f}")
    brutas = rostos_a_cada_meio_segundo(bruto, info)
    com = [b for b in brutas if "cx" in b]
    if not com:
        sys.exit("PAROU: o detector não achou rosto em nenhum quadro (o E03 precisa de uma pessoa falando de frente)")
    # trecho de cada amostra pela busca binária e vizinhos pelo índice (amostras a cada 0,5 s): linear no tamanho do
    # vídeo (o jeito antigo comparava todas com todas e travava num bruto de 30 min com muitas emendas)
    for b in brutas:
        b["trecho"] = bisect.bisect_right(em, b["t"])
    por_trecho = {}
    for x in com:
        por_trecho.setdefault(x["trecho"], []).append(x)
    amostras = []
    for k, b in enumerate(brutas):
        viz = [x for x in brutas[max(0, k - 2): k + 3] if "cx" in x and x["trecho"] == b["trecho"]]
        if not viz:
            viz = por_trecho.get(b["trecho"]) or com  # sem rosto por perto: a mediana do trecho inteiro
        med = lambda kk: int(round(float(np.median([x[kk] for x in viz]))))  # noqa: E731
        amostras.append({"t": b["t"], "cabeca": {"cx": med("cx"), "cy": med("cy"), "rosto_larg": med("rl")}})
    C.gravar_json(os.path.join(C.SRC, v, "enquadramento.json"), {
        "video": f"{v}/bruto.mp4", "fonte": {"w": info["w"], "h": info["h"], "fps": round(info["fps"], 3), "dur_s": round(info["dur"], 3)},
        "como_ler": "Uma amostra a cada 0,5 s. cabeca = centro do rosto (Vision, bin/rostos), px do bruto, mediana de 2,5 s sem atravessar emenda.",
        "passo_s": 0.5, "emendas": em, "amostras": amostras}, indent=0)
    print(f"ok: src/{v}/enquadramento.json ({len(amostras)} amostras, {len(brutas) - len(com)} sem rosto)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
