"""Transcrição com tempo por palavra, no próprio Mac (Whisper large-v3-turbo).

  ./py ferramentas/transcrever.py <video_ou_audio> <saida.json> [--idioma pt|en|es|auto]

Saída: {"palavras": [{"w": "palavra,", "s": 0.0, "e": 0.32}, ...], "texto": "...", "idioma": "pt", "dur": 49.5}
Mac com chip Apple (M1, M2, M3, M4...): mlx-whisper, rápido. Mac Intel: faster-whisper, mais lento.
Na primeira vez baixa o modelo (~1,6 GB); depois fica guardado.
"""
import argparse, json, os, platform, shutil, subprocess, sys, time

import numpy as np


def audio_16k(arq):
    ff = shutil.which("ffmpeg") or sys.exit("PAROU: ffmpeg não encontrado (rode o instalar.sh)")
    pcm = subprocess.run([ff, "-v", "error", "-i", arq, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.float32).copy()


def com_mlx(audio, idioma):
    import mlx_whisper
    r = mlx_whisper.transcribe(audio, path_or_hf_repo="mlx-community/whisper-large-v3-turbo",
                               language=None if idioma == "auto" else idioma, word_timestamps=True,
                               condition_on_previous_text=False, verbose=None)
    pal = [dict(w=w["word"].strip(), s=round(float(w["start"]), 3), e=round(float(w["end"]), 3))
           for s in r.get("segments", []) for w in s.get("words", [])]
    return pal, r.get("language", idioma)


def com_faster(audio, idioma):
    from faster_whisper import WhisperModel
    m = WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", device="cpu", compute_type="int8")
    segs, info = m.transcribe(audio, language=None if idioma == "auto" else idioma, word_timestamps=True,
                              condition_on_previous_text=False)
    pal = [dict(w=w.word.strip(), s=round(float(w.start), 3), e=round(float(w.end), 3)) for s in segs for w in s.words]
    return pal, getattr(info, "language", idioma)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada")
    ap.add_argument("saida")
    ap.add_argument("--idioma", default="pt")
    a = ap.parse_args()
    t0 = time.time()
    audio = audio_16k(a.entrada)
    apple = platform.machine() == "arm64" and sys.platform == "darwin"
    pal, idioma = (com_mlx if apple else com_faster)(audio, a.idioma)
    pal = [p for p in pal if p["w"]]
    r = dict(palavras=pal, texto=" ".join(p["w"] for p in pal), idioma=idioma, dur=round(len(audio) / 16000, 3))
    r["duracao"] = r["dur"]
    os.makedirs(os.path.dirname(os.path.abspath(a.saida)), exist_ok=True)
    json.dump(r, open(a.saida, "w"), ensure_ascii=False, indent=1)
    print(f"ok: {len(pal)} palavras, {r['dur']:.1f} s de áudio, em {time.time() - t0:.0f} s → {a.saida}")


if __name__ == "__main__":
    main()
