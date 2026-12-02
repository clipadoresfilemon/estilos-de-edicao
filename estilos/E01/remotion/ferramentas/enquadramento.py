"""Enquadramento que ACOMPANHA a cabeça (regra do estilo): nunca cortar o rosto; não ficar balançando de um lado para o
outro; só mexer quando a cabeça sair da área segura (aí acompanha, com movimento suave). Também grava onde o rosto fica
na tela final (1080×1920) a cada 0,25 s, para a legenda nunca ficar no rosto, e a subida do vídeo quando o rosto está baixo.

  ../../../py ferramentas/enquadramento.py VideoN        → src/VideoN/enquadramento.json

- vídeo deitado: recorte em pé que segue a cabeça; vídeo já em pé: sem recorte lateral (só mede o rosto).
- detecção de rosto do macOS (binário `rostos`), em 4 quadros por segundo, já reduzidos (leve). Uma leitura só do vídeo
  tira os quadros e mede os cortes de cena; vídeo acima de 5 min usa quadros menores (640 px) para caber no disco, e a
  pasta temporária é apagada no fim. Funciona em vídeo de 30 min ou mais (anúncio, VSL).
- no corte seco (troca de câmera, emenda), o recorte troca no próprio corte (não desliza de um plano para o outro);
  dentro de cada plano faz o caminho de menor movimento que mantém a cabeça inteira na parte visível depois do zoom de 1,18.
- rosto baixo (topo do rosto, mediana, acima de ~550 px): o vídeo sobe até o topo ficar em ~400 px; o zoom só cresce o
  necessário para não aparecer borda embaixo; se a cabeça sairia pela lateral com o zoom maior, o vídeo anda para o lado.
"""
import bisect, json, os, shutil, subprocess, sys, tempfile
import numpy as np
from comum import binario, no_projeto, nome_video, programa, sondar, video_do_projeto

AMOSTRAS_S = 4            # quadros analisados por segundo
MARGEM = 0.04             # folga entre a cabeça e a borda visível, em fração da largura do recorte
CABECA = 0.3              # a cabeça inteira = o rosto detectado + 30 % da largura dele de cada lado
ZOOM_TELA = 1.18          # zoom da composição depois da entrada: a parte visível do recorte é 1/1,18 da largura
FOLGA_ROSTO = 0.02        # folga mínima do rosto até a borda visível, em fração do recorte
PARTE_ROSTO = 0.9         # em close, o recorte usa 90 % da folga que o rosto tem

v = nome_video(sys.argv[1]) if len(sys.argv) == 2 else sys.exit(__doc__)
no_projeto()
video = video_do_projeto(v)
saida = f"src/{v}/enquadramento.json"
if not os.path.isdir(f"src/{v}"):
    sys.exit(f"PAROU: falta src/{v}/ (rode antes: ../../../py ferramentas/novo_video.py {v})")
FF = programa("ffmpeg")
info = sondar(video)
W, H, dur = info["largura"], info["altura"], info["duracao"]
tmp = tempfile.mkdtemp()
# uma leitura só: os quadros para o rosto (4/s) e a nota de mudança de cena de cada quadro (cortes secos: nota acima de
# 0,25; aproximação da câmera e gesto ficam abaixo de 0,11)
larg_amostra = 960 if dur <= 300 else 640
arq_cenas = f"{tmp}/cenas.txt"
try:
    subprocess.run(["nice", "-n", "15", FF, "-v", "error", "-hwaccel", "videotoolbox", "-i", video, "-an", "-filter_complex",
                    f"[0:v]split=2[a][b];[a]fps={AMOSTRAS_S},scale={larg_amostra}:-2[q];"
                    f"[b]scale=320:-2,select='gt(scene,0.25)',metadata=print:file={arq_cenas}[c]",
                    "-map", "[q]", "-q:v", "4", f"{tmp}/q%05d.jpg", "-map", "[c]", "-f", "null", "-"], check=True)
    subprocess.run(["nice", "-n", "15", binario("rostos"), tmp, f"{tmp}/r.json"], check=True)
    rostos = json.load(open(f"{tmp}/r.json"))
    cenas = [float(l.split("pts_time:")[1]) for l in open(arq_cenas) if "pts_time:" in l] if os.path.exists(arq_cenas) else []
finally:
    shutil.rmtree(tmp, ignore_errors=True)

deitado = W / H > 1080 / 1920
cw = (1080 / 1920) / (W / H) if deitado else 1.0     # largura do recorte em fração do vídeo
lim = lambda c: min(max(c, cw / 2), 1 - cw / 2)

amostras = [(r["i"] / AMOSTRAS_S - 1 / AMOSTRAS_S / 2, r) for r in rostos]
com = [r for _, r in amostras if "x" in r]
if not com:
    print("AVISO: nenhum rosto detectado: recorte parado no centro e legenda na altura padrão")
c = lim(np.median([r["x"] + r["w"] / 2 for r in com[: AMOSTRAS_S * 2]])) if com else 0.5
c_ini, movimentos = c, []


def corda(lo, hi):
    """Caminho de menor movimento dentro da faixa [lo, hi] (uma por amostra): reto onde pode, encosta onde é empurrado.
    Plano longo (vídeo de vários minutos sem corte): resolve antes na metade da resolução e parte dali, senão o
    alisamento não chegaria ao fim (o resultado é o mesmo; só chega lá muito mais rápido)."""
    n = len(lo)
    if n > 64:
        m = (n + 1) // 2
        lo2 = np.minimum(lo[0::2], np.append(lo[1::2], lo[-1])[:m])
        hi2 = np.maximum(hi[0::2], np.append(hi[1::2], hi[-1])[:m])
        c = np.clip(np.interp(np.arange(n), np.arange(0, n, 2)[:m], corda(lo2, hi2)), lo, hi)
    else:
        c = np.clip((lo + hi) / 2, lo, hi)
    for n in range(200000):
        e = np.pad(c, 1, mode="edge")
        novo = np.clip((e[:-2] + e[1:-1] + e[2:]) / 3, lo, hi)
        if n % 500 == 0 and np.abs(novo - c).max() < 1e-7:
            c = novo
            break
        c = novo
    return c


cortes = []
if deitado and com:
    cortes = [t for t in cenas if 0.2 < t < dur - 0.2]
    bordas = [0.0] + cortes + [dur + 1]
    V = cw / (2 * ZOOM_TELA)                      # meia largura visível, em fração do vídeo
    for pi in range(len(bordas) - 1):
        a_, b_ = bordas[pi], bordas[pi + 1]
        ams = [(t, r) for t, r in amostras if "x" in r and a_ <= t < b_]
        if not ams:
            continue
        ts = np.array([t for t, _ in ams])
        fc = np.array([r["x"] + r["w"] / 2 for _, r in ams])
        fw = np.array([r["w"] for _, r in ams])
        folga_cabeca = V - (1 + 2 * CABECA) * fw / 2 - MARGEM * cw          # a cabeça inteira cabe, com a folga
        folga_rosto = PARTE_ROSTO * (V - fw / 2 - FOLGA_ROSTO * cw)        # close: o rosto inteiro, com margem
        folga = np.maximum(0, np.maximum(folga_cabeca, folga_rosto))
        lo = np.clip(fc - folga, cw / 2, 1 - cw / 2); hi = np.clip(fc + folga, cw / 2, 1 - cw / 2)
        cam = corda(lo, hi)
        cam = np.clip(np.convolve(np.pad(cam, 1, mode="edge"), np.ones(3) / 3, mode="valid"), lo, hi)   # arredonda os cantos
        if pi == 0:
            c_ini = float(cam[0])
        else:      # troca seca: o recorte muda no corte
            movimentos.append(dict(de=round(a_ - 0.002, 4), ate=round(a_ - 0.001, 4), c0=round(c, 4), c1=round(float(cam[0]), 4), corte=True))
        c = float(cam[0])
        # pedaços retos entre as amostras; pedaços seguidos com a mesma inclinação viram um só
        i = 0
        while i < len(cam) - 1:
            j = i + 1
            incl = (cam[j] - cam[i]) / (ts[j] - ts[i])
            while j < len(cam) - 1 and abs((cam[j + 1] - cam[j]) / (ts[j + 1] - ts[j]) - incl) < 2e-4:
                j += 1
            if abs(cam[j] - cam[i]) > 1e-4:
                movimentos.append(dict(de=round(float(ts[i]), 3), ate=round(float(ts[j]), 3), c0=round(c, 4), c1=round(float(cam[j]), 4), lin=True))
                c = float(cam[j])
            i = j
parado = dur - sum(m["ate"] - m["de"] for m in movimentos)
modo = (f"{len(cortes)} corte(s) seco(s) em {[round(t, 2) for t in cortes]}; caminho de menor movimento: parado em {parado:.0f} s de {dur:.0f} s"
        if deitado else "em pé: sem recorte lateral")


ATES = [m["ate"] for m in movimentos]


def centro(t):
    """Centro do recorte no tempo t (busca binária: vídeo longo tem milhares de movimentos)."""
    i = bisect.bisect_right(ATES, t)          # movimentos[:i] já terminaram
    if i < len(movimentos) and t > movimentos[i]["de"]:
        m = movimentos[i]
        p = (t - m["de"]) / (m["ate"] - m["de"])
        if not m.get("lin"):
            p = p * p * (3 - 2 * p)
        return m["c0"] + (m["c1"] - m["c0"]) * p
    return movimentos[i - 1]["c1"] if i else c_ini


# onde fica o rosto na tela final (antes do zoom): x em px, topo e base em px
tela = []
for t, r in amostras:
    if "x" not in r:
        continue
    cc = centro(t); a = cc - cw / 2
    tela.append(dict(t=round(t, 3), x0=round((r["x"] - a) / cw * 1080), x1=round((r["x"] + r["w"] - a) / cw * 1080),
                     topo=round(r["y"] * 1920), base=round((r["y"] + r["h"]) * 1920)))

# Altura do rosto: topo do rosto (mediana, antes do zoom) acima de ~550 px = rosto baixo demais → subir o vídeo até o topo
# ficar em ~400 px. A subida é em px de tela, depois do zoom, e cresce junto com o zoom de entrada (nunca aparece borda
# embaixo); o zoom só aumenta o necessário ((1920 − 614) × (zoom − 1)). Se a cabeça sairia pela lateral com o zoom
# maior, o vídeo anda para o lado só o que precisa (folga de 40 px). A legenda (legenda_rosto.py) sobe junto.
ORIGEM_Y, TOPO_LIMITE, TOPO_ALVO, ZOOM = 0.32 * 1920, 550, 400, 1.18
topo_med = float(np.median([x["topo"] for x in tela])) if tela else 0
subida, zoom, lado = 0, ZOOM, 0
if topo_med > TOPO_LIMITE:
    subida = round(topo_med - TOPO_ALVO)
    zoom = round(max(ZOOM, 1 + subida / (1920 - ORIGEM_Y)) + 0.004, 2)
    hx0 = min(x["x0"] - CABECA * (x["x1"] - x["x0"]) for x in tela); hx1 = max(x["x1"] + CABECA * (x["x1"] - x["x0"]) for x in tela)
    e, d = 540 + (hx0 - 540) * zoom, 540 + (hx1 - 540) * zoom
    folga = 540 * (zoom - 1)
    if d > 1080 - 40:
        lado = -round(min(folga, d - (1080 - 40)))      # negativo: o vídeo anda para a esquerda
    elif e < 40:
        lado = round(min(folga, 40 - e))

json.dump(dict(video=os.path.basename(video), deitado=deitado, larguraRecorte=round(cw, 4), centroInicial=round(c_ini, 4),
               movimentos=movimentos, cortes=[round(t, 4) for t in cortes], topoMediana=round(topo_med), subida=subida, lado=lado,
               zoom=zoom, rostoNaTela=tela), open(saida, "w"), ensure_ascii=False)
print(f"ok: {saida} · {modo} · recorte {cw:.3f} · centro inicial {c_ini:.3f} · {len(movimentos)} movimento(s) · "
      f"{len(com)}/{len(amostras)} amostras com rosto · base do rosto na tela: máx {max((x['base'] for x in tela), default=0)} px · "
      f"topo do rosto (mediana) {topo_med:.0f} px → subida {subida} px, lado {lado} px, zoom {zoom}")
