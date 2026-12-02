"""Confere o render antes de entregar: decodifica inteiro sem erro, 1080×1920, tem som (e não é silêncio) e a duração bate
com a composição.

  ../../../py ferramentas/conferir_render.py ../renders/VideoN-E01.mp4 VideoN
"""
import json, os, re, subprocess, sys
from comum import no_projeto, nome_video, programa

if len(sys.argv) != 3:
    sys.exit(__doc__)
mp4, v = os.path.abspath(sys.argv[1]), nome_video(sys.argv[2])
no_projeto()
prob = []
info = json.loads(subprocess.run([programa("ffprobe"), "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration",
                                  "-of", "json", mp4], capture_output=True, text=True).stdout or "{}")
ss = info.get("streams", [])
vid = [s for s in ss if s.get("codec_type") == "video"]
if not vid or (vid[0].get("width"), vid[0].get("height")) != (1080, 1920):
    prob.append(f"vídeo não é 1080×1920: {vid[:1]}")
if not any(s.get("codec_type") == "audio" for s in ss):
    prob.append("sem faixa de som")
dur = float(info.get("format", {}).get("duration", 0))
comp = open(f"src/{v}/Composicao.tsx").read()
fps_txt = re.search(r"const FPS = (.*?);", comp).group(1)
num, _, den = fps_txt.partition("/")
fps = float(num) / float(den or 1)
quadros = int(re.search(r"const QUADROS = (\d+);", comp).group(1))
if abs(dur - quadros / fps) > 0.2:
    prob.append(f"duração {dur:.2f} s, a composição tem {quadros / fps:.2f} s")
err = subprocess.run(["nice", "-n", "10", programa("ffmpeg"), "-v", "error", "-i", mp4, "-af", "volumedetect", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
erros = [l for l in err.splitlines() if "error" in l.lower()]
if erros:
    prob.append(f"erros ao decodificar: {erros[:3]}")
m = re.search(r"mean_volume: (-?[\d.]+) dB", err)
media = float(m.group(1)) if m else -99
if media < -45:
    prob.append(f"som quase mudo (média {media} dB)")
if prob:
    sys.exit("RENDER COM PROBLEMA: " + " · ".join(prob))
print(f"ok: {os.path.basename(mp4)} · 1080×1920 · {dur:.2f} s · som com média {media:.1f} dB · decodificado inteiro sem erro")
