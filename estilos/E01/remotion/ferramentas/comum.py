"""Caminhos e programas comuns às ferramentas do E01 (nada de caminho fixo: tudo a partir deste arquivo e do PATH)."""
import json, os, re, shutil, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))       # estilos/E01/remotion/ferramentas
REMOTION = os.path.dirname(AQUI)                         # estilos/E01/remotion
ESTILO = os.path.dirname(REMOTION)                       # estilos/E01
RAIZ = os.path.dirname(os.path.dirname(ESTILO))          # raiz do pacote


def no_projeto():
    """As ferramentas trabalham com caminhos relativos ao projeto Remotion (public/, src/, etapas/)."""
    os.chdir(REMOTION)


def programa(nome):
    p = shutil.which(nome)
    if not p:
        sys.exit(f"PAROU: '{nome}' não encontrado no PATH (rode o instalador do pacote)")
    return p


def binario(nome):
    """Binário do Vision do macOS (rostos, recortar_corpo, recortar_objeto), compilado pelo instalador em <raiz>/ferramentas/bin."""
    p = os.path.join(RAIZ, "ferramentas", "bin", nome)
    if os.path.isfile(p) and os.access(p, os.X_OK):
        return p
    p = shutil.which(nome)
    if p:
        return p
    sys.exit(f"PAROU: falta {os.path.join('ferramentas', 'bin', nome)} na raiz do pacote (o instalador compila a partir de ferramentas/mac/{nome}.swift)")


def nome_video(v):
    if not re.fullmatch(r"Video\d+", v):
        sys.exit(f"nome de vídeo inválido: {v} (use VideoN, ex.: Video1)")
    return v


def video_do_projeto(v):
    """O arquivo do vídeo dentro do projeto (public/VideoN/video.*), ligado ao de estilos/E01/videos por novo_video.py."""
    pasta = os.path.join(REMOTION, "public", v)
    if os.path.isdir(pasta):
        for f in sorted(os.listdir(pasta)):
            if f.startswith("video."):
                return os.path.join(pasta, f)
    sys.exit(f"PAROU: falta public/{v}/video.* (rode antes: ../../../py ferramentas/novo_video.py {v})")


def sondar(video):
    """Largura e altura já em pé (marca de rotação aplicada), velocidade de quadros e duração do vídeo."""
    info = json.loads(subprocess.run([programa("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries",
                                      "stream=width,height,r_frame_rate,avg_frame_rate,duration:stream_side_data=rotation:format=duration",
                                      "-of", "json", video], capture_output=True, text=True, check=True).stdout)
    s = info["streams"][0]
    w, h = s["width"], s["height"]
    if any(abs(int(float(d.get("rotation", 0)))) in (90, 270) for d in s.get("side_data_list", [])):
        w, h = h, w
    num, den = (int(x) for x in (s.get("avg_frame_rate") if s.get("avg_frame_rate", "0/0") != "0/0" else s["r_frame_rate"]).split("/"))
    # celular grava com velocidade variável: a média sai quebrada (ex.: 1349/45); usa a velocidade padrão mais perto
    if den not in (1, 1001):
        padrao = [(24000, 1001), (24, 1), (25, 1), (30000, 1001), (30, 1), (50, 1), (60000, 1001), (60, 1)]
        perto = min(padrao, key=lambda f: abs(f[0] / f[1] - num / den))
        if abs(perto[0] / perto[1] - num / den) / (num / den) < 0.03:
            num, den = perto
    dur = float(s.get("duration") or info["format"]["duration"])
    return dict(largura=w, altura=h, fps_num=num, fps_den=den, fps=num / den, duracao=dur)


def duracao_do_video(v):
    """Duração do vídeo em segundos pelas constantes de src/VideoN/Composicao.tsx (QUADROS / FPS), sem abrir o vídeo."""
    comp = open(os.path.join(REMOTION, "src", v, "Composicao.tsx")).read()
    num, _, den = re.search(r"const FPS = (.*?);", comp).group(1).partition("/")
    return int(re.search(r"const QUADROS = (\d+);", comp).group(1)) / (float(num) / float(den or 1))
