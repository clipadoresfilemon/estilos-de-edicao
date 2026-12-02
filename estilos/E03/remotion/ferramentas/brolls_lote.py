#!/usr/bin/env python3
"""B-roll do E03 num script só: momentos do desenho → busca → folhas com todos os candidatos → escolha → lote.

  ../../../py ferramentas/brolls_lote.py candidatos VideoN     # lê videos/VideoN_trabalho/brolls/momentos.json
  ../../../py ferramentas/brolls_lote.py baixar VideoN         # lê videos/VideoN_trabalho/brolls/escolha.json

momentos.json (sai do rascunho.py; quem escreve as buscas é o editor, 2 buscas por momento):
  [{"id": "b1", "fala": "...", "dur": 4.1, "cheio": false, "busca": ["wolf of wall street money", "..."]}, ...]
candidatos: busca no YouTube (todas em paralelo), baixa uma prévia leve de cada candidato (240p, até 2 min, em
  paralelo) e monta folhas de quadros: videos/VideoN_trabalho/brolls/folhas/pagina_N.jpg, 4 momentos por página, uma
  linha por candidato (c1, c2…) com 8 quadros e o segundo de cada um. Grava candidatos.json.
escolha.json (o editor escreve depois de olhar TODAS as páginas):
  [{"id": "b1", "c": 2, "de": 1.5, "ate": 7.5, "foco": "70% 40%"}, ...]   (foco só no B-roll cheio deitado)
  Em vez de "c", pode vir "url" (um link de qualquer rede que o yt-dlp aceite: Instagram, TikTok, X, Pinterest…).
baixar: baixa os trechos em 1080p num lote paralelo (6 por vez) para public/VideoN/brolls/<id>.mp4 (sem áudio,
  30 fps, faixa preta cortada), confere de novo a faixa preta (cropdetect) e corta o que sobrou, confere corte de
  cena no começo e avisa clipe deitado no B-roll cheio sem foco e clipe com menos de 720 px de largura.
Usa a ferramenta comum do pacote: <raiz>/ferramentas/brolls/brolls.py (buscar, baixar, conferir).

Vídeo longo (dezenas de B-rolls; PROCESSO "Vídeo longo"): o rascunho.py põe um "lote" em cada momento (1 a cada 5 min).
  ../../../py ferramentas/brolls_lote.py candidatos VideoN --lote 2   # só os momentos do lote 2
  ../../../py ferramentas/brolls_lote.py baixar VideoN --lote 2 [--paralelo 4]
Cada lote trabalha na sua pasta, videos/VideoN_trabalho/brolls/lote_N/ (candidatos.json, folhas/, escolha.json,
lote.json), então dois subagentes podem cuidar de lotes diferentes ao mesmo tempo sem pisar um no outro.
Nunca o mesmo clipe duas vezes: um link já oferecido para outro momento (deste lote ou de outro) não volta como
candidato, e o baixar recusa um trecho que se sobrepõe a um clipe já baixado ou escolhido em outro lote (mesmo link).
As prévias (240p) são apagadas depois das folhas (num vídeo longo passariam de 1 GB; as folhas já têm os quadros);
--manter-previas guarda.
"""
import json, os, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comum as C  # noqa: E402

BROLLS = os.path.join(C.RAIZ, "ferramentas", "brolls")
sys.path.insert(0, BROLLS)
import brolls as BR  # noqa: E402

N_CAND = 3
QUADROS = 8


def args_extra(argv):
    """--lote N, --paralelo K, --manter-previas"""
    lote = int(argv[argv.index("--lote") + 1]) if "--lote" in argv else None
    paralelo = int(argv[argv.index("--paralelo") + 1]) if "--paralelo" in argv else 6
    return lote, paralelo, "--manter-previas" in argv


def pasta_do_lote(v, lote):
    base = os.path.join(C.trabalho(v), "brolls")
    p = base if lote is None else os.path.join(base, f"lote_{lote}")
    os.makedirs(p, exist_ok=True)
    return base, p


def outros_lotes(v, lote):
    """pastas de trabalho dos outros lotes (e a pasta geral, se este é um lote)"""
    base = os.path.join(C.trabalho(v), "brolls")
    pastas = [os.path.join(base, d) for d in sorted(os.listdir(base)) if d.startswith("lote_")] if os.path.isdir(base) else []
    pastas.append(base)
    atual = base if lote is None else os.path.join(base, f"lote_{lote}")
    return [p for p in pastas if os.path.abspath(p) != os.path.abspath(atual)]


def links_ja_usados(v, lote):
    """links oferecidos ou baixados fora deste lote (para não repetir clipe entre lotes)"""
    usados = set()
    for p in outros_lotes(v, lote):
        for m in C.ler_json(os.path.join(p, "candidatos.json"), {}).values():
            usados.update(c["url"] for c in m if c.get("url"))
        for it in C.ler_json(os.path.join(p, "lote.json"), []):
            usados.add(it["url"])
    return usados


def trechos_ja_usados(v, lote, ids_deste):
    """(id, link, de, ate) de todo clipe já baixado (origem.json) ou escolhido em outro lote"""
    out = []
    for p in outros_lotes(v, lote):
        for it in C.ler_json(os.path.join(p, "lote.json"), []):
            if it["id"] not in ids_deste:
                out.append((it["id"], it["url"], it.get("de") or 0, it.get("ate")))
    pasta = os.path.join(C.PUBLIC, v, "brolls")
    if os.path.isdir(pasta):
        for f in os.listdir(pasta):
            if f.endswith(".origem.json") and f[:-12] not in ids_deste:
                o = C.ler_json(os.path.join(pasta, f), {})
                tr = o.get("trecho") or {}
                out.append((f[:-12], o.get("url"), tr.get("de") or 0, tr.get("ate")))
    return out


def sobrepoe(a0, a1, b0, b1):
    a1 = float("inf") if a1 is None else a1
    b1 = float("inf") if b1 is None else b1
    return a0 < b1 and b0 < a1


def buscar(texto, n):
    p = BR.rodar([BR.YTDLP, f"ytsearch{n}:{texto}", "--flat-playlist", "-J", "--no-warnings"])
    if p.returncode != 0:
        return []
    out = []
    for e in json.loads(p.stdout).get("entries") or []:
        url = e.get("url") or ""
        if url and not url.startswith("http"):
            url = "https://www.youtube.com/watch?v=" + url
        out.append({"url": url, "titulo": e.get("title"), "duracao": e.get("duration")})
    return out


def quadros(arq, pasta, rot):
    dur = BR.duracao(arq) or 1
    ts = [round(dur * (k + 0.5) / QUADROS, 1) for k in range(QUADROS)]
    fs = []
    for k, t in enumerate(ts):
        f = os.path.join(pasta, f"{rot}_{k}.jpg")
        subprocess.run(BR.NICE + [BR.FFMPEG, "-v", "error", "-y", "-ss", str(t), "-i", arq, "-frames:v", "1",
                                  "-vf", "scale=-2:120", f], check=False)
        fs.append((f, t))
    return fs


def cmd_candidatos(v, lote=None, manter_previas=False):
    geral, base = pasta_do_lote(v, lote)
    momentos = C.ler_json(os.path.join(geral, "momentos.json"))
    if lote is not None:
        momentos = [m for m in momentos if m.get("lote", 1) == lote]
        if not momentos:
            sys.exit(f"PAROU: nenhum momento no lote {lote} (o rascunho.py põe o lote em cada momento)")
    sem = [m["id"] for m in momentos if not m.get("busca")]
    if sem:
        sys.exit(f"PAROU: escreva as buscas (2 por momento) em momentos.json antes: faltam {sem}")
    prev = os.path.join(base, "previas")
    os.makedirs(prev, exist_ok=True)
    t0 = time.time()
    # 1) buscas, todas em paralelo
    tarefas = [(m["id"], q) for m in momentos for q in m["busca"]]
    usados = links_ja_usados(v, lote)
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda t: (t[0], buscar(t[1], 6 if usados or len(momentos) > 12 else 4)), tarefas))
    cand = {m["id"]: [] for m in momentos}
    for mid, lista in res:  # intercala as buscas do mesmo momento, sem repetir, até N_CAND (vídeo ≤ 20 min)
        for it in lista:
            if len(cand[mid]) >= N_CAND + 1:
                break
            # nunca o mesmo clipe para dois momentos: link já oferecido em outro momento ou lote fica de fora
            if it["url"] and it["url"] not in usados and (it["duracao"] or 0) <= 1200:
                cand[mid].append(it)
                usados.add(it["url"])
    for mid in cand:
        cand[mid] = cand[mid][:N_CAND]
    print(f"buscas: {len(tarefas)} em {time.time() - t0:.0f} s", flush=True)
    # 2) prévias leves, em paralelo
    itens = [(mid, k + 1, c) for mid, l in cand.items() for k, c in enumerate(l)]

    def previa(t):
        mid, k, c = t
        saida = os.path.join(prev, f"{mid}_c{k}.mp4")
        if not os.path.exists(saida):
            dur = c.get("duracao") or 0
            try:
                BR.baixar(c["url"], saida, None if dur <= 180 else 0, None if dur <= 180 else 120, altura=240,
                          silencioso=True)
            except Exception as e:  # noqa: BLE001
                return mid, k, None, str(e)[:80]
        return mid, k, saida, ""

    t1 = time.time()
    with ThreadPoolExecutor(8) as ex:
        prevs = list(ex.map(previa, itens))
    print(f"prévias: {len(itens)} em {time.time() - t1:.0f} s", flush=True)
    # 3) folhas: 4 momentos por página
    from PIL import Image, ImageDraw, ImageFont
    try:
        fonte = ImageFont.load_default(size=18)
    except TypeError:
        fonte = ImageFont.load_default()
    qd = os.path.join(base, "folhas", "q")
    os.makedirs(qd, exist_ok=True)
    blocos = []
    for m in momentos:
        linhas = []
        for (mid, k, arq, erro) in prevs:
            if mid != m["id"]:
                continue
            c = cand[mid][k - 1]
            c["previa"] = arq
            c["erro"] = erro
            fs = quadros(arq, qd, f"{mid}_c{k}") if arq else []
            linhas.append((k, c, fs))
        blocos.append((m, linhas))
    W = 1800
    paginas = []
    for p in range(0, len(blocos), 4):
        partes = []
        for m, linhas in blocos[p:p + 4]:
            cab = Image.new("RGB", (W, 34), (180, 20, 20))
            ImageDraw.Draw(cab).text((8, 7), f"{m['id']}  ({m.get('dur', 0):.1f} s{' · CHEIO' if m.get('cheio') else ''}) — {m.get('fala', '')[:120]}",
                                     fill="white", font=fonte)
            partes.append(cab)
            for k, c, fs in linhas:
                lin = Image.new("RGB", (W, 150), (25, 25, 25))
                d = ImageDraw.Draw(lin)
                d.text((6, 4), f"c{k}", fill=(255, 220, 0), font=fonte)
                d.text((6, 28), f"{(c.get('titulo') or '')[:22]}", fill="white", font=fonte)
                d.text((6, 50), f"{int(c.get('duracao') or 0)} s", fill="white", font=fonte)
                x = 230
                for f, t in fs:
                    if not os.path.exists(f):
                        continue
                    im = Image.open(f)
                    im = im.resize((min(int(im.width * 120 / im.height), 196), 120))
                    lin.paste(im, (x, 4))
                    d.text((x + 4, 126), f"{t:.0f}s", fill="white", font=fonte)
                    x += im.width + 4
                    if x > W - 196:
                        break
                if c.get("erro"):
                    d.text((240, 60), "não baixou: " + c["erro"], fill=(255, 80, 80), font=fonte)
                partes.append(lin)
        img = Image.new("RGB", (W, sum(i.height for i in partes)), "white")
        y = 0
        for i in partes:
            img.paste(i, (0, y))
            y += i.height
        nome = os.path.join(base, "folhas", f"pagina_{p // 4 + 1}.jpg")
        img.save(nome, quality=80)
        paginas.append(nome)
    json.dump(cand, open(os.path.join(base, "candidatos.json"), "w"), ensure_ascii=False, indent=1)
    if not manter_previas:  # as folhas já têm os quadros; as prévias só ocupam disco
        shutil.rmtree(prev, ignore_errors=True)
    print(f"total {time.time() - t0:.0f} s · páginas:\n" + "\n".join(paginas))


def tirar_faixa_preta(destino, ids):
    """2ª conferência da faixa preta (cropdetect no clipe entregue): se sobrou faixa, corta e substitui."""
    for i in ids:
        f = os.path.join(destino, f"{i}.mp4")
        if not os.path.exists(f):
            continue
        w, h = BR.tamanho_video(f)
        crop = BR.detectar_corte_preto(f, w, h)
        if not crop:
            continue
        tmp = f[:-4] + ".sem-faixa.mp4"
        p = subprocess.run(C.NICE + [C.ferramenta("ffmpeg"), "-v", "error", "-y", "-i", f, "-an", "-vf",
                                     f"crop={crop},scale=trunc(iw/2)*2:trunc(ih/2)*2,fps=30,format=yuv420p", "-c:v", "libx264",
                                     "-crf", "18", "-preset", "medium", "-movflags", "+faststart", tmp])
        if p.returncode == 0:
            shutil.move(tmp, f)
            print(f"{i}: faixa preta cortada ({crop})")


def cmd_baixar(v, lote=None, paralelo=6):
    geral, base = pasta_do_lote(v, lote)
    cand = C.ler_json(os.path.join(base, "candidatos.json"), {})
    escolha = C.ler_json(os.path.join(base, "escolha.json"))
    momentos = {m["id"]: m for m in C.ler_json(os.path.join(geral, "momentos.json"), [])}
    destino = os.path.join(C.PUBLIC, v, "brolls")
    os.makedirs(destino, exist_ok=True)
    ids = [e["id"] for e in escolha]
    if len(ids) != len(set(ids)):
        sys.exit(f"PAROU: id repetido no escolha.json: {sorted({i for i in ids if ids.count(i) > 1})}")
    lista = []
    for e in escolha:
        url = e.get("url") or cand[e["id"]][e["c"] - 1]["url"]
        lista.append({"id": e["id"], "url": url, "de": e.get("de"), "ate": e.get("ate"),
                      "saida": os.path.join(destino, f"{e['id']}.mp4")})
    # nunca o mesmo clipe duas vezes: mesmo link com trecho sobreposto (neste lote, em outro lote ou já baixado)
    repetidos, avisos_link = [], []
    ja = trechos_ja_usados(v, lote, set(ids))
    for k, it in enumerate(lista):
        outros = ja + [(o["id"], o["url"], o.get("de") or 0, o.get("ate")) for o in lista[:k]]
        for oid, ourl, o0, o1 in outros:
            if ourl != it["url"]:
                continue
            if sobrepoe(it.get("de") or 0, it.get("ate"), o0, o1):
                repetidos.append(f"{it['id']} repete o trecho de {oid} ({it['url']})")
            else:
                avisos_link.append(f"{it['id']} usa outro trecho do mesmo vídeo que {oid} (confira que não parece repetido)")
    if repetidos:
        sys.exit("PAROU: clipe repetido (escolha outro candidato ou outro trecho):\n  " + "\n  ".join(repetidos))
    for a in avisos_link:
        print("aviso:", a)
    arq = os.path.join(base, "lote.json")
    json.dump(lista, open(arq, "w"), ensure_ascii=False, indent=1)
    t0 = time.time()
    subprocess.run([sys.executable, os.path.join(BROLLS, "brolls.py"), "lote", arq, "--paralelo", str(paralelo)])
    tirar_faixa_preta(destino, [e["id"] for e in escolha])
    print(f"lote: {time.time() - t0:.0f} s")
    avisos = []
    for e in escolha:
        f = os.path.join(destino, f"{e['id']}.mp4")
        if not os.path.exists(f):
            avisos.append(f"{e['id']}: NÃO BAIXOU")
            continue
        w, h = BR.tamanho_video(f)
        cortes, _ = BR.cortes_de_cena(f)
        perto = [round(i / 30, 2) for i, _ in cortes if i / 30 < (momentos.get(e["id"], {}).get("dur", 2) + 0.3)]
        if perto:
            avisos.append(f"{e['id']}: corte de cena em {perto[:4]} s (dentro do trecho usado: ajuste 'ini')")
        if momentos.get(e["id"], {}).get("cheio") and w > h and not e.get("foco"):
            avisos.append(f"{e['id']}: DEITADO ({w}×{h}) no B-roll cheio sem foco: em pé mostra só {100 * h * 9 / 16 / w:.0f} % da largura")
        if w < 720:
            avisos.append(f"{e['id']}: baixa resolução ({w}×{h})")
    print("\n".join(avisos) if avisos else "sem avisos")


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("candidatos", "baixar"):
        sys.exit(__doc__)
    v_ = C.validar_video(sys.argv[2])
    lote_, paralelo_, manter_ = args_extra(sys.argv[3:])
    if sys.argv[1] == "candidatos":
        cmd_candidatos(v_, lote_, manter_)
    else:
        cmd_baixar(v_, lote_, paralelo_)
