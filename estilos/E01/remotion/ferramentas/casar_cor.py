"""Cor casada com a imagem de referência (regra do estilo): casamento de histograma canal por canal, misturado 50 % com a
reta (topo 0,72), para não estourar o rosto. Grava as 3 curvas (17 pontos, 0 a 1) em src/VideoN/cor.json, que a
composição lê; a saturação (1,3) fica na composição.

  ../../../py ferramentas/casar_cor.py VideoN [--seg S] [--mistura 0.5]

- o quadro é tirado no tempo S (padrão: 40 % do vídeo), já recortado como a composição mostra (enquadramento antes);
  vídeo longo (acima de 2 min, sem --seg): 5 quadros espalhados (20, 35, 50, 65 e 80 %), para a luz de um trecho só não
  decidir a cor do vídeo inteiro;
- referência: estilos/E01/referencias/referencia-cor.png (a paleta da imagem de referência do estilo);
- mede referência, antes e depois (média RGB, saturação, luz p5/p50/p95) e grava a comparação antes | depois numa imagem
  em out/VideoN-cor.jpg para conferir. Se a luz alta (p95) passar da referência, o rosto pode estourar: baixar --mistura.
"""
import argparse, json, os, shutil, subprocess, tempfile
import numpy as np
from PIL import Image
from comum import ESTILO, no_projeto, nome_video, programa, sondar, video_do_projeto
from densidade import longo
from recorte import filtro_recorte

PONTOS = 17
TOPO = 0.72        # ponto mais claro: as luzes ficam baixas, como na referência
SATURACAO = 1.3    # aplicada depois das curvas (na composição)
REFERENCIA = os.path.join(ESTILO, "referencias", "referencia-cor.png")


def carregar(caminho):
    return np.asarray(Image.open(caminho).convert("RGB").resize((1080, 1920))).astype(float)


def medir(a):
    mx, mn = a.max(2), a.min(2)
    return dict(rgb=a.reshape(-1, 3).mean(0).round(1).tolist(),
                saturacao=round(float(((mx - mn) / np.maximum(mx, 1)).mean()), 3),
                luz_p5_p50_p95=np.percentile(a.mean(2), [5, 50, 95]).round(1).tolist())


def curvas(quadro, ref, mistura):
    xs = np.linspace(0, 255, PONTOS)
    q = np.linspace(0, 1, 1001)
    reta = np.linspace(0, TOPO, PONTOS)
    out = []
    for c in range(3):
        t = np.interp(xs, np.quantile(quadro[..., c], q), np.quantile(ref[..., c], q))
        t = np.maximum.accumulate(t) / 255
        t[-1] = TOPO
        out.append((mistura * t + (1 - mistura) * reta).round(4).tolist())
    return out


def aplicar(a, cv):
    xs = np.linspace(0, 255, PONTOS)
    o = np.stack([np.interp(a[..., c], xs, np.array(cv[c]) * 255) for c in range(3)], -1)
    luma = (o * [0.2126, 0.7152, 0.0722]).sum(-1, keepdims=True)
    return np.clip(luma + (o - luma) * SATURACAO, 0, 255)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--seg", type=float); ap.add_argument("--mistura", type=float, default=0.5)
    a = ap.parse_args()
    v = nome_video(a.video)
    no_projeto()
    video = video_do_projeto(v)
    enq = f"src/{v}/enquadramento.json"
    if not os.path.exists(enq) or not json.load(open(enq)).get("video"):
        raise SystemExit(f"PAROU: falta o enquadramento (rode antes: ../../../py ferramentas/enquadramento.py {v})")
    dur = sondar(video)["duracao"]
    if a.seg is not None:
        segs = [a.seg]
    else:
        segs = [round(dur * f, 2) for f in ((0.2, 0.35, 0.5, 0.65, 0.8) if longo(dur) else (0.4,))]
    seg = segs[len(segs) // 2]
    pasta = tempfile.mkdtemp()
    try:
        quadros = []
        for n, s_ in enumerate(segs):
            arq = os.path.join(pasta, f"quadro{n}.png")
            subprocess.run(["nice", "-n", "15", programa("ffmpeg"), "-v", "error", "-y", "-ss", str(s_), "-i", video, "-frames:v", "1",
                            "-vf", filtro_recorte(video, enq, s_), arq], check=True)
            quadros.append(carregar(arq))
    finally:
        shutil.rmtree(pasta, ignore_errors=True)
    ref = carregar(REFERENCIA)
    todos = np.concatenate(quadros, 0)            # o histograma de todos os quadros juntos
    cv = curvas(todos, ref, a.mistura)
    quadro = quadros[len(quadros) // 2]          # o do meio vai para a comparação antes | depois
    depois = aplicar(quadro, cv)
    leve = todos[::2, ::2]                        # medir com metade dos pixels (5 quadros inteiros pesam)
    mr, ma, md = medir(ref), medir(leve), medir(aplicar(leve, cv))
    print("referência:", mr); print("antes:     ", ma); print("depois:    ", md)
    if md["luz_p5_p50_p95"][2] > mr["luz_p5_p50_p95"][2] + 15:
        print("AVISO: a luz alta passou da referência (o rosto pode estourar): refazer com --mistura menor (ex.: 0.35)")
    json.dump(dict(r=cv[0], g=cv[1], b=cv[2], quadroS=seg, quadrosS=segs, mistura=a.mistura), open(f"src/{v}/cor.json", "w"))
    os.makedirs("out", exist_ok=True)
    lado = np.concatenate([quadro, depois], 1).astype(np.uint8)
    Image.fromarray(lado).resize((1080, 960)).save(f"out/{v}-cor.jpg", quality=85)
    print(f"ok: src/{v}/cor.json (quadro(s) de {segs} s, mistura {a.mistura}) · comparação em out/{v}-cor.jpg")
