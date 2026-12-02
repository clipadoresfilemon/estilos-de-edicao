#!/usr/bin/env python3
"""Cor por recorte do E03 (OPCIONAL; a regra do estilo é o rosto = o próprio bruto). Rodar de estilos/E03/remotion.

Quando usar: só quando pedirem o look quente e escuro da referência no rosto. Nunca como filtro no quadro inteiro:
fundo e pessoa são tratados separados, pela máscara da pessoa (Vision do macOS). Look = cor v5:
  FUNDO (feito em ~960 px no lado maior e ampliado): desfoque de lente normalizado (σ 3,5 longe, σ 1 colado na
         silhueta, transição de profundidade), realces em bokeh (σ 1,5), matiz +30° (vermelho → âmbar),
         saturação × 0,40, curvas quentes e escuras;
  PESSOA: balanço de branco (tira o magenta da roupa), saturação × 1,08, curvas com contraste e leve calor;
          borda macia (σ 4 + curva, puxada para dentro);
  FRENTE (objetos na frente do corpo: microfone, mesa, copo): máscara FIXA, POR CIMA da pessoa
          (pessoa × (1 − frente)), com o look da pessoa × 0,62 — é o que evita o pisca;
  vinheta 0,40 centrada no rosto.

  ../../../py ferramentas/cor.py mascara VideoN            # bin/mascara_video (accurate) + limpeza → public/VideoN/mascara.mp4
  ../../../py ferramentas/cor.py frente  VideoN [segundo]   # máscara fixa da frente (bin/recortar_objeto − bin/recortar_corpo)
  ../../../py ferramentas/cor.py quadro  VideoN <segundo>   # um quadro com a cor → videos/VideoN_trabalho/cor_<s>.png
  ../../../py ferramentas/cor.py video   VideoN             # o vídeo inteiro → public/VideoN/rosto_cor.mp4 (CRF 16, sem áudio)
  ../../../py ferramentas/cor.py pisca   VideoN             # mede o pisca na região da frente (rosto_cor contra o bruto)

Ordem: mascara → frente (se a câmera é parada e há objeto na frente do corpo) → quadro em 4 pontos (olhar, com mão em
movimento) → video → pisca. Se o estúdio for outro, conferir o branco da pessoa (a roupa não pode puxar para magenta
nem amarelo). A limpeza usa o opencv do pacote (ou o scipy, se houver) e o Pillow.
"""
import os, subprocess, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comum as C  # noqa: E402


def puxa(curva, alvo, f):
    """aproxima uma curva de outra (mesmos x) pela fração f"""
    a = [tuple(map(float, q.split("/"))) for q in curva.split()]
    b = [tuple(map(float, q.split("/"))) for q in alvo.split()]
    return " ".join(f"{x:g}/{y + f * (yb - y):.4f}" for (x, y), (_, yb) in zip(a, b))


V4 = dict(
    fundo_r="0/0 0.1/0.10 0.3/0.38 0.6/0.76 1/0.98",
    fundo_g="0/0 0.1/0.068 0.3/0.26 0.6/0.55 1/0.86",
    fundo_b="0/0 0.1/0.038 0.3/0.14 0.6/0.33 1/0.62",
    pessoa_r="0/0 0.12/0.06 0.5/0.44 0.85/0.86 1/0.97",
    pessoa_g="0/0 0.12/0.055 0.5/0.415 0.85/0.84 1/0.955",
    pessoa_b="0/0 0.12/0.048 0.5/0.38 0.85/0.79 1/0.90",
)
P = dict(
    blur_sigma=3.5, perto_sigma=1.0, prof_sigma=8.0,
    prof_curva="0/0 0.03/0.12 0.12/0.55 0.3/0.9 0.5/1 1/1",
    pena_sigma=4.0, pena_curva="0/0 0.15/0 0.5/0.32 0.8/0.85 1/1",
    bokeh_curva="0/0 0.45/0 0.5/0.118 0.6/0.425 0.7/0.827 0.75/1 1/1", bokeh_sigma=1.5,
    fundo_hue=30.0, fundo_sat=0.40,
    fundo_r=puxa(V4["fundo_r"], V4["fundo_g"], 0.33), fundo_g=V4["fundo_g"], fundo_b=puxa(V4["fundo_b"], V4["fundo_g"], 0.33),
    pessoa_ganho=(1.0, 1.045, 1.03), pessoa_sat=1.08,
    pessoa_r=puxa(V4["pessoa_r"], V4["pessoa_g"], 0.30), pessoa_g=V4["pessoa_g"], pessoa_b=puxa(V4["pessoa_b"], V4["pessoa_g"], 0.30),
    frente_curva="0/0 0.35/0 0.55/0.6 0.75/1 1/1", frente_ganho=0.62,
    vinheta_forca=0.40, vinheta_raio=0.95,
)
M = np.array([[0.2126, 0.7152, 0.0722], [-0.1146, -0.3854, 0.5], [0.5, -0.4542, -0.0458]])
Mi = np.linalg.inv(M)


def matriz_hue_sat(h, s, ganho=(1, 1, 1)):
    t = np.deg2rad(h)
    R = np.array([[1, 0, 0], [0, np.cos(t) * s, -np.sin(t) * s], [0, np.sin(t) * s, np.cos(t) * s]])
    return Mi @ R @ M @ np.diag(ganho)


def ccm(m):
    n = "rgb"
    return "colorchannelmixer=" + ":".join(f"{n[i]}{n[j]}={m[i, j]:.5f}" for i in range(3) for j in range(3))


def rotular(binaria):
    """componentes ligados: (n, rótulos, [(x, y, w, h, área)…]) — opencv do pacote, ou scipy se houver."""
    try:
        import cv2
        k, lab, st, _ = cv2.connectedComponentsWithStats(binaria.astype(np.uint8), connectivity=8)
        return k, lab, [tuple(int(x) for x in st[i]) for i in range(k)]
    except ImportError:
        from scipy import ndimage as ndi
        lab, k = ndi.label(binaria, structure=np.ones((3, 3)))
        st = [(0, 0, 0, 0, 0)]
        for i, sl in enumerate(ndi.find_objects(lab), 1):
            y, x = sl
            st.append((x.start, y.start, x.stop - x.start, y.stop - y.start, int((lab[sl] == i).sum())))
        return k + 1, lab, st


def filtro_pil(arr, filtro):
    from PIL import Image
    im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.filter(filtro), np.float32) / 255


def tamanhos(info):
    W, H = info["w"], info["h"]
    k = 960 / max(W, H)
    return W, H, int(round(W * k / 2) * 2), int(round(H * k / 2) * 2)


def grafo(W, H, WT, HT, p=P):
    mf = matriz_hue_sat(p["fundo_hue"], p["fundo_sat"])
    mp = matriz_hue_sat(0, p["pessoa_sat"], p["pessoa_ganho"])
    rgb = "scale=in_color_matrix=bt709:in_range=tv:flags=bicubic+accurate_rnd+full_chroma_int,format=gbrp16le"
    g = p["frente_ganho"]
    return ";".join([
        # entradas: 0 bruto, 1 máscara da pessoa (WTxHT), 2 frente (png WxH), 3 vinheta (png WxH)
        f"[0:v]setpts=PTS-STARTPTS,{rgb},split=2[src][srcp]",
        f"[1:v]setpts=PTS-STARTPTS,scale={WT}:{HT},scale=in_range=tv:out_range=pc,format=gray16le,format=gbrp16le,split=2[mpq][mpq2]",
        f"[2:v]format=gray16le,format=gbrp16le,split=3[frf][frf2][frf3]",
        "[3:v]format=gray16le,format=gbrp16le[vin]",
        f"[frf3]curves=interp=pchip:all='{p['frente_curva']}',negate[semfrente]",
        f"[src]scale={WT}:{HT}:flags=area,{ccm(mf)}[bgs0]",
        f"[frf2]scale={WT}:{HT}:flags=area[frs]",
        "[mpq][frs]blend=all_mode=lighten,split=2[fg][fgd]",
        "[fg]negate,split=4[inv][inv2][inv5][inv6]",
        "[bgs0]split=3[bgs][bgh][bgn]",
        "[bgs][inv]blend=all_mode=multiply[num0]",
        f"[num0]gblur=sigma={p['blur_sigma']}:steps=3[num]",
        "[inv2]split=2[inv3][inv4]",
        f"[inv3]gblur=sigma={p['blur_sigma']}:steps=3[den]",
        "[num][den]blend=all_mode=divide[desf]",
        "[bgn][inv5]blend=all_mode=multiply[nn0]",
        f"[nn0]gblur=sigma={p['perto_sigma']}:steps=3[nn]",
        f"[inv6]gblur=sigma={p['perto_sigma']}:steps=3[nd]",
        "[nn][nd]blend=all_mode=divide[desfp]",
        f"[fgd]gblur=sigma={p['prof_sigma']}:steps=3,curves=interp=pchip:all='{p['prof_curva']}',split=2[prof][prof2]",
        "[desf][desfp][prof]maskedmerge[desfm]",
        f"[bgh]curves=interp=pchip:all='{p['bokeh_curva']}'[hl0]",
        "[hl0][inv4]blend=all_mode=multiply[hl1]",
        f"[hl1]gblur=sigma={p['bokeh_sigma']}:steps=3[hlb]",
        "[prof2]negate[longe]",
        "[hlb][longe]blend=all_mode=multiply[hl]",
        "[desfm][hl]blend=all_mode=addition[bgsum]",
        f"[bgsum]curves=interp=natural:r='{p['fundo_r']}':g='{p['fundo_g']}':b='{p['fundo_b']}',scale={W}:{H}:flags=bicubic[fundo]",
        f"[srcp]{ccm(mp)},curves=interp=natural:r='{p['pessoa_r']}':g='{p['pessoa_g']}':b='{p['pessoa_b']}',split=2[pe][pe2]",
        f"[pe2]colorchannelmixer=rr={g}:gg={g}:bb={g}[fr]",
        f"[mpq2]gblur=sigma={p['pena_sigma']}:steps=3,curves=interp=pchip:all='{p['pena_curva']}',scale={W}:{H}:flags=bicubic[mpf0]",
        "[mpf0][semfrente]blend=all_mode=multiply[mpf]",
        "[fundo][fr][frf]maskedmerge[c1]",
        "[c1][pe][mpf]maskedmerge[c2]",
        "[c2][vin]blend=all_mode=multiply,scale=out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd,format=yuv420p[out]",
    ])


def caminhos(v):
    pub = os.path.join(C.PUBLIC, v)
    return {"bruto": os.path.join(pub, "bruto.mp4"), "mascara": os.path.join(pub, "mascara.mp4"),
            "frente": os.path.join(pub, "mascara_frente.png"), "vinheta": os.path.join(pub, "mascara_vinheta.png"),
            "cor": os.path.join(pub, "rosto_cor.mp4")}


def png16(arr, saida):
    from PIL import Image
    Image.fromarray((np.clip(arr, 0, 1) * 65535 + 0.5).astype(np.uint16)).save(saida)


def estaticos(v, info):
    """vinheta (centrada no rosto mediano) e frente vazia, se ainda não existirem"""
    c = caminhos(v)
    W, H = info["w"], info["h"]
    if not os.path.exists(c["frente"]):
        png16(np.zeros((H, W)), c["frente"])
    if not os.path.exists(c["vinheta"]):
        enq = C.ler_json(os.path.join(C.SRC, v, "enquadramento.json"))
        cx = float(np.median([a["cabeca"]["cx"] for a in enq["amostras"]])) / W
        cy = float(np.median([a["cabeca"]["cy"] for a in enq["amostras"]])) / H
        y, x = np.mgrid[0:H, 0:W]
        d = np.hypot((x / W - cx) * (W / H), (y / H - cy)) / (P["vinheta_raio"] * (W / H) * 0.5 * 1.15)
        png16(1 - P["vinheta_forca"] * np.clip(d, 0, 1) ** 2.2, c["vinheta"])


def mascara(v):
    from PIL import ImageFilter
    c = caminhos(v)
    info = C.sondar(c["bruto"])
    W, H, WT, HT = tamanhos(info)
    bruta = c["mascara"][:-4] + "_bruta.mp4"
    subprocess.run(C.NICE + [C.binario("mascara_video"), c["bruto"], bruta, str(WT), str(HT), "accurate"], check=True)
    # limpeza: some todo pedaço solto pequeno colado na borda esquerda/direita (enfeite que o Vision confunde com pessoa)
    ff = C.ferramenta("ffmpeg")
    dec = subprocess.Popen([ff, "-v", "error", "-i", bruta, "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(C.NICE + [ff, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{WT}x{HT}",
                                     "-r", str(info["fps"]), "-i", "-", "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p",
                                     "-g", "30", c["mascara"]], stdin=subprocess.PIPE)
    lim, faixa = 0.006 * WT * HT, 0.12 * WT
    n = tirados = 0
    while True:
        buf = dec.stdout.read(WT * HT)
        if len(buf) < WT * HT:
            break
        m = np.frombuffer(buf, np.uint8).reshape(HT, WT).copy()
        k, lab, st = rotular(m > 50)
        for i in range(1, k):
            x, y, w, h, area = st[i]
            if area < lim and (x + w <= faixa or x >= WT - faixa):
                zona = filtro_pil((lab == i).astype(np.float32), ImageFilter.MaxFilter(13))
                m[zona > 0] = 0
                tirados += 1
        enc.stdin.write(m.tobytes())
        n += 1
    enc.stdin.close()
    enc.wait()
    dec.wait()
    os.remove(bruta)
    print(f"ok: {c['mascara']} ({n} quadros, {tirados} manchas tiradas)")


def frente(v, seg=None):
    from PIL import Image, ImageFilter
    c = caminhos(v)
    info = C.sondar(c["bruto"])
    tr = C.trabalho(v)
    t = seg if seg is not None else info["dur"] / 2
    q = os.path.join(tr, "frente_quadro.png")
    subprocess.run([C.ferramenta("ffmpeg"), "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", c["bruto"], "-frames:v", "1", q], check=True)
    obj, corpo = os.path.join(tr, "frente_objetos.png"), os.path.join(tr, "frente_corpo.png")
    subprocess.run([C.binario("recortar_objeto"), q, obj], check=True, capture_output=True)
    subprocess.run([C.binario("recortar_corpo"), q, corpo], check=True, capture_output=True)
    a_obj = np.asarray(Image.open(obj).convert("RGBA").resize((info["w"], info["h"])), np.float32)[..., 3] / 255
    a_cor = np.asarray(Image.open(corpo).convert("RGBA").resize((info["w"], info["h"])), np.float32)[..., 3] / 255
    f = np.clip(a_obj - filtro_pil(a_cor, ImageFilter.MaxFilter(9)), 0, 1)
    f = (f > 0.5).astype(np.float32)
    f = filtro_pil(filtro_pil(f, ImageFilter.MinFilter(5)), ImageFilter.MaxFilter(5))  # abertura: tira pontinhos soltos
    f = filtro_pil(f, ImageFilter.GaussianBlur(2))
    png16(f, c["frente"])
    print(f"ok: {c['frente']} (fração {float(f.mean()):.4f}; olhe a imagem: só os objetos da frente, sem a pessoa)")


def rodar_cor(v, saida, quadro_s=None):
    c = caminhos(v)
    if not os.path.exists(c["mascara"]):
        sys.exit("PAROU: falta a máscara (cor.py mascara VideoN)")
    info = C.sondar(c["bruto"])
    W, H, WT, HT = tamanhos(info)
    estaticos(v, info)
    fps = f"{info['fps']:.5f}"
    pre, extra, cod = [], [], []
    if quadro_s is not None:
        pre, extra = ["-ss", f"{quadro_s:.4f}"], ["-frames:v", "1"]
    else:
        nq = subprocess.check_output([C.ferramenta("ffprobe"), "-v", "error", "-select_streams", "v:0", "-count_packets",
                                      "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", c["bruto"]]).decode().strip()
        extra = ["-frames:v", nq]
        cod = ["-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-g", "60", "-r", fps,
               "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart"]
    cmd = C.NICE + [C.ferramenta("ffmpeg"), "-v", "error", "-stats", "-y", *pre, "-i", c["bruto"], *pre, "-i", c["mascara"],
                    "-loop", "1", "-framerate", fps, "-i", c["frente"], "-loop", "1", "-framerate", fps, "-i", c["vinheta"],
                    "-filter_complex", grafo(W, H, WT, HT), "-map", "[out]", "-an", "-shortest", *extra, *cod, saida]
    subprocess.run(cmd, check=True)
    print(f"ok: {saida}")


def pisca(v):
    """Variação quadro a quadro da luz na região da frente (e na borda da pessoa): a da cor tem de ficar ≤ à do bruto,
    e a correlação da variação da cor com a variação da máscara tem de ser baixa (< 0,5)."""
    from PIL import Image
    c = caminhos(v)
    info = C.sondar(c["bruto"])
    _, _, WT, HT = tamanhos(info)
    fr = np.asarray(Image.open(c["frente"]).resize((WT, HT)), np.float32) / 65535
    reg = fr > 0.5
    if reg.sum() < 50:
        print("sem objeto na frente: mede só a borda da pessoa")

    def leitor(arq):
        p = subprocess.Popen([C.ferramenta("ffmpeg"), "-v", "error", "-i", arq, "-vf", f"scale={WT}:{HT}:flags=area",
                              "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
        while True:
            b = p.stdout.read(WT * HT)
            if len(b) < WT * HT:
                return
            yield np.frombuffer(b, np.uint8).reshape(HT, WT).astype(np.float32)

    lb, lc, lm, borda_c, borda_b = [], [], [], [], []
    for qb, qc, qm in zip(leitor(c["bruto"]), leitor(c["cor"]), leitor(c["mascara"])):
        bm = (qm > 25) & (qm < 230)
        if reg.sum() >= 50:
            lb.append(qb[reg].mean()); lc.append(qc[reg].mean()); lm.append(qm[reg].mean() / 255)
        borda_b.append(qb[bm].mean() if bm.any() else 0); borda_c.append(qc[bm].mean() if bm.any() else 0)
    em = set(int(round(e * info["fps"])) for e in C.ler_json(os.path.join(C.SRC, v, "enquadramento.json"))["emendas"])

    def var(x):
        x = np.array(x)
        d = np.abs(np.diff(x))
        ok = [i for i in range(len(d)) if i + 1 not in em]
        return float(d[ok].mean()) if ok else 0.0, float(np.percentile(d[ok], 99)) if ok else 0.0

    ok = True
    if lb:
        vb, vc = var(lb), var(lc)
        dc, dm = np.diff(lc), np.diff(lm)
        corr = float(np.corrcoef(dc, dm)[0, 1]) if np.std(dm) > 0 and np.std(dc) > 0 else 0.0
        print(f"frente: variação média bruto {vb[0]:.2f} (p99 {vb[1]:.2f}) · cor {vc[0]:.2f} (p99 {vc[1]:.2f}) · correlação com a máscara {corr:.2f}")
        ok = vc[0] <= vb[0] * 1.15 + 0.02 and abs(corr) < 0.5
    vb, vc = var(borda_b), var(borda_c)
    print(f"borda da pessoa: variação média bruto {vb[0]:.2f} · cor {vc[0]:.2f}")
    print("PISCA OK" if ok else "PISCA: a frente pisca (refazer a máscara da frente, com o objeto inteiro, por cima da pessoa)")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("mascara", "frente", "quadro", "video", "pisca"):
        sys.exit(__doc__)
    v = C.validar_video(a[1])
    if a[0] == "mascara":
        mascara(v)
    elif a[0] == "frente":
        frente(v, float(a[2]) if len(a) > 2 else None)
    elif a[0] == "quadro":
        s = float(a[2])
        rodar_cor(v, os.path.join(C.trabalho(v), f"cor_{s:.1f}.png"), s)
    elif a[0] == "video":
        rodar_cor(v, caminhos(v)["cor"])
    else:
        pisca(v)
