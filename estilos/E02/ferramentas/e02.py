#!/usr/bin/env python3
"""E02 "manchete": um vídeo vertical (anúncio, VSL) inteiro só com ffmpeg + Pillow, de 30 s até 30 min. Imagem parada
em cima, manchete de 2 linhas na tarja vermelha, o vídeo da pessoa embaixo, legenda amarela palavra por palavra e trilha.
Sem Remotion, sem nuvem, sem conta.

Rodar de dentro de estilos/E02/ferramentas (N = número do vídeo: 1, 2, 3…):

  ../../../py e02.py preparar N
      lê videos/VideoN.mp4, acha a posição (em pé / deitado) e o rosto, prepara a voz (−19,5 LUFS nos dois canais)
      e já faz a transcrição local (videos/VideoN/transcricao.json + texto.txt, a fala com o tempo a cada frase).
  ../../../py e02.py imagem N "descrição" [--busca "palavras em inglês"] [--sem-codex] [--quadro]
      a imagem de cima (imagens/VideoN.png). Pelo Codex se o comando `codex` existir; senão (ou se ele falhar),
      um quadro de B-roll baixado pela ferramenta de B-roll da raiz; sem internet, um quadro do próprio vídeo desfocado.
  ../../../py e02.py finalizar N
      do criativo.json ao render conferido: renders/VideoN-E02.mp4 (versão nova = -v2, -v3…) + folha de quadros.
  ../../../py e02.py conferir N
      só a conferência do render mais novo.

O criativo (videos/VideoN/criativo.json), escrito pelo agente:
  {"manchete": ["LINHA BRANCA", "LINHA AMARELA"], "trilha": "drama|descolada|motivacional|pensativa|emocional",
   "imagem": "imagens/VideoN.png"}
Opcional, só em vídeo longo com partes bem diferentes (o padrão é UMA manchete o vídeo inteiro): a manchete troca por
trecho, cada uma a partir do segundo "de" (o primeiro trecho começa em 0; "de" aceita 95 ou "1:35"):
  "manchetes": [{"de": 0, "manchete": ["…", "…"]}, {"de": "4:10", "manchete": ["…", "…"]}]
Valores medidos nas referências: ../PRINCIPIOS-DO-E02.md."""
import glob, json, math, os, re, shutil, statistics, subprocess, sys, tempfile, time

AQUI = os.path.dirname(os.path.abspath(__file__))
E02 = os.path.dirname(AQUI)                                  # estilos/E02
RAIZ = os.path.dirname(os.path.dirname(E02))                 # raiz do pacote
PY = os.path.join(RAIZ, "py")
TRANSCREVER = os.path.join(RAIZ, "ferramentas", "transcrever.py")
BROLLS = os.path.join(RAIZ, "ferramentas", "brolls", "brolls.py")
ROSTOS = os.path.join(RAIZ, "ferramentas", "bin", "rostos_e02")
ROSTOS_SWIFT = os.path.join(RAIZ, "ferramentas", "mac", "rostos_e02.swift")
MUSICAS = os.path.join(RAIZ, "musicas")
FONTE = os.path.join(E02, "fontes", "Montserrat-ExtraBold.ttf")
FF = shutil.which("ffmpeg")
FP = shutil.which("ffprobe")
# prioridade um pouco mais baixa: o Mac continua usável sem deixar a edição lenta
NICE = ["nice", "-n", "10"]
EXT_VIDEO = (".mp4", ".mov", ".m4v")
EXT_AUDIO = (".mp3", ".m4a", ".wav", ".aac", ".ogg", ".flac")

# medidas (1080x1920) das referências
W, H = 1080, 1920
TOPO_IMG = 490          # imagem de cima: 0 → 490
VIDEO_Y = 460           # o vídeo começa aqui (30 px de mistura com a imagem)
TARJA = dict(y0=406, y1=551, cor=(253, 0, 0, 255), raio=12, folga=16)
BRANCO, AMARELO = (255, 255, 255, 255), (242, 198, 15, 255)
LEG_Y = 1321            # centro da legenda
LEG_COR = (244, 201, 22, 255)
VOZ_LUFS = -19.5
TRILHA_DB = 18          # abaixo da voz, linear
IMG_W, IMG_H = 1536, 1024


def sai(msg):
    sys.exit("PAROU: " + msg)


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        sai(f"{' '.join(map(str, cmd[:6]))}…\n{(r.stderr or r.stdout)[-1500:]}")
    return r


def checa_ffmpeg():
    if not FF or not FP:
        sai("ffmpeg/ffprobe não encontrados (instale pelo Homebrew: brew install ffmpeg)")


_LISTAS = {}


def tem(tipo, nome):
    """o ffmpeg tem este filtro ('filters') ou codificador ('encoders')?"""
    if tipo not in _LISTAS:
        _LISTAS[tipo] = subprocess.run([FF, "-hide_banner", f"-{tipo}"], capture_output=True, text=True).stdout
    return re.search(rf"\s{re.escape(nome)}\s", _LISTAS[tipo]) is not None


def pastas(n):
    v = f"Video{n}"
    d = os.path.join(E02, "videos", v)
    os.makedirs(d, exist_ok=True)
    return v, d


def video_de(n):
    for ext in EXT_VIDEO:
        for f in glob.glob(os.path.join(E02, "videos", f"Video{n}*")):
            if os.path.basename(f).lower() == f"video{n}{ext}":
                return f
    sai(f"não achei videos/Video{n}.mp4 (o painel grava o vídeo lá)")


def probe(f):
    r = run([FP, "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate,avg_frame_rate,color_transfer"
             ":stream_side_data=rotation", "-show_entries", "format=duration", "-of", "json", f])
    j = json.loads(r.stdout)
    vs = [s for s in j.get("streams", []) if s.get("codec_type") == "video"]
    if not vs:
        sai(f"sem imagem no arquivo: {f}")
    s = vs[0]
    rot = 0
    for sd in s.get("side_data_list", []) or []:
        rot = int(sd.get("rotation", 0) or 0)
    rate = s.get("r_frame_rate") or "30/1"
    num, den = rate.split("/")
    fps = float(num) / float(den or 1)
    if not 10 <= fps <= 61:                    # celular com taxa variável estranha: usa a média ou 30
        rate = s.get("avg_frame_rate") or "30/1"
        num, den = rate.split("/")
        fps = float(num) / float(den or 1) if float(den or 0) else 30.0
        if not 10 <= fps <= 61:
            rate, fps = "30/1", 30.0
    return dict(w=s["width"], h=s["height"], fps=fps, rate=rate, rot=rot,
                hdr=s.get("color_transfer") in ("arib-std-b67", "smpte2084"),
                audio=any(x.get("codec_type") == "audio" for x in j["streams"]),
                dur=float(j["format"]["duration"]))


# ------------------------------------------------------------------ preparar
def rostos(pasta):
    if not os.path.exists(ROSTOS):
        if shutil.which("swiftc") and os.path.exists(ROSTOS_SWIFT):   # instalador não rodou: compila agora
            os.makedirs(os.path.dirname(ROSTOS), exist_ok=True)
            run(["swiftc", "-O", ROSTOS_SWIFT, "-o", ROSTOS])
        else:
            sai(f"falta o detector de rosto {ROSTOS} (rode o instalador; precisa das ferramentas de linha de comando do Xcode)")
    out = os.path.join(pasta, "r.json")
    run([ROSTOS, pasta, out])
    return [r for r in json.load(open(out)) if "x" in r]


def orientacao(video, info):
    """'' (como está), 'transpose=2' ou 'transpose=1', pela inclinação do rosto (roll) em 4 quadros:
    gravado em pé e guardado deitado dá roll perto de -90° (gira para a esquerda) ou +90° (para a direita)."""
    if info["rot"] or info["h"] > info["w"]:
        return ""
    with tempfile.TemporaryDirectory() as tmp:
        for i, s in enumerate([0.2, 0.4, 0.6, 0.8]):
            run([FF, "-v", "error", "-ss", f"{info['dur'] * s:.2f}", "-i", video, "-frames:v", "1", "-vf", "scale=640:-2",
                 f"{tmp}/q{i:04d}.jpg"])
        rolls = [r["roll"] for r in rostos(tmp) if "roll" in r]
    if not rolls:
        return ""
    roll = statistics.median(rolls)
    return "transpose=2" if roll < -1.0 else ("transpose=1" if roll > 1.0 else "")


def enquadrar(video, info, t):
    """filtro que leva o quadro a 1080 x (1920-VIDEO_Y), parado, com a cabeça inteira e a legenda fora do rosto.
    Vale para qualquer proporção: cobre a área e recorta (na altura se o vídeo é alto, na largura se é largo)."""
    hv = H - VIDEO_Y
    ew, eh = info["w"], info["h"]
    if t or abs(info["rot"]) in (90, 270):
        ew, eh = eh, ew
    pre = f"{t}," if t else ""
    alto = eh * W / ew >= hv
    base = f"{pre}scale={W}:-2" if alto else f"{pre}scale=-2:{hv}"
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(8):
            run([FF, "-v", "error", "-ss", f"{info['dur'] * (i + 0.5) / 8:.2f}", "-i", video, "-frames:v", "1", "-vf", base,
                 f"{tmp}/q{i:04d}.jpg"])
        rs = rostos(tmp)
        from PIL import Image
        bw, bh = Image.open(f"{tmp}/q0000.jpg").size
    if not rs:   # sem rosto (de costas, longe): recorte central, legenda no lugar de sempre
        print("AVISO: nenhum rosto achado; recorte pelo centro (conferir a folha)")
        if alto:
            off = max((bh - hv) // 4, 0)
            return f"{base},crop={W}:{hv}:0:{off}", LEG_Y, dict(rostos=0, rosto_baixo=0)
        return f"{base},crop={W}:{hv}:{max((bw - W) // 2, 0)}:0", LEG_Y, dict(rostos=0, rosto_baixo=0)
    cx = statistics.median(r["x"] + r["w"] / 2 for r in rs) * bw
    topo = statistics.median(r["y"] for r in rs) * bh
    alt = statistics.median(r["h"] for r in rs) * bh
    if alto:    # recorta a altura: cabeça inteira logo abaixo da tarja
        cabeca = topo - 0.45 * alt                       # cabelo
        off = int(min(max(cabeca - 90, 0), bh - hv))
        filtro = f"{base},crop={W}:{hv}:0:{off}"
        rosto_baixo = VIDEO_Y + (topo + alt - off)
    else:       # recorta a largura acompanhando a cabeça (parado)
        off = int(min(max(cx - W / 2, 0), bw - W))
        filtro = f"{base},crop={W}:{hv}:{off}:0"
        rosto_baixo = VIDEO_Y + topo + alt
    leg = LEG_Y if rosto_baixo + 70 < LEG_Y - 40 else int(min(rosto_baixo + 150, 1700))
    return filtro, leg, dict(rostos=len(rs), rosto_baixo=int(rosto_baixo))


def json_loudnorm(stderr):
    try:
        return json.loads(stderr[stderr.rindex("{"):stderr.rindex("}") + 1])
    except ValueError:
        sai("o loudnorm não mediu a voz:\n" + stderr[-800:])


def loudnorm(entrada, saida, dur):
    """voz nos dois canais (soma, para vídeo com voz num canal só) a −19,5 LUFS, lendo direto do vídeo (sem WAV
    temporário: em 30 min seriam ~350 MB). Sempre volume reto (linear), sem o modo dinâmico do loudnorm, que numa
    fala longa vira um compressor que sobe e desce o volume:
      1) mede a voz inteira (loudnorm, 1ª passada);
      2) se o ganho cabe sem passar o pico de −1,5 dB: loudnorm linear (2ª passada);
      3) se não cabe (fala baixa com algum pico alto, comum em gravação longa): o mesmo ganho reto e um limitador só
         nos picos (alimiter, com o atraso compensado para não descolar da imagem)."""
    pre = "aformat=channel_layouts=stereo,pan=mono|c0=0.5*c0+0.5*c1"
    pos = "aresample=48000,pan=stereo|c0=c0|c1=c0"
    ent = [FF, "-hide_banner", "-nostats", "-i", entrada, "-vn", "-t", f"{dur:.3f}"]
    r = subprocess.run(NICE + ent + ["-af", f"{pre},loudnorm=I={VOZ_LUFS}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = json_loudnorm(r.stderr)
    ganho = VOZ_LUFS - float(m["input_i"])
    if float(m["input_tp"]) + ganho <= -1.6:
        lra = min(max(11.0, float(m["input_lra"]) + 1.0), 50.0)    # alvo de LRA >= o medido, senão vira dinâmico
        af = (f"{pre},loudnorm=I={VOZ_LUFS}:TP=-1.5:LRA={lra:.1f}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true:"
              f"print_format=json,{pos}")
        modo = "linear"
    else:
        af = (f"{pre},aresample=48000,volume={ganho:.2f}dB,"
              f"alimiter=limit=0.8:attack=5:release=100:level=0:latency=1,{pos}")
        modo = f"ganho reto de {ganho:+.1f} dB com os picos limitados (pico medido {m['input_tp']} dB)"
    r = subprocess.run(NICE + [FF, "-y"] + ent[1:] + ["-af", af, "-c:a", "pcm_s16le", saida], capture_output=True, text=True)
    if r.returncode:
        sai("a voz não saiu:\n" + r.stderr[-800:])
    if modo == "linear":
        tipo = json_loudnorm(r.stderr).get("normalization_type", "")
        if tipo != "linear":
            print(f"AVISO: a voz foi nivelada no modo {tipo or '?'} (não linear)")
    print(f"voz: {m['input_i']} → {VOZ_LUFS} LUFS ({modo})")
    return float(m["input_i"])


def texto_com_tempo(tr, saida):
    """a fala em linhas curtas com o tempo (m:ss) no começo: o agente lê isto em vídeo longo (anúncio, VSL),
    em vez do transcricao.json inteiro, para achar o gancho e os trechos."""
    linhas, atual, ini = [], [], None
    for p in tr.get("palavras", []):
        if ini is None:
            ini = float(p["s"])
        atual.append(p["w"])
        if p["w"].endswith((".", "?", "!")) or float(p["e"]) - ini > 20:
            linhas.append(f"[{mmss(ini)}] {' '.join(atual)}")
            atual, ini = [], None
    if atual:
        linhas.append(f"[{mmss(ini)}] {' '.join(atual)}")
    open(saida, "w").write("\n".join(linhas) + "\n")


def mmss(t):
    t = int(round(float(t)))
    return f"{t // 60}:{t % 60:02d}"


def preparar(n):
    checa_ffmpeg()
    v, d = pastas(n)
    video = video_de(n)
    info = probe(video)
    if not info["audio"]:
        sai(f"{os.path.basename(video)} não tem som (o E02 precisa da fala para a legenda)")
    t0 = time.time()
    t = orientacao(video, info)
    filtro, leg, med = enquadrar(video, info, t)
    tempos = {"enquadrar": time.time() - t0}
    t0 = time.time()
    voz = os.path.join(d, "voz.wav")
    livre = shutil.disk_usage(d).free
    if livre < info["dur"] * 48000 * 4 * 1.5 + 300e6:          # voz.wav: 48 kHz, 2 canais, 16 bits
        sai(f"pouco espaço no disco ({livre / 1e9:.1f} GB livres) para a voz de {mmss(info['dur'])} min; libere espaço")
    loudnorm(video, voz, info["dur"])
    tempos["voz"] = time.time() - t0
    est = dict(video=os.path.relpath(video, E02), filtro=filtro, legenda_y=leg, fps=info["rate"], hdr=info["hdr"],
               duracao=round(info["dur"], 3), **med)
    json.dump(est, open(os.path.join(d, "estado.json"), "w"), indent=1, ensure_ascii=False)
    crit = os.path.join(d, "criativo.json")
    if not os.path.exists(crit):
        json.dump({"manchete": ["", ""], "trilha": "", "imagem": f"imagens/{v}.png"}, open(crit, "w"), indent=1, ensure_ascii=False)
    print(f"ok {v}: {'em pé' if f'scale={W}:-2' in filtro else 'deitado'} "
          f"({t or 'sem girar'}), rostos {med['rostos']}/8, legenda em y={leg}{', HDR' if info['hdr'] else ''}.")
    # transcrição local (Whisper no Mac), com prioridade baixa
    tr = os.path.join(d, "transcricao.json")
    if os.path.exists(tr) and os.path.getmtime(tr) >= os.path.getmtime(video):   # mesmo vídeo: não transcreve de novo
        print(f"transcrição já existe: {os.path.relpath(tr, E02)}")
    else:
        print("transcrevendo no Mac (na primeira vez baixa o modelo, ~1,6 GB)…", flush=True)
        t0 = time.time()
        r = run(NICE + [PY, TRANSCREVER, voz, tr])
        tempos["transcrição"] = time.time() - t0
        print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "transcrição ok")
    print("tempos: " + ", ".join(f"{k} {x:.0f} s" for k, x in tempos.items()))
    tj = json.load(open(tr))
    texto_com_tempo(tj, os.path.join(d, "texto.txt"))
    print(f"começo da fala: {tj.get('texto', '')[:300]}")
    if info["dur"] > 120:
        print(f"vídeo longo ({mmss(info['dur'])} min, {len(tj.get('palavras', []))} palavras): a fala com o tempo está em "
              f"videos/{v}/texto.txt (ler o começo para a manchete; ver PROCESSO.md, \"Vídeo longo\")")
    print(f"próximo: escrever videos/{v}/criativo.json (manchete + trilha) e rodar: e02.py imagem {n} \"descrição\"")


# ------------------------------------------------------------------ imagem
def imagem_codex(desc, alvo):
    prompt = ("Gere com a sua ferramenta de geração de imagem UMA imagem fotográfica realista, colorida e chamativa, "
              f"formato paisagem {IMG_W}x{IMG_H}, de: {desc}. O assunto principal na metade de baixo da imagem; o terço de cima "
              "só com fundo (céu, parede, paisagem), sem cabeça de pessoa nem objeto importante ali, porque o topo fica "
              "escondido no celular. Sem nenhum texto, letra, logo ou marca d'água. Salve como imagem.png na pasta atual. "
              "Não escreva código.")
    with tempfile.TemporaryDirectory() as tmp:
        try:
            r = subprocess.run(["codex", "exec", "--skip-git-repo-check", "-s", "workspace-write", prompt], cwd=tmp,
                               stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=600)
        except (subprocess.TimeoutExpired, OSError) as e:
            print(f"AVISO: o Codex não respondeu ({e.__class__.__name__}); vou pelo caminho alternativo")
            return False
        pngs = glob.glob(f"{tmp}/*.png") + glob.glob(f"{tmp}/*.jpg")
        if not pngs:
            print("AVISO: o Codex não gerou a imagem; vou pelo caminho alternativo\n" + (r.stdout + r.stderr)[-400:])
            return False
        from PIL import Image
        Image.open(pngs[0]).convert("RGB").save(alvo)
    return True


def nota_quadro(img):
    """quadro bom para o topo: nítido e colorido, sem ser escuro nem estourado."""
    import numpy as np
    a = np.asarray(img.convert("RGB").resize((384, 256)), dtype=np.float32)
    g = a.mean(axis=2)
    lap = (4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]).var()
    rg, yb = a[..., 0] - a[..., 1], 0.5 * (a[..., 0] + a[..., 1]) - a[..., 2]
    cor = np.sqrt(rg.std() ** 2 + yb.std() ** 2) + 0.3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2)
    luz = g.mean()
    pena = 0 if 50 < luz < 205 else 40
    return cor + 6 * np.log1p(lap) - pena


def cobrir(img, w, h):
    from PIL import Image
    esc = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * esc), round(img.height * esc)), Image.LANCZOS)
    x0, y0 = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x0, y0, x0 + w, y0 + h))


def imagem_broll(busca, alvo):
    """caminho sem conta: busca um B-roll no YouTube, baixa 4 s do meio e guarda o quadro mais nítido e colorido."""
    if not os.path.exists(BROLLS) or not shutil.which("yt-dlp"):
        return False
    r = subprocess.run([PY, BROLLS, "buscar", f"{busca} 4k cinematic", "--n", "10", "--json"], capture_output=True, text=True, timeout=120)
    try:
        itens = json.loads(r.stdout)
    except ValueError:
        print("AVISO: a busca de B-roll falhou: " + (r.stderr or r.stdout)[-300:])
        return False
    ruins = re.compile(r"#shorts|\bshorts\b|tutorial|review|podcast|lyrics|reaction|news|notícia", re.I)
    itens = [i for i in itens if i.get("url") and (i.get("duracao") or 0) >= 20 and (i.get("duracao") or 0) <= 1800
             and not ruins.search(i.get("titulo") or "") and "/shorts/" not in i["url"]]
    from PIL import Image
    for it in itens[:3]:
        with tempfile.TemporaryDirectory() as tmp:
            ini = round(it["duracao"] * 0.35, 1)
            r = subprocess.run([PY, BROLLS, "baixar", it["url"], "--saida", f"{tmp}/b.mp4", "--de", str(ini), "--ate", str(ini + 4)],
                               capture_output=True, text=True, timeout=300)
            if r.returncode or not os.path.exists(f"{tmp}/b.mp4"):
                continue
            subprocess.run([FF, "-v", "error", "-i", f"{tmp}/b.mp4", "-vf", "fps=2", f"{tmp}/q%02d.png"], capture_output=True)
            quadros = [Image.open(f) for f in sorted(glob.glob(f"{tmp}/q*.png"))]
            quadros = [q for q in quadros if q.width > q.height * 1.2]          # só deitado (paisagem)
            if not quadros:
                continue
            melhor = max(quadros, key=nota_quadro)
            cobrir(melhor.convert("RGB"), IMG_W, IMG_H).save(alvo)
            json.dump({"de": "B-roll", "titulo": it.get("titulo"), "url": it["url"], "trecho_s": ini},
                      open(alvo[:-4] + ".origem.json", "w"), ensure_ascii=False, indent=1)
            print(f"B-roll: {it.get('titulo')} ({it['url']})")
            return True
    print("AVISO: nenhum B-roll serviu")
    return False


def imagem_quadro(n, alvo):
    """último recurso, sempre funciona: um quadro do próprio vídeo, desfocado e mais colorido."""
    from PIL import Image, ImageEnhance, ImageFilter
    video = video_de(n)
    info = probe(video)
    with tempfile.TemporaryDirectory() as tmp:
        run([FF, "-v", "error", "-ss", f"{info['dur'] * 0.5:.2f}", "-i", video, "-frames:v", "1", f"{tmp}/q.png"])
        img = cobrir(Image.open(f"{tmp}/q.png").convert("RGB"), IMG_W, IMG_H)
    img = img.filter(ImageFilter.GaussianBlur(22))
    img = ImageEnhance.Color(img).enhance(1.35)
    img = ImageEnhance.Brightness(img).enhance(0.85)
    img.save(alvo)
    return True


def imagem(n, desc, busca=None, sem_codex=False, so_quadro=False):
    checa_ffmpeg()
    v, d = pastas(n)
    os.makedirs(os.path.join(E02, "imagens"), exist_ok=True)
    alvo = os.path.join(E02, "imagens", f"{v}.png")
    for f in (alvo, alvo[:-4] + ".origem.json"):
        if os.path.exists(f):
            os.remove(f)
    feito = None
    if not so_quadro and not sem_codex and shutil.which("codex"):
        print("gerando pelo Codex (1–3 min)…", flush=True)
        if imagem_codex(desc, alvo):
            feito = "Codex"
    if not feito and not so_quadro:
        print("caminho alternativo: quadro de B-roll…", flush=True)
        if imagem_broll(busca or desc, alvo):
            feito = "B-roll"
    if not feito:
        imagem_quadro(n, alvo)
        feito = "quadro do próprio vídeo, desfocado"
    crit = os.path.join(d, "criativo.json")
    if os.path.exists(crit):
        c = json.load(open(crit))
        c["imagem"] = f"imagens/{v}.png"
        json.dump(c, open(crit, "w"), indent=1, ensure_ascii=False)
    print(f"ok ({feito}): {os.path.relpath(alvo, E02)}")


# ------------------------------------------------------------------ finalizar
def fonte(t):
    from PIL import ImageFont
    return ImageFont.truetype(FONTE, t)


def topo_png(crit, manchete, saida):
    from PIL import Image, ImageDraw, ImageFilter
    img = cobrir(Image.open(os.path.join(E02, crit["imagem"])).convert("RGB"), W, TOPO_IMG).convert("RGBA")
    a = Image.new("L", (W, TOPO_IMG), 255)
    dr = ImageDraw.Draw(a)
    for y in range(VIDEO_Y, TOPO_IMG):            # mistura de 30 px com o vídeo
        dr.line([(0, y), (W, y)], fill=int(255 * (TOPO_IMG - y) / (TOPO_IMG - VIDEO_Y)))
    img.putalpha(a)
    tela = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tela.alpha_composite(img)
    l1, l2 = [s.strip().upper() for s in manchete]
    tam = 64
    while True:
        f = fonte(tam)
        larg = max(f.getlength(l1), f.getlength(l2)) + 8
        if larg <= 760 or tam <= 40:
            break
        tam -= 2
    bw = larg + 2 * TARJA["folga"]
    bx0 = (W - bw) / 2
    dr = ImageDraw.Draw(tela)
    dr.rounded_rectangle([bx0, TARJA["y0"], bx0 + bw, TARJA["y1"]], TARJA["raio"], fill=TARJA["cor"])
    meio = (TARJA["y0"] + TARJA["y1"]) / 2
    linhas = [(l1, BRANCO, meio - 31), (l2, AMARELO, meio + 31)]
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sombra)
    for txt, _, y in linhas:
        ds.text((W / 2 + 3, y + 4), txt, font=f, fill=(0, 0, 0, 200), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, 200))
    tela.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(3)))
    dr = ImageDraw.Draw(tela)
    for txt, cor, y in linhas:
        dr.text((W / 2, y), txt, font=f, fill=cor, anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, 255))
    tela.save(saida)


LEG_FAIXA = 240         # a palavra é desenhada numa faixa de 1080 x 240 (não na tela inteira): 8x menos pixels por PNG


def palavra_png(txt, saida):
    """uma palavra da legenda, centrada na faixa (o overlay a põe com o centro em legenda_y). Palavra comprida demais
    para a largura diminui a letra."""
    from PIL import Image, ImageDraw, ImageFilter
    tam = 66
    f = fonte(tam)
    while f.getlength(txt) + 8 > W - 120 and tam > 36:
        tam -= 4
        f = fonte(tam)
    y = LEG_FAIXA / 2
    tela = Image.new("RGBA", (W, LEG_FAIXA), (0, 0, 0, 0))
    l, t, r, b = f.getbbox(txt, anchor="mm", stroke_width=4)
    caixa = Image.new("RGBA", (W, LEG_FAIXA), (0, 0, 0, 0))
    ImageDraw.Draw(caixa).rectangle([W / 2 + l - 26, y + t - 30, W / 2 + r + 26, y + b + 30], fill=(0, 0, 0, 60))
    tela.alpha_composite(caixa.filter(ImageFilter.GaussianBlur(6)))
    sombra = Image.new("RGBA", (W, LEG_FAIXA), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).text((W / 2 + 3, y + 4), txt, font=f, fill=(0, 0, 0, 220), anchor="mm", stroke_width=4,
                                stroke_fill=(0, 0, 0, 220))
    tela.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(3)))
    ImageDraw.Draw(tela).text((W / 2, y), txt, font=f, fill=LEG_COR, anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, 255))
    tela.save(saida, compress_level=3)


def limpa(w):
    return re.sub(r"[^\wÀ-ÿ%$\-]", "", w.strip(), flags=re.U).upper()


def aspas(p):
    return "'" + p.replace("'", "'\\''") + "'"


def lista_concat(entradas, fim, lst):
    """ffconcat de imagens paradas: [(arquivo, de_segundos)] → cada imagem fica até a próxima (a última até `fim`).
    Os tempos vão em milissegundos inteiros, contados do zero: a soma não escorrega nem em 30 min com milhares de
    palavras. Nomes relativos à pasta da lista (a lista fica curta)."""
    linhas, ms = [], 0
    for k, (arq, de) in enumerate(entradas):
        ate = round(1000 * (entradas[k + 1][1] if k + 1 < len(entradas) else fim))
        if ate - ms >= 1:
            linhas.append(f"file {aspas(os.path.basename(arq))}\nduration {(ate - ms) / 1000:.3f}")
            ms = ate
    linhas.append(f"file {aspas(os.path.basename(entradas[-1][0]))}")
    open(lst, "w").write("ffconcat version 1.0\n" + "\n".join(linhas) + "\n")


def legendas(d, pasta, dur):
    """um PNG por palavra DIFERENTE (a mesma palavra repetida reaproveita o PNG) numa pasta temporária, e a lista com
    o tempo de cada uma."""
    tr = json.load(open(os.path.join(d, "transcricao.json")))
    pal = [(limpa(p["w"]), float(p["s"]), float(p["e"])) for p in tr["palavras"]]
    pal = [p for p in pal if p[0] and p[1] < dur]
    from PIL import Image
    vazio = os.path.join(pasta, "vazio.png")
    Image.new("RGBA", (W, LEG_FAIXA), (0, 0, 0, 0)).save(vazio)
    feitos, ent, t = {}, [], 0.0
    for i, (w, s, e) in enumerate(pal):
        s = max(s, t)                                    # palavra que começa antes da anterior acabar
        if s > t + 0.001:
            ent.append((vazio, t))
        prox = pal[i + 1][1] if i + 1 < len(pal) else dur
        fim = prox if prox - e < 0.8 else e + 0.25       # fica até a próxima; pausa longa: sai
        if w not in feitos:
            feitos[w] = os.path.join(pasta, f"p{len(feitos):05d}.png")
            palavra_png(w, feitos[w])
        ent.append((feitos[w], s))
        t = max(min(fim, dur), s + 0.05)
    ent.append((vazio, t))
    lst = os.path.join(pasta, "legenda.txt")
    lista_concat(ent, dur + 1, lst)
    return lst, len(pal), len(feitos)


def lufs(arq, af="ebur128", t=None):
    """LUFS integrado só do áudio (-vn: sem decodificar a imagem, que num render de 30 min levaria minutos)."""
    r = subprocess.run([FF, "-hide_banner", "-nostats"] + (["-t", str(t)] if t else []) + ["-i", arq, "-vn", "-af", af,
                        "-f", "null", "-"], capture_output=True, text=True)
    achados = re.findall(r"I:\s+(-?[\d\.]+) LUFS", r.stderr)
    return float(achados[-1]) if achados else -70.0


def trilha(tema, n):
    """prioridade: 1) videos/VideoN-musica.* (subida pelo painel); 2) uma faixa de musicas/<tema>/; 3) nenhuma."""
    sub = [f for f in glob.glob(os.path.join(E02, "videos", f"Video{n}-musica.*")) if f.lower().endswith(EXT_AUDIO)]
    escolha, origem = None, ""
    if sub:
        escolha, origem = sub[0], "subida com o vídeo"
    elif tema:
        faixas = sorted(f for f in glob.glob(os.path.join(MUSICAS, tema, "*")) if f.lower().endswith(EXT_AUDIO))
        if faixas:
            escolha, origem = faixas[(int(n) - 1) % len(faixas)], f"tema {tema}"
    if not escolha:
        return None, 0.0, ""
    ganho = (VOZ_LUFS - TRILHA_DB) - lufs(escolha, t=120)
    return escolha, ganho, origem


TRILHA_XF = 3.0         # emenda da trilha consigo mesma (vídeo mais longo que a faixa)


def trilha_grafo(faixa, ganho, dur, k0):
    """entradas e filtro da trilha, do começo ao fim do vídeo. Faixa mais curta que o vídeo: ela é emendada com ela
    mesma quantas vezes precisar, com um cruzamento de 3 s (curva de potência igual, sem buraco nem pico no meio).
    Depois: o ganho reto (linear, 18 dB abaixo da voz), o corte no fim e a saída nos últimos 1,5 s.
    k0 = número da primeira entrada da trilha no comando. Devolve (entradas, filtro que termina em [m], vezes)."""
    tf = float(run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", faixa]).stdout.strip() or 0)
    fim = f"volume={ganho:.2f}dB,atrim=0:{dur:.3f},afade=t=out:st={max(dur - 1.5, 0):.3f}:d=1.5[m]"
    xf = min(TRILHA_XF, tf / 4)
    if tf >= dur + 0.5:                      # a faixa cobre o vídeo
        return ["-i", faixa], f"[{k0}:a]aresample=48000,{fim}", 1
    if xf < 0.5:                             # faixa curtíssima (< 2 s) ou duração ilegível: repete sem cruzar
        return ["-stream_loop", "-1", "-i", faixa], f"[{k0}:a]aresample=48000,{fim}", 0
    vezes = math.ceil((dur + 0.5 - xf) / (tf - xf))
    if vezes > 80:
        sai(f"a trilha tem só {tf:.0f} s e o vídeo {mmss(dur)} min ({vezes} emendas); use uma faixa mais longa")
    ent, fc = [], ""
    for i in range(vezes):
        ent += ["-i", faixa]
        fc += f"[{k0 + i}:a]aresample=48000,aformat=channel_layouts=stereo[t{i}];"
    ant = "t0"
    for i in range(1, vezes):
        fc += f"[{ant}][t{i}]acrossfade=d={xf:.2f}:c1=qsin:c2=qsin[x{i}];"
        ant = f"x{i}"
    return ent, fc + f"[{ant}]{fim}", vezes


def espaco_render(out, dur, mbps):
    """o render cabe no disco? (tamanho ≈ taxa × duração, + folga)"""
    precisa = dur * (mbps + 0.2) * 1e6 / 8 * 1.1 + 300e6
    livre = shutil.disk_usage(os.path.dirname(out)).free
    if livre < precisa:
        sai(f"pouco espaço no disco: o render de {mmss(dur)} min precisa de ~{precisa / 1e9:.1f} GB e há "
            f"{livre / 1e9:.1f} GB livres; libere espaço e rode finalizar de novo")


def render_com_progresso(cmd, dur):
    """roda o ffmpeg imprimindo o andamento a cada ~10% (render de vídeo longo leva minutos)."""
    p = subprocess.Popen(cmd[:-1] + ["-progress", "pipe:1", "-nostats", cmd[-1]], stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True)
    import threading
    erro = []
    th = threading.Thread(target=lambda: erro.append(p.stderr.read()), daemon=True)
    th.start()
    prox, t0 = 10, time.time()
    for linha in p.stdout:
        if linha.startswith("out_time_us=") and dur > 60:
            try:
                pc = int(linha.split("=")[1]) / 1e4 / dur
            except ValueError:
                continue
            if pc >= prox:
                print(f"  render {prox}% ({time.time() - t0:.0f} s)", flush=True)
                prox += 10
    p.wait()
    th.join()
    if p.returncode:
        sai(f"o render falhou:\n{''.join(erro)[-1500:]}")


def proximo_render(v):
    out = os.path.join(E02, "renders", f"{v}-E02.mp4")
    k = 2
    while os.path.exists(out):
        out = os.path.join(E02, "renders", f"{v}-E02-v{k}.mp4")
        k += 1
    return out


def segundos(x):
    """95, 95.5, "95", "1:35" ou "1:02:03" → segundos."""
    if isinstance(x, (int, float)):
        return float(x)
    t = 0.0
    for parte in str(x).strip().split(":"):
        t = t * 60 + float(parte.replace(",", "."))
    return t


def manchetes_do(crit, dur):
    """[(de_segundos, [linha1, linha2])]: uma só (o padrão, "manchete") ou, se houver, a lista "manchetes" por trecho."""
    lista = crit.get("manchetes") or [{"de": 0, "manchete": crit.get("manchete", [])}]
    out = []
    for m in lista:
        linhas = m.get("manchete", []) if isinstance(m, dict) else []
        if len(linhas) != 2 or not all(str(x).strip() for x in linhas):
            sai("criativo.json incompleto: cada manchete precisa de 2 linhas")
        try:
            de = segundos(m.get("de", 0))
        except ValueError:
            sai(f"criativo.json: tempo inválido em \"de\": {m.get('de')!r} (use 95 ou \"1:35\")")
        if de >= dur:
            sai(f"criativo.json: a manchete de {m.get('de')} começa depois do fim do vídeo ({mmss(dur)})")
        out.append((de, linhas))
    out.sort(key=lambda x: x[0])
    out[0] = (0.0, out[0][1])                 # o primeiro trecho começa no zero
    return out


def finalizar(n):
    checa_ffmpeg()
    v, d = pastas(n)
    if not os.path.exists(os.path.join(d, "estado.json")):
        sai(f"falta preparar o vídeo (e02.py preparar {n})")
    est = json.load(open(os.path.join(d, "estado.json")))
    crit = json.load(open(os.path.join(d, "criativo.json")))
    if not os.path.exists(os.path.join(E02, crit.get("imagem", ""))):
        sai(f"falta a imagem de cima: {crit.get('imagem')} (e02.py imagem {n} \"…\")")
    if not os.path.exists(os.path.join(d, "transcricao.json")):
        sai(f"falta transcricao.json (rodar e02.py preparar {n})")
    video = os.path.join(E02, est["video"])
    voz = os.path.join(d, "voz.wav")
    dur = float(run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", voz]).stdout)
    mans = manchetes_do(crit, dur)
    os.makedirs(os.path.join(E02, "renders"), exist_ok=True)
    out = proximo_render(v)
    mbps = 14 if dur <= 180 else 8           # vídeo longo: 8 Mb/s (pessoa falando + topo parado: sem perda visível)
    espaco_render(out, dur, mbps)
    tempos = {}
    # PNGs da tarja e da legenda numa pasta temporária: somem sozinhos no fim, dê certo ou errado
    with tempfile.TemporaryDirectory(prefix="e02-") as tmp:
        t0 = time.time()
        topos = []
        for k, (de, linhas) in enumerate(mans):
            arq = os.path.join(tmp, f"topo{k:02d}.png")
            topo_png(crit, linhas, arq)
            topos.append((arq, de))
        lista_topo = os.path.join(tmp, "topo.txt")
        lista_concat(topos, dur + 1, lista_topo)
        lst, npal, npng = legendas(d, tmp, dur)
        tempos["png"] = time.time() - t0
        mb_tmp = sum(os.path.getsize(os.path.join(tmp, f)) for f in os.listdir(tmp)) / 1e6
        print(f"legenda: {npal} palavras, {npng} PNGs (palavra repetida reaproveita), {mb_tmp:.0f} MB temporários, "
              f"{tempos['png']:.0f} s", flush=True)
        faixa, ganho, origem = trilha(crit.get("trilha", ""), n)
        fil = est["filtro"]
        mac = sys.platform == "darwin"
        hw = ["-hwaccel", "videotoolbox"] if mac else []
        if est.get("hdr"):   # gravado em HDR (HLG/PQ): converte para a cor normal (SDR bt709); sem isso a pele fica pálida
            if mac and tem("filters", "scale_vt"):
                i = probe(video)
                div = 2 if min(i["w"], i["h"]) >= 2000 else 1          # 4K cai pela metade já na GPU; 1080p fica inteiro
                fil = (f"scale_vt=w={i['w'] // div}:h={i['h'] // div}:color_matrix=bt709:color_primaries=bt709:"
                       "color_transfer=bt709,hwdownload,format=nv12," + fil)
                hw += ["-hwaccel_output_format", "videotoolbox_vld"]
            elif tem("filters", "zscale") and tem("filters", "tonemap"):
                fil = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
                       "zscale=t=bt709:m=bt709:r=tv,format=yuv420p," + fil)
            else:
                print("AVISO: vídeo em HDR e este ffmpeg não converte para SDR (a pele pode ficar pálida)")
        leg_y0 = int(est["legenda_y"] - LEG_FAIXA / 2)
        entradas = [*hw, "-i", video, "-f", "concat", "-safe", "0", "-i", lista_topo,
                    "-f", "concat", "-safe", "0", "-i", lst, "-i", voz]
        fc = (f"[0:v]{fil},setsar=1,fps={est['fps']}[vv];"
              f"[vv]pad={W}:{H}:0:{VIDEO_Y}:black[base];[1:v]format=rgba[tp];[base][tp]overlay=0:0[t];"
              f"[2:v]format=rgba[leg];[t][leg]overlay=0:{leg_y0}:eof_action=pass,format=yuv420p[v];")
        emendas = 1
        if faixa:
            ent_m, fc_m, emendas = trilha_grafo(faixa, ganho, dur, 4)
            entradas += ent_m
            fc += fc_m + ";[3:a][m]amix=inputs=2:duration=first:normalize=0[a]"
        else:
            fc += "[3:a]anull[a]"
        if mac and tem("encoders", "h264_videotoolbox"):
            cod = ["-c:v", "h264_videotoolbox", "-b:v", f"{mbps}M", "-maxrate", f"{mbps * 1.5:.0f}M",
                   "-bufsize", f"{mbps * 2}M", "-profile:v", "high"]
        else:
            cod = ["-c:v", "libx264", "-crf", "18" if mbps > 8 else "20", "-preset", "veryfast", "-profile:v", "high"]
        cmd = NICE + [FF, "-y", "-v", "error", "-threads", "2", *entradas, "-filter_complex", fc, "-map", "[v]",
                      "-map", "[a]", "-t", f"{dur:.3f}", *cod, "-color_primaries", "bt709", "-color_trc", "bt709",
                      "-colorspace", "bt709", "-color_range", "tv", "-c:a", "aac", "-b:a", "192k",
                      "-movflags", "+faststart", out]
        print(f"renderizando {mmss(dur)} min (prioridade baixa)…", flush=True)
        t0 = time.time()
        render_com_progresso(cmd, dur)
        tempos["render"] = time.time() - t0
    trecho = f", {len(mans)} manchetes por trecho" if len(mans) > 1 else ""
    emenda = f", emendada {emendas}x com cruzamento de {TRILHA_XF:.0f} s" if faixa and emendas > 1 else ""
    print(f"render {os.path.basename(out)} em {tempos['render']:.0f} s ({npal} palavras{trecho}, trilha: "
          f"{os.path.basename(faixa) + ' — ' + origem + emenda if faixa else 'nenhuma'})")
    if not faixa:
        print("AVISO: o vídeo saiu SEM trilha (não veio música com o vídeo e musicas/"
              f"{crit.get('trilha') or '<tema>'}/ está vazia). Para pôr: coloque faixas em musicas/<tema>/ e rode finalizar de novo.")
    conferir(n, out, dur_voz=dur, mans=mans)


def folha_de_quadros(arq, dur, folha):
    """quadros espalhados pelo vídeo inteiro, com o tempo escrito: 8 em vídeo curto, 16 (2 linhas) acima de 2 min.
    Cada quadro é buscado direto no tempo dele (sem decodificar o vídeo todo)."""
    from PIL import Image, ImageDraw, ImageFont
    nq = 8 if dur <= 120 else 16
    qw, qh = 270, 480
    tela = Image.new("RGB", (qw * 8, qh * (nq // 8)), (0, 0, 0))
    try:
        f = ImageFont.truetype(FONTE, 26)
    except OSError:
        f = ImageFont.load_default()
    with tempfile.TemporaryDirectory(prefix="e02-folha-") as tmp:
        for i in range(nq):
            t = dur * (i + 0.5) / nq
            q = os.path.join(tmp, f"q{i:02d}.jpg")
            subprocess.run([FF, "-v", "error", "-ss", f"{t:.2f}", "-i", arq, "-frames:v", "1", "-vf", f"scale={qw}:{qh}",
                            "-q:v", "3", q], capture_output=True)
            if not os.path.exists(q):
                continue
            img = Image.open(q).convert("RGB")
            ImageDraw.Draw(img).text((8, qh - 8), mmss(t), font=f, fill=(255, 255, 255), anchor="ls", stroke_width=3,
                                     stroke_fill=(0, 0, 0))
            tela.paste(img, ((i % 8) * qw, (i // 8) * qh))
    tela.save(folha, quality=88)
    return nq


def conferir(n, arq=None, dur_voz=None, mans=None):
    """o render está certo? 1080x1920, imagem e som do começo ao fim (mesma duração da voz), som nos dois canais,
    volume da mistura perto do alvo; e a folha de quadros espalhada pelo vídeo todo."""
    checa_ffmpeg()
    v, d = pastas(n)
    if not arq:
        rs = glob.glob(os.path.join(E02, "renders", f"{v}-E02*.mp4"))
        rs = [r for r in rs if not r.endswith("-folha.jpg")]
        if not rs:
            sai(f"nenhum render de {v} em renders/")
        arq = max(rs, key=os.path.getmtime)
    if dur_voz is None and os.path.exists(os.path.join(d, "voz.wav")):
        dur_voz = float(run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                             os.path.join(d, "voz.wav")]).stdout)
    i = probe(arq)
    r = run([FP, "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "json", arq])
    durs = {s_["codec_type"]: float(s_.get("duration") or 0) for s_ in json.loads(r.stdout)["streams"]}
    l_esq = lufs(arq, "pan=mono|c0=c0,ebur128") if i["audio"] else -70.0
    l_dir = lufs(arq, "pan=mono|c0=c1,ebur128") if i["audio"] else -70.0
    l_mix = lufs(arq) if i["audio"] else -70.0
    folha = arq[:-4] + "-folha.jpg"
    nq = folha_de_quadros(arq, i["dur"], folha)
    erros = []
    if (i["w"], i["h"]) != (W, H):
        erros.append(f"tamanho {i['w']}x{i['h']}")
    if not i["audio"]:
        erros.append("sem som")
    if l_esq <= -40 or abs(l_esq - l_dir) >= 1.5:
        erros.append(f"canais {l_esq:.1f}/{l_dir:.1f} LUFS")
    if dur_voz and abs(i["dur"] - dur_voz) > 0.5:
        erros.append(f"duração {i['dur']:.1f} s, a voz tem {dur_voz:.1f} s")
    if durs.get("video") and durs.get("audio") and abs(durs["video"] - durs["audio"]) > 0.5:
        erros.append(f"imagem {durs['video']:.1f} s e som {durs['audio']:.1f} s")
    if i["audio"] and not VOZ_LUFS - 1.5 <= l_esq <= VOZ_LUFS + 2.5:   # voz −19,5 por canal (+ a trilha, 18 dB abaixo)
        erros.append(f"volume {l_esq:.1f} LUFS por canal (alvo ~{VOZ_LUFS})")
    mb = os.path.getsize(arq) / 1e6
    print(f"{'ERRO' if erros else 'OK'} {os.path.basename(arq)}: {i['w']}x{i['h']}, {mmss(i['dur'])} ({i['dur']:.1f} s), "
          f"som {'sim' if i['audio'] else 'NÃO'}, canais {l_esq:.1f}/{l_dir:.1f} LUFS (estéreo {l_mix:.1f}), "
          f"{mb:.0f} MB. Folha ({nq} quadros): {os.path.relpath(folha, RAIZ)}")
    if mans and len(mans) > 1:
        print("manchetes por trecho: " + "; ".join(f"{mmss(de)} {' / '.join(l)}" for de, l in mans))
    if erros:
        sai("o render não passou na conferência: " + "; ".join(erros))
    print(f"PRONTO: {os.path.relpath(arq, RAIZ)}")


def numero(x):
    m = re.fullmatch(r"(?i)(?:video)?(\d{1,6})", x.strip())
    if not m:
        sai(f"número de vídeo inválido: {x} (use 1, 2, 3… ou Video1)")
    return m.group(1)


def opcao(a, nome):
    return a[a.index(nome) + 1] if nome in a and a.index(nome) + 1 < len(a) else None


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    cmd, n = a[0], numero(a[1])
    if cmd == "preparar":
        preparar(n)
    elif cmd == "imagem":
        if len(a) < 3 or a[2].startswith("--"):
            sai("falta a descrição: e02.py imagem N \"descrição\"")
        imagem(n, a[2], busca=opcao(a, "--busca"), sem_codex="--sem-codex" in a, so_quadro="--quadro" in a)
    elif cmd == "finalizar":
        finalizar(n)
    elif cmd == "conferir":
        conferir(n)
    else:
        sys.exit(__doc__)
