#!/usr/bin/env python3
"""Do desenho ao render do E03 num comando, no Mac (rodar de estilos/E03/remotion):

  ../../../py ferramentas/renderizar.py VideoN [--forcar] [--sem-folha]

Antes de renderizar, para se:
  - um B-roll cheio (D) for deitado e não tiver "foco" no desenho.json (em pé mostra só ~1/4 da largura);
  - um clipe acabar antes do tempo em que é usado (ini + duração do plano > duração do arquivo = quadro preto);
  - faltar etapa (ferramentas/etapas.py conferir), a fonte public/fontes/ArialRoundedBold.ttf, ou o tsc acusar erro;
  - faltar disco para o render (vídeo longo: ~52 MB por minuto de saída, e o Remotion precisa de ~3× isso livre).
  Antes do render, escreve a estimativa de tempo (medida num Mac M4: ver PROCESSO, "Vídeo longo").
  (--forcar passa só pelos dois primeiros.) Avisa, sem parar: clipe em pé na metade de cima e clipe com menos de 720 px.
Depois:
  1. folha de quadros: o meio de cada plano (até 12), em escala 0,5, numa imagem só → videos/VideoN_trabalho/folha.jpg;
  2. render local: nice -n 10 npx remotion render src/index.ts VideoN ../renders/VideoN-E03.mp4 --concurrency=50% --scale 1
     (versão nova = VideoN-E03-v2.mp4, -v3…; nunca sobrescreve);
  3. confere: decodifica inteiro sem erro, tem som, loudness perto de −21 LUFS (avisa fora de −24 a −18), duração certa;
  4. última linha: PRONTO: estilos/E03/renders/<arquivo>.
"""
import json, os, re, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comum as C  # noqa: E402
import etapas as ET  # noqa: E402

MB_POR_MIN = 52               # tamanho do render (H.264 do Remotion, 1080×1920), medido no teste do PROCESSO
MIN_RENDER_POR_MIN = 5.5  # minutos de render por minuto de vídeo (Mac M4, 50 % dos núcleos, nice; medido com o Mac ocupado)


def conferir_disco(d):
    minutos = d["dur"] / 60
    precisa = minutos * MB_POR_MIN * 3 + 500
    livre = shutil.disk_usage(C.E03).free / 1e6
    print(f"render: ~{minutos * MB_POR_MIN:.0f} MB; estimativa ~{max(1, round(minutos * MIN_RENDER_POR_MIN))} min "
          f"(Mac M4; mais lento com o Mac ocupado) · disco livre {livre / 1000:.1f} GB", flush=True)
    if livre < precisa:
        sys.exit(f"PAROU: pouco disco para o render ({livre / 1000:.1f} GB livres, precisa de ~{precisa / 1000:.1f} GB). "
                 "Libere espaço (renders antigos, prévias de B-roll) e rode de novo.")


def conferir_desenho(v, forcar):
    d = C.ler_json(os.path.join(C.SRC, v, "desenho.json"))
    para, aviso = [], []
    for nome, ini, dur, tipo, foco in ET.usos_de_broll(d):
        achados = [os.path.join(C.PUBLIC, v, "brolls", f"{nome}.{e}") for e in ("mp4", "png", "jpg")]
        f = next((x for x in achados if os.path.exists(x)), None)
        if not f:
            para.append(f"{nome}: arquivo não existe")
            continue
        info = C.sondar(f)
        w, h = info["w"], info["h"]
        if f.endswith(".mp4") and ini + dur > info["dur"] - 0.05:
            para.append(f"{nome}: usa até {ini + dur:.2f} s, o clipe tem {info['dur']:.2f} s")
        if tipo == "D" and w > h and not foco:
            para.append(f"{nome}: DEITADO {w}×{h} no B-roll cheio sem 'foco' (em pé mostra {100 * h * 9 / 16 / w:.0f} % da largura)")
        if tipo == "C" and h > w:
            aviso.append(f"{nome}: em pé {w}×{h} na metade de cima (mostra {100 * w * 950 / 1080 / h:.0f} % da altura)")
        if w < 720:
            aviso.append(f"{nome}: baixa resolução {w}×{h} (fica mole; buscar outro se der)")
    for a in aviso:
        print("aviso:", a)
    if para and not forcar:
        sys.exit("PAROU antes de renderizar:\n  " + "\n  ".join(para) + "\n(corrija o desenho.json ou rode com --forcar)")
    return d


def npx(*args, pesado=True, timeout=None):
    cmd = (C.NICE if pesado else []) + [C.ferramenta("npx"), *args]
    return subprocess.run(cmd, cwd=C.REMOTION, capture_output=True, text=True, timeout=timeout)


def folha(v, d):
    from PIL import Image
    quadros = sorted({min(int((s["de"] + s["ate"]) / 2 * C.FPS), int(d["dur"] * C.FPS) - 2) for s in d["segs"]})
    if len(quadros) > 12:
        quadros = quadros[:: -(-len(quadros) // 12)]
    tmp = tempfile.mkdtemp(prefix="e03-folha-")
    pacote = os.path.join(tmp, "pacote")
    r = npx("remotion", "bundle", "src/index.ts", "--out-dir", pacote)
    if r.returncode != 0:
        print("aviso: folha sem pacote:", (r.stderr or r.stdout)[-400:])
        return None
    ims = []
    for q in quadros:
        out = os.path.join(tmp, f"q{q:05d}.png")
        r = npx("remotion", "still", pacote, v, out, f"--frame={q}", "--scale=0.5", "--timeout=120000")
        if r.returncode == 0 and os.path.exists(out):
            ims.append(Image.open(out).convert("RGB"))
        else:
            print(f"aviso: quadro {q} não saiu: {(r.stderr or r.stdout)[-300:]}")
    if not ims:
        return None
    w, h, cols = 216, 384, 6
    o = Image.new("RGB", (w * cols, h * ((len(ims) + cols - 1) // cols)), "white")
    for k, im in enumerate(ims):
        o.paste(im.resize((w, h)), ((k % cols) * w, (k // cols) * h))
    saida = os.path.join(C.trabalho(v), "folha.jpg")
    o.save(saida, quality=85)
    shutil.rmtree(tmp, ignore_errors=True)
    return saida


def nome_livre(v):
    base = os.path.join(C.E03, "renders", f"{v}-E03")
    if not os.path.exists(base + ".mp4"):
        return base + ".mp4"
    k = 2
    while os.path.exists(f"{base}-v{k}.mp4"):
        k += 1
    return f"{base}-v{k}.mp4"


def main(v, forcar, sem_folha):
    C.validar_video(v)
    d = conferir_desenho(v, forcar)
    r = subprocess.run([sys.executable, os.path.join(C.AQUI, "etapas.py"), "conferir", v], capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        sys.exit("PAROU: falta etapa (ver acima)")
    if not os.path.exists(os.path.join(C.PUBLIC, "fontes", "ArialRoundedBold.ttf")):
        sys.exit("PAROU: falta public/fontes/ArialRoundedBold.ttf (ver public/fontes/LEIA.md)")
    r = npx("tsc", "--noEmit", pesado=False)
    if r.returncode != 0:
        sys.exit("PAROU: tsc com erro:\n" + (r.stdout + r.stderr)[-1500:])
    if not sem_folha:
        f = folha(v, d)
        if f:
            print(f"folha: {os.path.relpath(f, C.RAIZ)} (olhar antes de entregar: cabelo inteiro na dividida, legenda no peito, "
                  "nada preto além da janela, B-roll sem faixa preta)")
    conferir_disco(d)
    final = nome_livre(v)
    rel = os.path.relpath(final, C.REMOTION)
    print(f"render: {os.path.relpath(final, C.RAIZ)} …", flush=True)
    r = subprocess.run(C.NICE + [C.ferramenta("npx"), "remotion", "render", "src/index.ts", v, rel, "--concurrency=50%",
                                 "--scale=1", "--timeout=120000"], cwd=C.REMOTION)
    if r.returncode != 0 or not os.path.exists(final):
        sys.exit("PAROU: o render falhou (ver a saída acima)")
    err = subprocess.run(C.NICE + [C.ferramenta("ffmpeg"), "-v", "error", "-i", final, "-f", "null", "-"],
                         capture_output=True, text=True).stderr.strip()
    som = subprocess.run([C.ferramenta("ffprobe"), "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_name",
                          "-of", "csv=p=0", final], capture_output=True, text=True).stdout.strip()
    li, pk = C.lufs(final)
    info = C.sondar(final)
    conf = {"arquivo": os.path.relpath(final, C.RAIZ), "decodifica": not err, "som": bool(som), "lufs": li, "pico_db": pk,
            "duracao": round(info["dur"], 2), "esperado": round(d["dur"], 2), "tamanho": f"{info['w']}x{info['h']}"}
    print(json.dumps(conf, ensure_ascii=False, indent=1))
    problemas = []
    if err:
        problemas.append(f"não decodifica: {err[:200]}")
    if not som:
        problemas.append("sem som")
    if li is None or not -24 <= li <= -18:
        problemas.append(f"loudness fora do esperado ({li} LUFS; alvo ~−21)")
    if abs(info["dur"] - d["dur"]) > 0.2:
        problemas.append("duração diferente do desenho")
    if problemas:
        print("ATENÇÃO: " + " · ".join(problemas))
    print(f"PRONTO: {os.path.relpath(final, C.RAIZ)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    main(a[0], "--forcar" in a, "--sem-folha" in a)
