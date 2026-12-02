"""Corta os silêncios de um vídeo falado: tira o máximo de pausa possível, sem cortar palavra.

  ./py ferramentas/cortar_silencios.py estilos/E01/videos/Video3.mp4
      → guarda o original como Video3-bruto.mp4 e grava o cortado no lugar (Video3.mp4)
  ./py ferramentas/cortar_silencios.py entrada.mp4 --saida cortado.mp4     (não mexe no original)
  ./py ferramentas/cortar_silencios.py entrada.mp4 --so-medir              (só diz quanto vai cortar)

Como decide (as duas coisas juntas, porque cada uma sozinha erra):
1. Transcrição com tempo por palavra (Whisper, no Mac): onde há palavra, não se corta.
2. Volume do áudio a cada 10 ms: o Whisper às vezes estica uma palavra por cima de uma pausa; onde o áudio fica mudo
   por 0,25 s ou mais, dentro ou entre palavras, a pausa sai. Fala que o Whisper não pegou (voz alta sem palavra) fica.
3. Cada trecho de fala ganha 0,08 s antes e 0,12 s depois (o fim da palavra respira e não fica cortado seco).
   Pausa que sobra menor que 0,06 s fica (ou seja: toda pausa acima de ~0,26 s sai) (corte que não se percebe só dá pulo na imagem).
4. Os cortes caem no quadro certo (imagem e som com o mesmo tamanho, sem perder sincronia) e cada emenda tem 4 ms de
   fade no som, para não estalar.
Grava também <nome>-cortes.json com os trechos mantidos (tempos do original) e a conta.
"""
import argparse, json, math, os, shutil, subprocess, sys, tempfile, time

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

ANTES, DEPOIS = 0.05, 0.07      # folga antes e depois de cada fala (s), contada da borda da voz medida
PAUSA_MIN = 0.25                # pausa muda a partir disto sai, mesmo dentro de uma "palavra" esticada
JUNTAR = 0.05                   # pausa que sobra menor que isto não vale um corte
PASSO = 0.01                    # análise do volume a cada 10 ms


def ff(nome):
    return shutil.which(nome) or sys.exit(f"PAROU: {nome} não encontrado (rode o instalar.sh)")


def info(v):
    r = subprocess.run([ff("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=avg_frame_rate,r_frame_rate,color_transfer,width,height", "-show_entries", "format=duration",
                        "-of", "json", v], capture_output=True, text=True, check=True)
    j = json.loads(r.stdout)
    s = j["streams"][0]
    num, den = (s.get("avg_frame_rate") or s["r_frame_rate"]).split("/")
    fps = float(num) / float(den) if float(den) else 30.0
    if not 10 < fps < 121:
        num, den = s["r_frame_rate"].split("/")
        fps = float(num) / float(den)
    tem_audio = subprocess.run([ff("ffprobe"), "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", v],
                               capture_output=True, text=True).stdout.strip() != ""
    return dict(fps=fps, dur=float(j["format"]["duration"]), hdr=s.get("color_transfer") in ("arib-std-b67", "smpte2084"), audio=tem_audio)


def audio16k(v):
    pcm = subprocess.run([ff("ffmpeg"), "-v", "error", "-i", v, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.float32).copy()


def mascara_de_voz(a):
    """Liga/desliga a cada 10 ms. Limiar adaptado ao ruído do próprio vídeo (entre o chão de ruído e a voz)."""
    n = int(16000 * PASSO)
    q = len(a) // n
    rms = np.sqrt(np.mean(a[: q * n].reshape(q, n) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms)
    chao, voz = np.percentile(db, 10), np.percentile(db, 95)
    lim = max(chao + 6, min(chao + 0.25 * (voz - chao), voz - 24))
    m = db > lim
    # tapa buracos curtos (consoantes, respiro entre sílabas) para não picotar
    buraco = int(0.06 / PASSO)
    i = 0
    while i < len(m):
        if not m[i]:
            j = i
            while j < len(m) and not m[j]:
                j += 1
            if 0 < i and j < len(m) and j - i <= buraco:
                m[i:j] = True
            i = j
        else:
            i += 1
    return m, db, voz


def corridas(m, valor):
    """[(ini_s, fim_s)] das corridas de m == valor."""
    out, i = [], 0
    while i < len(m):
        if m[i] == valor:
            j = i
            while j < len(m) and m[j] == valor:
                j += 1
            out.append((i * PASSO, j * PASSO))
            i = j
        else:
            i += 1
    return out


def trechos_de_fala(palavras, m, db, voz, dur):
    falas = []
    for p in palavras:
        s, e = max(0.0, p["s"]), min(dur, p["e"])
        if e <= s:
            e = min(dur, s + 0.1)
        i0, i1 = int(s / PASSO), max(int(s / PASSO) + 1, int(math.ceil(e / PASSO)))
        trecho = m[i0:i1]
        if trecho.any():
            # aperta a palavra até onde há voz (o Whisper costuma esticar o fim por cima da pausa)
            liga = np.flatnonzero(trecho)
            s2, e2 = (i0 + liga[0]) * PASSO, (i0 + liga[-1] + 1) * PASSO
            # pausa muda longa dentro da palavra: divide
            ini = s2
            for a, b in corridas(m[int(s2 / PASSO):int(e2 / PASSO)], False):
                a, b = a + s2, b + s2
                if b - a >= PAUSA_MIN:
                    falas.append((ini, a))
                    ini = b
            falas.append((ini, e2))
        else:
            falas.append((s, min(e, s + 0.3)))   # palavra sem voz medida: guarda um pedaço curto, por segurança
    # voz forte que o Whisper não transcreveu (palavra perdida): fica
    for a, b in corridas(m, True):
        if b - a < 0.25:
            continue
        if any(not (b < s - 0.1 or a > e + 0.1) for s, e in falas):
            continue
        if np.mean(db[int(a / PASSO):int(b / PASSO)]) >= voz - 12:
            falas.append((a, b))
    return sorted(falas)


def juntar(falas, dur, fps):
    out = []
    for s, e in falas:
        s, e = max(0.0, s - ANTES), min(dur, e + DEPOIS)
        if out and s - out[-1][1] < JUNTAR:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    # no quadro: começo arredondado para baixo, fim para cima (nunca come a palavra)
    q = []
    for s, e in out:
        a, b = math.floor(s * fps) / fps, math.ceil(e * fps) / fps
        if q and a <= q[-1][1]:
            q[-1][1] = max(q[-1][1], b)
        else:
            q.append([a, min(b, math.floor(dur * fps) / fps)])
    return [(round(a, 4), round(b, 4)) for a, b in q if b - a >= 1.5 / fps]


def codificador(hdr):
    lista = subprocess.run([ff("ffmpeg"), "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
    if hdr and "hevc_videotoolbox" in lista:
        return ["-c:v", "hevc_videotoolbox", "-q:v", "70", "-tag:v", "hvc1", "-pix_fmt", "p010le", "-profile:v", "main10"]
    if "h264_videotoolbox" in lista:
        return ["-c:v", "h264_videotoolbox", "-q:v", "72", "-pix_fmt", "yuv420p"]
    return ["-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p"]


def renderizar(v, trechos, inf, saida):
    partes, rot = [], []
    for k, (a, b) in enumerate(trechos):
        d = b - a
        fade = min(0.004, d / 4)
        partes.append(f"[0:v]trim=start={a:.4f}:end={b:.4f},setpts=PTS-STARTPTS,fps={inf['fps']:.6f}[v{k}];"
                      f"[0:a]atrim=start={a:.4f}:end={b:.4f},asetpts=PTS-STARTPTS,"
                      f"afade=t=in:d={fade:.4f},afade=t=out:st={d - fade:.4f}:d={fade:.4f}[a{k}];")
        rot.append(f"[v{k}][a{k}]")
    grafo = "".join(partes) + "".join(rot) + f"concat=n={len(trechos)}:v=1:a=1[v][a]"
    # vídeo longo (VSL de 30 min = centenas de cortes): o grafo vai num arquivo, que não tem limite de tamanho
    arq_grafo = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False)
    arq_grafo.write(grafo)
    arq_grafo.close()
    cmd = ["nice", "-n", "10", ff("ffmpeg"), "-v", "error", "-y", "-i", v,
           "-/filter_complex", arq_grafo.name, "-map", "[v]", "-map", "[a]"] + codificador(inf["hdr"]) + \
          ["-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", saida]
    if inf["hdr"]:
        cmd[-1:-1] = ["-color_primaries", "bt2020", "-color_trc", "arib-std-b67", "-colorspace", "bt2020nc"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    os.unlink(arq_grafo.name)
    if r.returncode:
        sys.exit("PAROU no ffmpeg:\n" + r.stderr[-2000:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--saida")
    ap.add_argument("--so-medir", action="store_true")
    ap.add_argument("--transcricao", help="JSON {palavras:[{w,s,e}]} já pronto do mesmo vídeo (pula o Whisper)")
    a = ap.parse_args()
    t0 = time.time()
    v = os.path.abspath(a.video)
    inf = info(v)
    if not inf["audio"]:
        sys.exit("PAROU: o vídeo não tem som (não dá para achar os silêncios)")
    base, ext = os.path.splitext(v)
    if base.endswith("-bruto"):
        sys.exit("PAROU: este já é o bruto guardado; passe o vídeo sem -bruto")

    audio = audio16k(v)
    if a.transcricao:
        palavras = json.load(open(a.transcricao))["palavras"]
    else:
        import platform
        import transcrever
        apple = platform.machine() == "arm64" and sys.platform == "darwin"
        palavras, _ = (transcrever.com_mlx if apple else transcrever.com_faster)(audio, "pt")
    palavras = [p for p in palavras if p.get("w", "").strip()]
    if not palavras:
        sys.exit("PAROU: não achei fala no vídeo")

    m, db, voz = mascara_de_voz(audio)
    trechos = juntar(trechos_de_fala(palavras, m, db, voz, inf["dur"]), inf["dur"], inf["fps"])
    fica = sum(b - a for a, b in trechos)
    conta = dict(antes_s=round(inf["dur"], 2), depois_s=round(fica, 2), cortado_s=round(inf["dur"] - fica, 2),
                 cortes=max(0, len(trechos) - 1), palavras=len(palavras))
    print(f"{conta['antes_s']:.1f} s → {conta['depois_s']:.1f} s (sai {conta['cortado_s']:.1f} s de silêncio, {conta['cortes']} cortes)")
    if a.so_medir:
        return

    if a.saida:
        saida = os.path.abspath(a.saida)
        bruto = v
    else:
        bruto = base + "-bruto" + ext
        if os.path.exists(bruto):
            sys.exit(f"PAROU: já existe {os.path.basename(bruto)} (este vídeo já foi cortado?)")
        os.rename(v, bruto)
        saida = base + ".mp4"
    try:
        renderizar(bruto, trechos, inf, saida + ".parcial.mp4")
        os.replace(saida + ".parcial.mp4", saida)
    except BaseException:
        if not a.saida and not os.path.exists(v):
            os.rename(bruto, v)   # devolve o original se deu errado
        raise
    json.dump(dict(original=os.path.basename(bruto), cortado=os.path.basename(saida), fps=inf["fps"], trechos=trechos, **conta),
              open(os.path.splitext(saida)[0] + "-cortes.json", "w"), indent=1)
    print(f"ok em {time.time() - t0:.0f} s → {saida} (original guardado: {os.path.basename(bruto)})")


if __name__ == "__main__":
    main()
