#!/usr/bin/env python3
"""Manchete do E03 (o print de matéria e a faixa branca) e a imagem de apoio. Rodar de estilos/E03/remotion.

  ../../../py ferramentas/prints.py materia VideoN "<link da matéria>"     # print da matéria (Chrome headless, 3×)
  ../../../py ferramentas/prints.py faixa   VideoN "<título real da matéria>"  # public/VideoN/prints/p1_faixa.png
  ../../../py ferramentas/prints.py apoio   VideoN bN "<o que a imagem mostra>"  # imagem neutra pelo codex → brolls/bN.png

Vídeo longo com mais de uma manchete: `--id p2` (p3…) no materia e no faixa grava p2_materia.png / p2_faixa.png, e o
plano M do desenho diz qual usa (`"print": "p2"`; sem o campo, p1).

materia: abre a página num Chrome headless (o do sistema, ou o que o Remotion baixou em node_modules/.remotion),
  janela 1200×1600 em escala 3, e grava prints/p1_materia.png + prints/p1_fonte.txt (link e data). Serve para ler o
  título real e guardar a fonte; no vídeo entra a faixa. Página com login, paywall ou CAPTCHA: desistir dessa matéria.
faixa: retângulo branco com o título, preto, sem serifa, negrito, até 2 linhas, ~1000 px de largura (Pillow).
  Não imita a página nem a marca do site. O Modelo põe a faixa no plano M, logo abaixo da legenda.
apoio: só quando não há matéria real: pede ao `codex exec` uma imagem neutra (sem texto, sem marca, sem pessoa real)
  e grava em public/VideoN/brolls/bN.png (o Modelo aceita imagem no lugar do B-roll). Sem o comando codex: sai com
  aviso, e o plano M volta a ser B (rosto fechado) — o vídeo segue sem manchete.
"""
import glob, os, re, shutil, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comum as C  # noqa: E402


def achar_chrome():
    for nome in ("google-chrome", "chromium", "chromium-browser", "chrome"):
        p = shutil.which(nome)
        if p:
            return p
    for app in ("Google Chrome", "Chromium", "Brave Browser", "Microsoft Edge"):
        p = f"/Applications/{app}.app/Contents/MacOS/{app}"
        if os.path.exists(p):
            return p
    achados = glob.glob(os.path.join(C.REMOTION, "node_modules", ".remotion", "**", "chrome-headless-shell"), recursive=True)
    achados = [p for p in achados if os.path.isfile(p) and os.access(p, os.X_OK)]
    return achados[0] if achados else None


def materia(v, url, pid="p1"):
    chrome = achar_chrome()
    if not chrome:
        sys.exit("SEM CHROME: não achei um Chrome para o print (seguir sem manchete)")
    pasta = os.path.join(C.PUBLIC, v, "prints")
    os.makedirs(pasta, exist_ok=True)
    out = os.path.join(pasta, f"{pid}_materia.png")
    p = subprocess.run(C.NICE + [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--mute-audio",
                                 "--window-size=1200,1600", "--force-device-scale-factor=3", "--virtual-time-budget=8000",
                                 f"--screenshot={out}", url], capture_output=True, text=True, timeout=120)
    if not os.path.exists(out):
        sys.exit(f"SEM PRINT: o Chrome não gravou a página ({(p.stderr or '')[-200:]})")
    open(os.path.join(pasta, f"{pid}_fonte.txt"), "w").write(f"{url}\n{time.strftime('%Y-%m-%d %H:%M')}\n")
    print(f"ok: {out} (olhe o print: login, paywall ou aviso de cookies = escolher outra matéria)")


def fonte_negrito(tam):
    from PIL import ImageFont
    for p in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/Helvetica.ttc",
              "/Library/Fonts/Arial Bold.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, tam, index=1 if p.endswith(".ttc") else 0)
            except OSError:
                continue
    return ImageFont.load_default(size=tam)


def faixa(v, titulo, pid="p1"):
    from PIL import Image, ImageDraw
    W, PAD_X, PAD_Y, ENTRE = 1000, 36, 26, 1.18
    tam = 50
    while True:
        f = fonte_negrito(tam)
        palavras, linhas, cur = titulo.split(), [], ""
        for w in palavras:
            t = (cur + " " + w).strip()
            if f.getlength(t) <= W - 2 * PAD_X:
                cur = t
            else:
                linhas.append(cur)
                cur = w
        linhas.append(cur)
        if len(linhas) <= 2 or tam <= 30:
            break
        tam -= 2
    linhas = linhas[:2]
    alt = int(PAD_Y * 2 + tam * ENTRE * len(linhas))
    im = Image.new("RGB", (W, alt), "white")
    d = ImageDraw.Draw(im)
    for i, l in enumerate(linhas):
        d.text((PAD_X, PAD_Y + i * tam * ENTRE), l, fill="black", font=f)
    pasta = os.path.join(C.PUBLIC, v, "prints")
    os.makedirs(pasta, exist_ok=True)
    out = os.path.join(pasta, f"{pid}_faixa.png")
    im.save(out)
    print(f"ok: {out} ({len(linhas)} linha(s), {tam} px)")


def apoio(v, nome, descricao):
    codex = shutil.which("codex")
    if not codex:
        sys.exit("SEM CODEX: sem imagem de apoio; o plano M volta a ser B e o vídeo segue sem manchete")
    out = os.path.join(C.PUBLIC, v, "brolls", f"{nome}.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    pedido = (f"Gere uma imagem fotográfica vertical (1080x1920), neutra, sem texto, sem logotipo, sem marca e sem rosto "
              f"de pessoa real, que mostre: {descricao}. Salve o PNG exatamente em {out} e não faça mais nada.")
    subprocess.run([codex, "exec", "--skip-git-repo-check", pedido], timeout=900)
    if not os.path.exists(out):
        sys.exit("SEM IMAGEM: o codex não gravou o arquivo; o plano M volta a ser B e o vídeo segue sem manchete")
    print(f"ok: {out} (imagem de apoio gerada, não é foto real: dizer isso no fim)")


if __name__ == "__main__":
    a = sys.argv[1:]
    pid = "p1"
    if "--id" in a:
        k = a.index("--id")
        pid = a[k + 1] if k + 1 < len(a) else ""
        del a[k:k + 2]
        if not re.fullmatch(r"p\d+", pid):
            sys.exit("--id tem de ser p1, p2, p3…")
    if len(a) < 3 or a[0] not in ("materia", "faixa", "apoio"):
        sys.exit(__doc__)
    v = C.validar_video(a[1])
    if a[0] == "materia":
        materia(v, a[2], pid)
    elif a[0] == "faixa":
        faixa(v, a[2], pid)
    else:
        if len(a) < 4:
            sys.exit(__doc__)
        apoio(v, a[2], a[3])
