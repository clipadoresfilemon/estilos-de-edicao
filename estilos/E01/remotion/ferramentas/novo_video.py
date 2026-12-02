"""Prepara um vídeo novo no projeto: liga o vídeo, copia o MODELO para src/VideoN/ com as constantes do vídeo e registra
a composição no Root.tsx.

  ../../../py ferramentas/novo_video.py VideoN        (de dentro de estilos/E01/remotion)

- vídeo: estilos/E01/videos/VideoN.mp4 (o painel grava ali) → public/VideoN/video.mp4 (segundo nome do mesmo arquivo,
  não ocupa espaço);
- src/modelo/ → src/VideoN/ (Composicao.tsx com VIDEO, FPS, QUADROS e o tamanho original já em pé);
- Root.tsx: a importação e a composição E01-VideoN (e a folha Folha-VideoN).
"""
import os, re, shutil, subprocess, sys
from comum import ESTILO, REMOTION, no_projeto, nome_video, programa, sondar

v = nome_video(sys.argv[1]) if len(sys.argv) > 1 else sys.exit(__doc__)
no_projeto()
brutos = [f for f in sorted(os.listdir(os.path.join(ESTILO, "videos"))) if os.path.splitext(f)[0] == v]
if not brutos:
    sys.exit(f"PAROU: falta estilos/E01/videos/{v}.mp4")
bruto = os.path.join(ESTILO, "videos", sorted(brutos, key=lambda f: not f.lower().endswith(".mp4"))[0])
ext = os.path.splitext(bruto)[1].lower()
os.makedirs(f"public/{v}", exist_ok=True)
destino = f"public/{v}/video{ext}"
if os.path.lexists(destino):
    os.remove(destino)
try:
    os.link(bruto, destino)
except OSError:
    shutil.copy2(bruto, destino)

info = sondar(destino)
# quadros = pacotes de vídeo contados sem decodificar (rápido); se não der, pela duração
r = subprocess.run([programa("ffprobe"), "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                    "stream=nb_read_packets", "-of", "csv=p=0", destino], capture_output=True, text=True)
try:
    quadros = int(r.stdout.strip().split(",")[0])
except ValueError:
    quadros = int(info["duracao"] * info["fps"])
quadros = min(quadros, int(info["duracao"] * info["fps"] + 0.5))

pasta = f"src/{v}"
if os.path.exists(pasta):
    sys.exit(f"PAROU: {pasta} já existe (vídeo já preparado). Para refazer do zero, apague a pasta e a linha dele no Root.tsx.")
shutil.copytree("src/modelo", pasta)
comp = open(f"{pasta}/Composicao.tsx").read()
fps = f"{info['fps_num']} / {info['fps_den']}" if info["fps_den"] != 1 else str(info["fps_num"])
troca = {
    r'const VIDEO = ".*?";': f'const VIDEO = "{v}";',
    r"const FPS = .*?;": f"const FPS = {fps};",
    r"const QUADROS = .*?;": f"const QUADROS = {quadros};",
    r"const LARGURA_ORIGINAL = \d+;": f"const LARGURA_ORIGINAL = {info['largura']};",
    r"const ALTURA_ORIGINAL = \d+;": f"const ALTURA_ORIGINAL = {info['altura']};",
}
for a, b in troca.items():
    comp, n = re.subn(a, b, comp, count=1)
    assert n == 1, a
comp = re.sub(r"\A(//.*\n)+", f"// E01-{v}: cópia de src/modelo/ com as constantes deste vídeo (novo_video.py).\n"
              f"// Vídeo: estilos/E01/videos/{os.path.basename(bruto)} → public/{v}/video{ext}; {info['largura']}×{info['altura']}, "
              f"{info['fps']:.3f} q/s, {info['duracao']:.2f} s ({quadros} quadros).\n", comp, count=1)
if ext != ".mp4":
    comp = comp.replace("/video.mp4`", f"/video{ext}`")
open(f"{pasta}/Composicao.tsx", "w").write(comp)

root = open("src/Root.tsx").read()
imp = f'import {{ Composicao as Composicao{v} }} from "./{v}/Composicao";\n'
if imp not in root:
    root = root.replace("// </importacoes>", imp + "// </importacoes>")
    root = root.replace("      {/* </composicoes> */}", f"      <Composicao{v} />\n      {{/* </composicoes> */}}")
    open("src/Root.tsx", "w").write(root)

deitado = info["largura"] / info["altura"] > 1080 / 1920
musica = [f for f in os.listdir(os.path.join(ESTILO, "videos")) if f.startswith(f"{v}-musica.")]
print(f"ok: {v} · {info['largura']}×{info['altura']} ({'deitado: vira em pé, recorte acompanha a cabeça' if deitado else 'em pé'}) · "
      f"{info['fps']:.3f} q/s · {info['duracao']:.2f} s · {quadros} quadros · composição E01-{v} e Folha-{v} registradas"
      + (f" · trilha enviada: videos/{musica[0]}" if musica else "")
      + (" · VÍDEO LONGO (acima de 2 min): seguir também a seção 'Vídeo longo' do PROCESSO.md" if info["duracao"] > 120 else ""))
