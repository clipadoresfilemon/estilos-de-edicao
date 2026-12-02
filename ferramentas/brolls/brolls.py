#!/usr/bin/env python3
"""brolls.py — buscar e baixar B-rolls rápido.

Comandos:
  buscar "texto" [--n 10] [--fonte youtube] [--json]
  baixar URL --saida /caminho/bNN.mp4 [--de S --ate S] [--altura 1080] [--cookies-chrome]
  lote arquivo.json [--paralelo 4] [--cookies-chrome]
  conferir arquivo.mp4 [--quadros 9] [--perto 2.0]

Só biblioteca padrão. Usa yt-dlp, ffmpeg e ffprobe.
"""
import argparse
import collections
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

YTDLP = shutil.which("yt-dlp") or os.path.expanduser("~/.local/bin/yt-dlp")
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"
PY_PIL = sys.executable  # o Python que roda este script (o ./py do pacote tem Pillow)
NICE = ["nice", "-n", "15"]

LIMIAR_CORTE = 18.0  # diferença média (0-255) entre quadros em cinza 96x72


class Falha(Exception):
    pass


# ---------------------------------------------------------------- utilidades

def rodar(cmd, pesado=False, texto=True):
    if pesado:
        cmd = NICE + cmd
    return subprocess.run(cmd, capture_output=True, text=texto)


def motivo_em_portugues(saida):
    s = (saida or "").lower()
    regras = [
        (("login required", "requested content is not available", "rate-limit reached or login",
          "use --cookies", "cookies-from-browser", "sign in to confirm your age"),
         "o site pediu login (tente de novo com --cookies-chrome)"),
        (("private video", "this video is private", "is private"), "vídeo privado"),
        (("429", "too many requests", "rate limit", "rate-limit"), "muitos pedidos, espere um pouco e tente de novo"),
        (("sign in to confirm you", "not a bot"), "o YouTube pediu para confirmar que não é robô (tente com --cookies-chrome)"),
        (("video unavailable", "is unavailable", "has been removed", "no longer available", "404", "does not exist", "not found"),
         "vídeo indisponível ou apagado"),
        (("not available in your country", "geo restrict", "geo-restrict"), "vídeo bloqueado no Brasil"),
        (("unsupported url",), "link não aceito (site desconhecido)"),
        (("requested format is not available", "no video formats"), "não achei formato de vídeo para baixar"),
        (("members-only", "join this channel"), "vídeo só para membros"),
        (("live event will begin", "premieres in"), "vídeo ainda não foi ao ar"),
        (("timed out", "connection reset", "network is unreachable", "getaddrinfo", "temporary failure in name"),
         "falha de internet"),
    ]
    for chaves, msg in regras:
        if any(c in s for c in chaves):
            return msg
    linhas = [l for l in (saida or "").strip().splitlines() if "ERROR" in l] or (saida or "").strip().splitlines()
    return "erro: " + (linhas[-1][:200] if linhas else "desconhecido")


def fmt_tempo(seg):
    if seg is None:
        return "?"
    seg = int(round(float(seg)))
    h, r = divmod(seg, 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def duracao(arquivo):
    p = rodar([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", arquivo])
    try:
        return float(p.stdout.strip())
    except ValueError:
        return None


def tamanho_video(arquivo):
    p = rodar([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
               "-of", "csv=p=0:s=x", arquivo])
    try:
        w, h = p.stdout.strip().split("x")[:2]
        return int(w), int(h)
    except ValueError:
        return None, None


# ---------------------------------------------------------------- buscar

def cmd_buscar(a):
    if a.fonte != "youtube":
        sys.exit("Só a busca no YouTube funciona por aqui. Para Instagram/TikTok, ache o link e use 'baixar'.")
    t0 = time.time()
    p = rodar([YTDLP, f"ytsearch{a.n}:{a.texto}", "--flat-playlist", "-J", "--no-warnings"])
    if p.returncode != 0:
        sys.exit("Busca falhou: " + motivo_em_portugues(p.stderr))
    dados = json.loads(p.stdout)
    itens = []
    for e in dados.get("entries") or []:
        url = e.get("url") or ""
        if url and not url.startswith("http"):
            url = "https://www.youtube.com/watch?v=" + url
        itens.append({
            "titulo": e.get("title"),
            "canal": e.get("channel") or e.get("uploader"),
            "duracao": e.get("duration"),
            "visualizacoes": e.get("view_count"),
            "url": url,
        })
    if a.json:
        print(json.dumps(itens, ensure_ascii=False, indent=2))
        return
    print(f"{len(itens)} resultados para \"{a.texto}\" ({time.time() - t0:.1f} s)\n")
    for i, it in enumerate(itens, 1):
        tit = (it["titulo"] or "")[:70]
        can = (it["canal"] or "")[:28]
        print(f"{i:>2}. {tit}")
        print(f"    {can} | {fmt_tempo(it['duracao'])} | {it['url']}")


# ---------------------------------------------------------------- baixar

def detectar_corte_preto(arquivo, w, h, ini=0.0):
    """Devolve 'w:h:x:y' se houver faixa preta que valha cortar, senão None.
    Olha só até 6 s a partir de `ini`, 5 quadros por segundo (olhar o vídeo inteiro deixava tudo lento)."""
    p = rodar([FFMPEG, "-hide_banner", "-ss", str(ini), "-i", arquivo, "-t", "6",
               "-vf", "fps=5,cropdetect=24:2:0", "-an", "-f", "null", "-"], pesado=True)
    achados = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", p.stderr)
    if not achados or not w:
        return None
    cw, ch, cx, cy = map(int, collections.Counter(achados).most_common(1)[0][0])
    if cw < w * 0.3 or ch < h * 0.3:  # quase tudo preto (cena escura): não corta
        return None
    if (w - cw) < 8 and (h - ch) < 8:  # faixa desprezível
        return None
    cw -= cw % 2
    ch -= ch % 2
    return f"{cw}:{ch}:{cx}:{cy}"


def baixar(url, saida, de=None, ate=None, altura=1080, cookies_chrome=False, silencioso=False):
    """Baixa um trecho e entrega mp4 H.264 30 fps sem áudio. Devolve o dicionário da origem."""
    t0 = time.time()
    saida = os.path.abspath(saida)
    pasta = os.path.dirname(saida)
    os.makedirs(pasta, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=".broll-", dir=pasta)
    try:
        fmt = (f"bv*[height<={altura}][vcodec!=none]/b[height<={altura}]/bv*/b")
        cmd = [YTDLP, url, "--no-playlist", "-f", fmt,
               "-o", os.path.join(tmp, "bruto.%(ext)s"),
               "--write-info-json", "--ffmpeg-location", os.path.dirname(FFMPEG),
               "--sleep-requests", "0", "--no-warnings", "--no-progress",
               "--retries", "3", "--fragment-retries", "3"]
        # Trecho: no YouTube (vídeo longo) baixa só o trecho; nas redes de vídeo curto (Instagram, TikTok…)
        # baixa o vídeo inteiro e corta aqui com o ffmpeg — medido em 22/11: inteiro ~7–10 s + corte ~3 s,
        # contra 11–19 s do --download-sections.
        corte_local = None
        if de is not None or ate is not None:
            ini = float(de or 0)
            if re.search(r"youtube\.com|youtu\.be", url):
                fim = f"{float(ate)}" if ate is not None else "inf"
                cmd += ["--download-sections", f"*{ini}-{fim}", "--force-keyframes-at-cuts"]
            else:
                corte_local = (ini, float(ate) if ate is not None else None)
        if cookies_chrome:
            cmd += ["--cookies-from-browser", "chrome"]
        p = rodar(cmd, pesado=True)
        brutos = [f for f in os.listdir(tmp) if f.startswith("bruto.") and not f.endswith(".json")
                  and not f.endswith(".part")]
        if p.returncode != 0 or not brutos:
            raise Falha(motivo_em_portugues(p.stderr + "\n" + p.stdout))
        bruto = os.path.join(tmp, brutos[0])
        info = {}
        infos = [f for f in os.listdir(tmp) if f.endswith(".info.json")]
        if infos:
            with open(os.path.join(tmp, infos[0]), encoding="utf-8") as f:
                info = json.load(f)
        t_baixar = time.time() - t0

        w, h = tamanho_video(bruto)
        crop = detectar_corte_preto(bruto, w, h, corte_local[0] if corte_local else 0.0)
        filtros = []
        if crop:
            filtros.append(f"crop={crop}")
        # o lado menor nunca passa de `altura` (o Instagram às vezes só entrega 1440×2560: recodificar isso é lento)
        cw, ch = (int(crop.split(":")[0]), int(crop.split(":")[1])) if crop else (w, h)
        menor = min(cw, ch) if cw and ch else 0
        if menor > altura:
            k = altura / menor
            filtros.append(f"scale={int(cw * k) // 2 * 2}:{int(ch * k) // 2 * 2}")
        else:
            filtros.append("scale=trunc(iw/2)*2:trunc(ih/2)*2")
        filtros = [f for f in filtros if not f.startswith("fps")] + ["fps=30", "format=yuv420p"]
        tmp_out = os.path.join(tmp, "final.mp4")
        # o trecho vai antes do -i: o ffmpeg pula direto para lá em vez de decodificar desde o começo
        antes, depois = [], []
        if corte_local:
            antes = ["-ss", str(corte_local[0])]
            if corte_local[1] is not None:
                depois = ["-t", str(corte_local[1] - corte_local[0])]
        p = rodar([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *antes, "-i", bruto, *depois, "-an",
                   "-vf", ",".join(filtros), "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                   "-movflags", "+faststart", tmp_out], pesado=True)
        if p.returncode != 0:
            raise Falha("ffmpeg falhou ao recodificar: " + p.stderr.strip()[-300:])
        shutil.move(tmp_out, saida)
        wf, hf = tamanho_video(saida)

        autor = info.get("uploader") or info.get("channel") or info.get("creator")
        arroba = info.get("uploader_id") or info.get("channel_id")
        if arroba and not str(arroba).startswith("@") and not str(arroba).startswith("UC"):
            arroba = "@" + str(arroba)
        origem = {
            "url": url,
            "url_pagina": info.get("webpage_url") or url,
            "site": info.get("extractor_key"),
            "titulo": info.get("title") or info.get("description", "")[:120],
            "autor": autor,
            "arroba": arroba,
            "trecho": {"de": float(de) if de is not None else 0.0,
                       "ate": float(ate) if ate is not None else info.get("duration")},
            "duracao_original": info.get("duration"),
            "duracao_arquivo": round(duracao(saida) or 0, 3),
            "tamanho": f"{wf}x{hf}",
            "faixa_preta_cortada": crop,
            "data_download": datetime.datetime.now().isoformat(timespec="seconds"),
            "data_publicacao": info.get("upload_date"),
            "segundos_para_baixar": round(t_baixar, 1),
            "segundos_total": round(time.time() - t0, 1),
        }
        base = saida[:-4] if saida.lower().endswith(".mp4") else saida
        with open(base + ".origem.json", "w", encoding="utf-8") as f:
            json.dump(origem, f, ensure_ascii=False, indent=2)
        return origem
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def cmd_baixar(a):
    try:
        o = baixar(a.url, a.saida, a.de, a.ate, a.altura, a.cookies_chrome)
    except Falha as e:
        sys.exit(f"Não baixou: {e}")
    print(f"Pronto: {a.saida}")
    print(f"  {o['titulo']} — {o['autor']}")
    print(f"  {o['tamanho']}, {o['duracao_arquivo']} s, faixa preta cortada: {o['faixa_preta_cortada'] or 'não'}")
    print(f"  {o['segundos_total']} s no total")


# ---------------------------------------------------------------- lote

def cmd_lote(a):
    with open(a.arquivo, encoding="utf-8") as f:
        itens = json.load(f)
    t0 = time.time()
    ok, falhas = [], []

    def um(it):
        t = time.time()
        o = baixar(it["url"], it["saida"], it.get("de"), it.get("ate"), it.get("altura", a.altura),
                   a.cookies_chrome or it.get("cookies_chrome", False))
        return it, o, time.time() - t

    with ThreadPoolExecutor(max_workers=a.paralelo) as ex:
        futuros = {ex.submit(um, it): it for it in itens}
        for fu in as_completed(futuros):
            it = futuros[fu]
            nome = it.get("id") or os.path.basename(it["saida"])
            try:
                _, o, dt = fu.result()
                ok.append(nome)
                print(f"  ok     {nome}  ({dt:.1f} s)  {o['tamanho']}  {o['titulo'][:50] if o['titulo'] else ''}")
            except Exception as e:  # noqa: BLE001
                falhas.append((nome, str(e)))
                print(f"  falhou {nome}  — {e}")
    print(f"\nResumo: {len(ok)} certo(s), {len(falhas)} falha(s), {time.time() - t0:.1f} s no total.")
    for nome, motivo in falhas:
        print(f"  - {nome}: {motivo}")
    if falhas:
        sys.exit(1)


# ---------------------------------------------------------------- conferir

PIL_SCRIPT = r"""
import sys, json
from PIL import Image, ImageDraw, ImageFont
dados = json.loads(sys.argv[1])
ims = [Image.open(p).convert("RGB") for p in dados["quadros"]]
cols = dados["cols"]; w, h = ims[0].size; faixa = 28
linhas = (len(ims) + cols - 1) // cols
folha = Image.new("RGB", (cols * w, linhas * (h + faixa)), (20, 20, 20))
try:
    fonte = ImageFont.load_default(size=20)
except TypeError:
    fonte = ImageFont.load_default()
d = ImageDraw.Draw(folha)
for i, (im, rot) in enumerate(zip(ims, dados["rotulos"])):
    x = (i % cols) * w; y = (i // cols) * (h + faixa)
    folha.paste(im, (x, y))
    d.text((x + 8, y + h + 4), rot, fill=(255, 255, 255), font=fonte)
folha.save(dados["saida"], quality=88)
"""


def cortes_de_cena(arquivo):
    p = rodar([FFMPEG, "-hide_banner", "-loglevel", "error", "-i", arquivo, "-an",
               "-vf", "fps=30,scale=96:72,format=gray", "-f", "rawvideo", "-"], pesado=True, texto=False)
    tam = 96 * 72
    dados = p.stdout
    n = len(dados) // tam
    cortes = []
    ant = None
    for i in range(n):
        q = dados[i * tam:(i + 1) * tam]
        if ant is not None:
            dif = sum(abs(x - y) for x, y in zip(q, ant)) / tam
            if dif > LIMIAR_CORTE:
                cortes.append((i, round(dif, 1)))
        ant = q
    return cortes, n


def cmd_conferir(a):
    arq = os.path.abspath(a.arquivo)
    dur = duracao(arq)
    if not dur:
        sys.exit("Não consegui ler o vídeo.")
    nq = max(6, min(12, a.quadros))
    cols = 3 if nq <= 9 else 4
    base = arq[:-4] if arq.lower().endswith(".mp4") else arq
    folha = base + ".folha.jpg"
    tmp = tempfile.mkdtemp(prefix=".folha-")
    try:
        quadros, rotulos = [], []
        for i in range(nq):
            t = dur * (i + 0.5) / nq
            qp = os.path.join(tmp, f"q{i:02d}.png")
            rodar([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", arq,
                   "-frames:v", "1", "-vf", "scale=360:-2", qp], pesado=True)
            if os.path.exists(qp):
                quadros.append(qp)
                rotulos.append(f"{t:.2f} s  (quadro {int(t * 30)})")
        com_texto = False
        if os.path.exists(PY_PIL):
            p = rodar([PY_PIL, "-P", "-c", PIL_SCRIPT,
                       json.dumps({"quadros": quadros, "rotulos": rotulos, "cols": cols, "saida": folha})])
            com_texto = p.returncode == 0
        if not com_texto:
            linhas = (len(quadros) + cols - 1) // cols
            rodar([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", os.path.join(tmp, "q%02d.png"),
                   "-vf", f"tile={cols}x{linhas}", "-frames:v", "1", folha], pesado=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"Folha de quadros: {folha}" + ("" if com_texto else " (sem o tempo escrito)"))
    print("  " + " | ".join(rotulos))

    cortes, total = cortes_de_cena(arq)
    print(f"\nDuração {dur:.2f} s, {total} quadros a 30 fps.")
    if not cortes:
        print("Nenhum corte de cena: o trecho é uma tomada só.")
        inicio = 0
    else:
        print("Cortes de cena (quadro em que a cena nova começa):")
        for q, dif in cortes:
            print(f"  quadro {q}  ({q / 30:.2f} s)  diferença {dif}")
        perto = [q for q, _ in cortes if q <= a.perto * 30]
        inicio = (max(perto) + 1) if perto else 0
    if inicio:
        print(f"\nSugestão: inicio = {inicio} quadros ({inicio / 30:.2f} s), depois do corte perto do começo.")
    else:
        print("\nSugestão: inicio = 0 (sem corte perto do começo).")
    if a.json:
        print(json.dumps({"folha": folha, "duracao": dur, "cortes": [q for q, _ in cortes],
                          "inicio": inicio}, ensure_ascii=False))


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description="Buscar e baixar B-rolls rápido.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("buscar", help="busca vídeos (YouTube) sem baixar")
    b.add_argument("texto")
    b.add_argument("--n", type=int, default=10)
    b.add_argument("--fonte", default="youtube")
    b.add_argument("--json", action="store_true")
    b.set_defaults(f=cmd_buscar)

    d = sub.add_parser("baixar", help="baixa um trecho sem áudio, sem faixa preta")
    d.add_argument("url")
    d.add_argument("--saida", required=True)
    d.add_argument("--de", type=float)
    d.add_argument("--ate", type=float)
    d.add_argument("--altura", type=int, default=1080)
    d.add_argument("--cookies-chrome", action="store_true",
                   help="usa o login do Chrome (só quando o Instagram pedir login)")
    d.set_defaults(f=cmd_baixar)

    l = sub.add_parser("lote", help="baixa vários em paralelo a partir de um JSON")
    l.add_argument("arquivo")
    l.add_argument("--paralelo", type=int, default=4)
    l.add_argument("--altura", type=int, default=1080)
    l.add_argument("--cookies-chrome", action="store_true")
    l.set_defaults(f=cmd_lote)

    c = sub.add_parser("conferir", help="folha de quadros e cortes de cena")
    c.add_argument("arquivo")
    c.add_argument("--quadros", type=int, default=9)
    c.add_argument("--perto", type=float, default=2.0, help="segundos do começo onde um corte conta")
    c.add_argument("--json", action="store_true")
    c.set_defaults(f=cmd_conferir)

    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
