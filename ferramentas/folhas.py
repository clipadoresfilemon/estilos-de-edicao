"""Folhas de quadros (com o tempo de cada quadro) e, se pedir, a transcrição com tempo de um vídeo de referência.

  python3 analise/folhas.py video.mp4                       # 1 quadro a cada 0,1 s, 20 por folha
  python3 analise/folhas.py video.mp4 --passo 0.033 --de 2 --ate 4   # todos os quadros de um trecho
  python3 analise/folhas.py video.mp4 --transcrever         # também a transcrição (precisa do whisper)

Sai em <pasta do vídeo>/<nome>_analise/: folhas/f0001.jpg… (grade 5×4) e folhas.json
({"passo": 0.1, "por_folha": 20, "quadros": [{"folha": "f0001.jpg", "posicao": 1, "tempo": 0.0}, …]}).
"""
import argparse, json, os, shutil, subprocess, sys

COLUNAS, LINHAS = 5, 4


def duracao(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--passo", type=float, default=0.1, help="segundos entre um quadro e o próximo")
    ap.add_argument("--de", type=float, default=0.0)
    ap.add_argument("--ate", type=float)
    ap.add_argument("--largura", type=int, default=360, help="largura de cada quadro na folha")
    ap.add_argument("--transcrever", action="store_true")
    a = ap.parse_args()

    if not shutil.which("ffmpeg"):
        sys.exit("falta o ffmpeg (ver COMO-INSTALAR.md)")
    nome = os.path.splitext(os.path.basename(a.video))[0]
    saida = os.path.join(os.path.dirname(os.path.abspath(a.video)), f"{nome}_analise")
    folhas = os.path.join(saida, "folhas")
    os.makedirs(folhas, exist_ok=True)

    ate = a.ate if a.ate is not None else duracao(a.video)
    por_folha = COLUNAS * LINHAS
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a.de), "-to", str(ate), "-i", a.video,
                    "-vf", f"fps=1/{a.passo},scale={a.largura}:-2,tile={COLUNAS}x{LINHAS}:padding=4:color=black",
                    "-q:v", "3", os.path.join(folhas, "f%04d.jpg")], check=True)

    n = int((ate - a.de) / a.passo) + 1
    quadros = [{"folha": f"f{i // por_folha + 1:04d}.jpg", "posicao": i % por_folha + 1,
                "tempo": round(a.de + i * a.passo, 3)} for i in range(n)]
    json.dump({"passo": a.passo, "por_folha": por_folha, "grade": f"{COLUNAS}x{LINHAS} (da esquerda para a direita, de cima para baixo)",
               "quadros": quadros}, open(os.path.join(saida, "folhas.json"), "w"), ensure_ascii=False, indent=1)
    print(f"{len(os.listdir(folhas))} folhas em {folhas}")

    if a.transcrever:
        if not shutil.which("whisper"):
            sys.exit("falta o whisper: pip install -U openai-whisper (ou use uma nuvem; ver analise/COMO-MEDIR.md)")
        subprocess.run(["whisper", a.video, "--model", "small", "--word_timestamps", "True",
                        "--output_format", "json", "--output_dir", saida], check=True)
        bruto = os.path.join(saida, f"{nome}.json")
        if os.path.exists(bruto):
            os.replace(bruto, os.path.join(saida, "transcricao.json"))
        print(f"transcrição em {os.path.join(saida, 'transcricao.json')}")


if __name__ == "__main__":
    main()
