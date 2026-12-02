"""Máscaras das duas piscadas do início: o corpo da pessoa (sem o fundo) nos quadros 0 a 8, recortados com o MESMO centro
do enquadramento da composição, pelo recorte de pessoa do macOS (binário `recortar_corpo`; branco = corpo, transparente = fundo).

  ../../../py ferramentas/mascaras.py VideoN        → public/VideoN/mascaras/corpo-00.png … corpo-08.png
"""
import os, shutil, subprocess, sys, tempfile
from comum import binario, no_projeto, nome_video, programa, video_do_projeto
from recorte import filtro_recorte

v = nome_video(sys.argv[1]) if len(sys.argv) == 2 else sys.exit(__doc__)
no_projeto()
video = video_do_projeto(v)
enq = f"src/{v}/enquadramento.json"
if not os.path.exists(enq):
    sys.exit(f"PAROU: falta {enq} (rode antes o enquadramento.py)")
tmp = tempfile.mkdtemp()
subprocess.run(["nice", "-n", "15", programa("ffmpeg"), "-v", "error", "-y", "-i", video, "-vf", filtro_recorte(video, enq, 0),
                "-frames:v", "9", "-start_number", "0", f"{tmp}/q%02d.png"], check=True)
os.makedirs(f"public/{v}/mascaras", exist_ok=True)
recortar = binario("recortar_corpo")
for n in range(9):
    subprocess.run(["nice", "-n", "15", recortar, f"{tmp}/q{n:02d}.png", f"public/{v}/mascaras/corpo-{n:02d}.png"], check=True)
shutil.rmtree(tmp, ignore_errors=True)
print(f"ok: 9 máscaras em public/{v}/mascaras (quadros 0–8; as piscadas usam 1–2 e 5–6)")
