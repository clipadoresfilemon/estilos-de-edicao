"""Voz — a 1ª etapa de todo vídeo. O vídeo chega com o áudio já tratado: aqui só se acerta o NÍVEL.

Tira o áudio do próprio vídeo e leva ao nível padrão de todo vídeo (−19,5 LUFS; pico no máximo −1 dB), em WAV sem perda.
Os volumes dos efeitos e da trilha só valem com a voz nesse nível (voz 6 dB mais baixa = trilha baixa e efeitos altos).
Se a voz veio só num canal (o outro 12 dB ou mais abaixo), o canal com voz vai para os dois lados.

  ../../../py ferramentas/voz.py VideoN        → public/VideoN/voz.wav
"""
import math, os, subprocess, sys
import numpy as np
from comum import no_projeto, nome_video, programa, video_do_projeto

VOZ_LUFS = -19.5   # nível padrão da voz em todo vídeo
PICO_MAX = -1.0
FF = programa("ffmpeg")


def ffmpeg(*args):
    subprocess.run(["nice", "-n", "15", FF, "-v", "error", "-y", *args], check=True)


def lufs(p, antes=""):
    out = subprocess.run([FF, "-hide_banner", "-nostats", "-i", p, "-vn", "-af", f"{antes}ebur128=peak=sample", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    i = float([l for l in out.splitlines() if l.strip().startswith("I:")][-1].split()[1])
    pk = float([l for l in out.splitlines() if l.strip().startswith("Peak:")][-1].split()[1])
    return i, pk


def canal_unico(video):
    # numpy (não lista do Python): num vídeo de 30 min são ~29 milhões de amostras a 8 kHz
    raw = subprocess.run([FF, "-v", "error", "-i", video, "-vn", "-ac", "2", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout
    n = len(raw) // 4
    if not n:
        sys.exit("PAROU: o vídeo não tem áudio")
    a = np.frombuffer(raw[: n * 4], np.int16).reshape(-1, 2).astype(np.float32)
    db = lambda x: 10 * math.log10(float(np.mean(x * x)) + 1e-9)
    e, d = db(a[:, 0]), db(a[:, 1])
    if abs(e - d) < 12:
        return ""
    c = "c0" if e > d else "c1"
    print(f"voz só num canal (esquerdo {e:.0f} dB, direito {d:.0f} dB): o canal com voz vai para os dois lados")
    return f"pan=stereo|c0={c}|c1={c},"


if __name__ == "__main__":
    v = nome_video(sys.argv[1]) if len(sys.argv) == 2 else sys.exit(__doc__)
    no_projeto()
    video = video_do_projeto(v)
    centro = canal_unico(video)
    i, pk = lufs(video, centro)
    ganho = VOZ_LUFS - i
    filtro = f"{centro}volume={ganho:.2f}dB"
    if pk + ganho > PICO_MAX:   # só segura os picos se passariam de −1 dB
        filtro += f",alimiter=limit={10 ** (PICO_MAX / 20):.3f}:attack=5:release=50:level=0"
    saida = f"public/{v}/voz.wav"
    ffmpeg("-i", video, "-vn", "-af", filtro, "-c:a", "pcm_s16le", "-ar", "48000", saida)
    i2, pk2 = lufs(saida)
    print(f"ok: {saida} (voz {i:.1f} → {i2:.1f} LUFS, ganho {ganho:+.1f} dB, pico {pk2:.1f} dB)")
