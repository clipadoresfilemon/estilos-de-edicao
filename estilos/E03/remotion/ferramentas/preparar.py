#!/usr/bin/env python3
"""Começo de todo vídeo do E03, num comando, tudo no Mac (rodar de estilos/E03/remotion):

  ../../../py ferramentas/preparar.py VideoN [--refazer]

Lê estilos/E03/videos/VideoN.mp4 e faz, pulando o que já existe (--refazer faz tudo de novo):
 1. public/VideoN/bruto.mp4 — clone APFS do vídeo (cp -c, não ocupa espaço); recodifica só se o vídeo tiver rotação gravada;
 2. public/VideoN/voz.wav — o áudio do vídeo em mono 48 kHz (o Remotion toca a voz daqui, com o voz_volume);
 3. videos/VideoN_trabalho/info.json — tamanho, fps, duração, voz em LUFS e pico;
 4. src/VideoN/transcricao.json — transcrição local (<raiz>/ferramentas/transcrever.py), AINDA POR CORRIGIR;
    videos/VideoN_trabalho/pausas.json e LEGENDA-VideoN.md (uma frase por linha, com o tempo);
 5. folhas de quadros (<raiz>/ferramentas/folhas.py) → videos/VideoN_analise/folhas/: 1 por segundo até 2 min; num vídeo
    longo, ~180 quadros no total (8 min → 1 a cada 3 s; 30 min → 1 a cada 10 s), para dar para olhar tudo;
 6. src/VideoN/enquadramento.json (ferramentas/enquadramento.py: emendas + cabeça a cada 0,5 s);
 7. src/VideoN/VideoN.tsx (cópia do src/Modelo/Modelo.tsx com os nomes trocados), um desenho.json provisório
    (o vídeo inteiro em rosto aberto) e o registro no src/Root.tsx — o Studio já abre o VideoN.
"""
import math, os, re, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comum as C  # noqa: E402


def passo(nome):
    print(f"\n== {nome}", flush=True)


def bruto_publico(v, refazer):
    orig = C.bruto_original(v)
    dest = os.path.join(C.PUBLIC, v, "bruto.mp4")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.exists(dest) and not refazer:
        return dest
    info = C.sondar(orig)
    if os.path.exists(dest):
        os.remove(dest)
    if info["rotacao"] == 0 and orig.lower().endswith(".mp4"):
        r = subprocess.run(["cp", "-c", orig, dest])
        if r.returncode != 0:
            shutil.copy2(orig, dest)
        print(f"bruto: clone de {os.path.basename(orig)}")
    else:  # rotação gravada ou .mov: grava em pé de verdade, 30 fps, H.264 (o Remotion lê sem surpresa)
        subprocess.run(C.NICE + [C.ferramenta("ffmpeg"), "-v", "error", "-y", "-i", orig, "-r", str(C.FPS), "-c:v", "libx264",
                                 "-crf", "16", "-preset", "medium", "-g", "30", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                                 "-movflags", "+faststart", dest], check=True)
        print("bruto: recodificado (rotação ou formato)")
    return dest


def voz(v, bruto, refazer):
    dest = os.path.join(C.PUBLIC, v, "voz.wav")
    if not os.path.exists(dest) or refazer:
        subprocess.run(C.NICE + [C.ferramenta("ffmpeg"), "-v", "error", "-y", "-i", bruto, "-vn", "-ac", "1", "-ar", "48000",
                                 "-c:a", "pcm_s16le", dest], check=True)
    return dest


def transcrever(v, voz_wav, tr, refazer):
    dest = os.path.join(C.SRC, v, "transcricao.json")
    if os.path.exists(dest) and not refazer:
        return C.ler_json(dest)["palavras"]
    bruta = os.path.join(tr, "transcricao_bruta.json")
    subprocess.run(C.NICE + [os.path.join(C.RAIZ, "py"), os.path.join(C.RAIZ, "ferramentas", "transcrever.py"), voz_wav, bruta],
                   check=True)
    pal = C.ler_json(bruta)["palavras"]
    C.gravar_json(dest, {"palavras": pal, "fonte": "transcrição local, texto AINDA POR CORRIGIR (PROCESSO §1)"}, indent=0)
    return pal


def pausas_e_legenda(v, pal, dur, tr):
    pausas = []
    if pal and pal[0]["s"] > 0.25:
        pausas.append([0.0, round(pal[0]["s"], 3)])
    for a, b in zip(pal, pal[1:]):
        if b["s"] - a["e"] >= 0.25:
            pausas.append([round(a["e"], 3), round(b["s"], 3)])
    if pal and dur - pal[-1]["e"] > 0.25:
        pausas.append([round(pal[-1]["e"], 3), round(dur, 3)])
    C.gravar_json(os.path.join(tr, "pausas.json"), {"pausas": pausas, "dur": round(dur, 3)}, indent=0)
    frases, cur, ini = [], [], None
    for w in pal:
        ini = w["s"] if ini is None else ini
        cur.append(w["w"])
        if w["w"][-1:] in ".?!":
            frases.append(f"{ini:6.2f}  {' '.join(cur)}")
            cur, ini = [], None
    if cur:
        frases.append(f"{ini:6.2f}  {' '.join(cur)}")
    open(os.path.join(tr, f"LEGENDA-{v}.md"), "w").write(f"# Legenda do {v}\n\n" + "\n".join(frases) + "\n")


def novo_codigo(v, info):
    pasta = os.path.join(C.SRC, v)
    tsx = os.path.join(pasta, f"{v}.tsx")
    if not os.path.exists(tsx):
        s = open(os.path.join(C.SRC, "Modelo", "Modelo.tsx")).read()
        s = s.replace("const PASTA = 'Modelo';", f"const PASTA = '{v}';")
        s = re.sub(r"\bMODELO_", v.upper() + "_", s)
        s = s.replace("export const Modelo:", f"export const {v}:")
        s = s.replace("// MODELO do E03 — o código do último vídeo aprovado, sem os arquivos dele. Não registrar este modelo no Root.tsx:\n"
                      "// o ferramentas/preparar.py copia esta pasta para src/VideoN/, troca os nomes e registra o VideoN.\n",
                      f"// {v} do E03 — cópia do src/Modelo/ (ferramentas/preparar.py).\n")
        open(tsx, "w").write(s)
    des = os.path.join(pasta, "desenho.json")
    if not os.path.exists(des):  # provisório: o vídeo inteiro em rosto aberto (o rascunho.py escreve o de verdade)
        dur = int(info["dur"] * C.FPS) / C.FPS
        C.gravar_json(des, {"dur": round(dur, 3), "bruto": [info["w"], info["h"]], "voz_volume": 1.0, "efeitos_fator": 1.0,
                            "headline": "", "topo_cabelo_fator": 1.05, "segs": [{"de": 0.0, "ate": round(dur, 3), "tipo": "A"}]})
    root = os.path.join(C.SRC, "Root.tsx")
    r = open(root).read()
    if f"'./{v}/{v}'" not in r:
        if "from 'remotion'" not in r:
            r = r.replace("import React from 'react';\n", "import React from 'react';\nimport {Composition} from 'remotion';\n"
                          "import {ALTURA, FPS, LARGURA} from './componentes/constantes';\n", 1)
        ancora = "\nexport const RemotionRoot: React.FC"
        fim = "    </>\n  );"
        if ancora not in r or fim not in r:
            sys.exit("PAROU: não reconheci o src/Root.tsx (registre o vídeo à mão)")
        r = r.replace(ancora, f"\nimport {{{v}, {v.upper()}_DURACAO}} from './{v}/{v}';\n{ancora}", 1)
        r = r.replace(fim, f"      <Composition id=\"{v}\" component={{{v}}} durationInFrames={{{v.upper()}_DURACAO}} fps={{FPS}} "
                      f"width={{LARGURA}} height={{ALTURA}} />\n{fim}", 1)
        open(root, "w").write(r)
    print(f"ok: src/{v}/{v}.tsx, desenho.json e Root.tsx")


def main(v, refazer):
    C.validar_video(v)
    tr = C.trabalho(v)
    passo("1. bruto")
    bruto = bruto_publico(v, refazer)
    info = C.sondar(bruto)
    print(f"{info['w']}×{info['h']}, {info['fps']:.2f} fps, {info['dur']:.2f} s")
    passo("2. voz")
    vw = voz(v, bruto, refazer)
    li, pk = C.lufs(vw)
    info.update(voz_lufs=li, voz_pico_db=pk)
    C.gravar_json(os.path.join(tr, "info.json"), info)
    print(f"voz: {li} LUFS, pico {pk} dB")
    passo("3. transcrição (local)")
    pal = transcrever(v, vw, tr, refazer)
    pausas_e_legenda(v, pal, info["dur"], tr)
    print(f"{len(pal)} palavras · texto em {os.path.relpath(os.path.join(tr, f'LEGENDA-{v}.md'), C.E03)}")
    passo_folha = 1 if not C.eh_longo(info["dur"]) else math.ceil(info["dur"] / 180)
    passo(f"4. folhas (1 quadro a cada {passo_folha} s)")
    analise = os.path.join(C.E03, "videos", f"{v}_analise")
    if not os.path.isdir(os.path.join(analise, "folhas")) or refazer:
        subprocess.run(C.NICE + [os.path.join(C.RAIZ, "py"), os.path.join(C.RAIZ, "ferramentas", "folhas.py"),
                                 C.bruto_original(v), "--passo", str(passo_folha)], check=True)
    print(f"folhas em {os.path.relpath(analise, C.E03)}/folhas/")
    passo("5. enquadramento")
    enq = os.path.join(C.SRC, v, "enquadramento.json")
    if not os.path.exists(enq) or refazer:
        subprocess.run([sys.executable, os.path.join(C.AQUI, "enquadramento.py"), v], check=True)
    passo("6. código do vídeo")
    novo_codigo(v, info)
    print("\nPRÓXIMO: corrigir o texto inteiro de src/%s/transcricao.json (PROCESSO §1)." % v)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    main(a[0], "--refazer" in a)
