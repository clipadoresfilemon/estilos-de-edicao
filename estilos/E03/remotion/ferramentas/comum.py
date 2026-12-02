"""Caminhos e utilidades comuns das ferramentas do E03 (nenhum caminho fixo: tudo a partir deste arquivo e do PATH)."""
import json, os, re, shutil, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))          # estilos/E03/remotion/ferramentas
REMOTION = os.path.dirname(AQUI)                            # estilos/E03/remotion
E03 = os.path.dirname(REMOTION)                             # estilos/E03
RAIZ = os.path.dirname(os.path.dirname(E03))                # raiz do pacote
PUBLIC = os.path.join(REMOTION, "public")
SRC = os.path.join(REMOTION, "src")
NICE = ["nice", "-n", "10"]
FPS = 30
# Vídeo longo (anúncio ou VSL acima de ~2 min, até 30 min): o rascunho troca os eventos únicos por eventos por duração
# e a lista de B-rolls vira lotes por trecho (PROCESSO, "Vídeo longo").
LONGO_S = 120
LOTE_S = 300  # um lote de B-rolls a cada 5 min de vídeo


def eh_longo(dur):
    return dur > LONGO_S


def lote_de(t, dur):
    """Número do lote (1, 2, …) do segundo t; vídeo curto = lote 1 só."""
    return 1 if not eh_longo(dur) else int(t // LOTE_S) + 1


def ferramenta(nome):
    """ffmpeg, ffprobe, npx, yt-dlp… pelo PATH (nunca caminho fixo)."""
    p = shutil.which(nome)
    if not p:
        sys.exit(f"PAROU: não achei o comando '{nome}' no PATH (rode o instalador do pacote)")
    return p


def binario(nome):
    """Binários do Vision do macOS, compilados pelo instalador em <raiz>/ferramentas/bin/."""
    pasta = os.environ.get("ESTILOS_BIN_DIR") or os.path.join(RAIZ, "ferramentas", "bin")
    p = os.path.join(pasta, nome)
    if not os.access(p, os.X_OK):
        sys.exit(f"PAROU: falta o binário {p} (o instalador compila a partir de ferramentas/mac/{nome}.swift)")
    return p


def validar_video(v):
    if not re.fullmatch(r"Video\d+", v):
        sys.exit(f"nome de vídeo inválido: {v} (esperado VideoN, ex.: Video3)")
    return v


def trabalho(v):
    """Pasta de trabalho do vídeo (análise, desenho em texto, B-rolls candidatos). Não vai para o Remotion."""
    p = os.path.join(E03, "videos", f"{v}_trabalho")
    os.makedirs(p, exist_ok=True)
    return p


def bruto_original(v):
    for ext in (".mp4", ".mov", ".m4v", ".MP4", ".MOV"):
        p = os.path.join(E03, "videos", v + ext)
        if os.path.exists(p):
            return p
    sys.exit(f"PAROU: não achei estilos/E03/videos/{v}.mp4")


def sondar(arq):
    o = subprocess.run([ferramenta("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate:stream_side_data=rotation:format=duration", "-of", "json", arq],
                       capture_output=True, text=True, check=True).stdout
    d = json.loads(o)
    s = d["streams"][0]
    rot = 0
    for sd in s.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(sd["rotation"])
    w, h = s["width"], s["height"]
    if abs(rot) in (90, 270):
        w, h = h, w
    num, den = s["r_frame_rate"].split("/")
    return {"w": w, "h": h, "fps": float(num) / float(den or 1), "dur": float(d["format"]["duration"]), "rotacao": rot}


def lufs(arq):
    """(LUFS integrado, pico em dBFS) de um arquivo de áudio ou vídeo."""
    ff = ferramenta("ffmpeg")
    eb = subprocess.run(NICE + [ff, "-hide_banner", "-nostats", "-i", arq, "-vn", "-af", "ebur128=peak=sample", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", eb)
    pk = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", eb)
    return (float(i[-1]) if i else None), (float(pk[-1]) if pk and pk[-1] != "-inf" else None)


def ler_json(p, padrao=None):
    if not os.path.exists(p):
        if padrao is not None:
            return padrao
        sys.exit(f"PAROU: falta {p}")
    return json.load(open(p))


def gravar_json(p, d, indent=1):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(d, open(p, "w"), ensure_ascii=False, indent=indent)
