#!/usr/bin/env python3
"""Trava local das etapas do E03: o render só sai com todas as etapas marcadas, na ordem de etapas/ORDEM.json.

  ../../../py ferramentas/etapas.py conferir VideoN                 # mostra onde parou; sai com erro se faltar etapa
  ../../../py ferramentas/etapas.py marcar VideoN <etapa> [--obs "texto"]

Estado de cada vídeo em etapas/VideoN.json. `marcar` recusa etapa fora de ordem e o que dá para conferir sozinho:
  transcricao — src/VideoN/transcricao.json corrigido (o campo "fonte" não diz mais "AINDA POR CORRIGIR");
  edicao      — desenho.json com a linha do tempo (mais de 1 plano, começa em tela dividida, termina em B-roll cheio), headline
                e nenhum B-roll usado em dois planos;
  brolls      — todo B-roll do desenho existe em public/VideoN/brolls (vídeo, ou imagem de apoio .png/.jpg), o vídeo é longo
                o bastante para o trecho usado e nenhum clipe repete o trecho de outro (mesmo link, trechos sobrepostos);
Nenhuma etapa confere contagem fixa (de janelas, manchetes, borrões ou B-rolls): vale de 30 s a 30 min.
  rosto       — enquadramento.json; se houver rosto_cor.mp4 (cor por recorte, opcional), o mesmo número de quadros do bruto;
  legenda     — nenhuma palavra da transcrição com tempo invertido ou fora do vídeo;
  sons        — public/sons só com os sons do ENVIADOS.txt; trilha.json (ou --obs "sem trilha").
"""
import json, os, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comum as C  # noqa: E402

ORDEM = C.ler_json(os.path.join(C.REMOTION, "etapas", "ORDEM.json"))


def quadros(arq):
    o = subprocess.run([C.ferramenta("ffprobe"), "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                        "stream=nb_read_packets", "-of", "csv=p=0", arq], capture_output=True, text=True).stdout.strip()
    return int(o or 0)


def duracao(arq):
    o = subprocess.run([C.ferramenta("ffprobe"), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", arq],
                       capture_output=True, text=True).stdout.strip()
    return float(o or 0)


def usos_de_broll(des):
    usos = []
    for s in des["segs"]:
        if s.get("broll"):
            vel = s.get("velocidade") or 1
            usos.append((s["broll"], s.get("ini", 0), (s["ate"] - s["de"]) * vel, s["tipo"], s.get("foco")))
        for i, p in enumerate(s.get("planos", [])):
            fim = s["planos"][i + 1]["de"] if i + 1 < len(s["planos"]) else s["ate"]
            usos.append((p["broll"], p.get("ini", 0), fim - p["de"], "E", None))
    return usos


def checar(v, etapa, obs):
    p = []
    pasta = os.path.join(C.SRC, v)
    if etapa == "transcricao":
        t = C.ler_json(os.path.join(pasta, "transcricao.json"), {})
        if not t.get("palavras"):
            p.append("transcricao.json sem palavras")
        elif "POR CORRIGIR" in t.get("fonte", ""):
            p.append("corrija o texto inteiro e troque o campo \"fonte\" para \"corrigido\"")
    if etapa == "edicao":
        d = C.ler_json(os.path.join(pasta, "desenho.json"), {})
        segs = d.get("segs", [])
        if len(segs) < 2:
            p.append("desenho.json ainda é o provisório (rode o rascunho.py)")
        else:
            if segs[0]["tipo"] != "C":
                p.append("o vídeo tem de começar em tela dividida (plano 1 = C)")
            if segs[-1]["tipo"] != "D":
                p.append("o vídeo tem de terminar em B-roll cheio (último plano = D)")
            if any(abs(a["ate"] - b["de"]) > 0.002 for a, b in zip(segs, segs[1:])):
                p.append("há buraco ou sobreposição entre planos")
        if not d.get("headline", "").strip():
            p.append("falta a headline do hook (desenho.json, \"headline\")")
        nomes = [u[0] for u in usos_de_broll(d)] if segs else []
        rep = sorted({n for n in nomes if nomes.count(n) > 1})
        if rep:
            p.append(f"B-roll usado em mais de um plano (nunca repetir clipe): {rep}")
    if etapa == "brolls":
        d = C.ler_json(os.path.join(pasta, "desenho.json"))
        pasta_b = os.path.join(C.PUBLIC, v, "brolls")
        for nome, ini, dur, tipo, foco in usos_de_broll(d):
            f = os.path.join(pasta_b, f"{nome}.mp4")
            if not os.path.exists(f):
                if not any(os.path.exists(os.path.join(pasta_b, f"{nome}.{e}")) for e in ("png", "jpg")):
                    p.append(f"{nome}: não existe")
                continue
            dc = duracao(f)
            if ini + dur > dc - 0.05:
                p.append(f"{nome}: usa até {ini + dur:.2f} s e o clipe tem {dc:.2f} s (quadro preto)")
        origens = []
        for f in sorted(os.listdir(pasta_b)) if os.path.isdir(pasta_b) else []:
            if f.endswith(".origem.json"):
                o = C.ler_json(os.path.join(pasta_b, f), {})
                tr = o.get("trecho") or {}
                origens.append((f[:-12], o.get("url_pagina") or o.get("url"), tr.get("de") or 0, tr.get("ate") or float("inf")))
        for i, (a, ua, a0, a1) in enumerate(origens):
            for b, ub, b0, b1 in origens[i + 1:]:
                if ua and ua == ub and a0 < b1 and b0 < a1:
                    p.append(f"{a} e {b} são o mesmo trecho do mesmo vídeo (nunca repetir clipe)")
    if etapa == "rosto":
        if not os.path.exists(os.path.join(pasta, "enquadramento.json")):
            p.append("falta enquadramento.json (ferramentas/enquadramento.py)")
        cor = os.path.join(C.PUBLIC, v, "rosto_cor.mp4")
        if os.path.exists(cor):
            qb, qc = quadros(os.path.join(C.PUBLIC, v, "bruto.mp4")), quadros(cor)
            if qb != qc:
                p.append(f"rosto_cor.mp4 tem {qc} quadros e o bruto {qb}")
    if etapa == "legenda":
        d = C.ler_json(os.path.join(pasta, "desenho.json"))
        for w in C.ler_json(os.path.join(pasta, "transcricao.json"))["palavras"]:
            if w["e"] < w["s"] or w["s"] > d["dur"] + 0.5:
                p.append(f"palavra com tempo errado: {w}")
                break
    if etapa == "sons":
        ev = os.path.join(C.PUBLIC, "sons", "ENVIADOS.txt")
        enviados = {l.split()[0] for l in open(ev) if l.strip() and not l.startswith("#")} if os.path.exists(ev) else set()
        fora = [f for f in os.listdir(os.path.join(C.PUBLIC, "sons")) if f not in enviados and f != "ENVIADOS.txt" and not f.endswith(".md") and not f.startswith(".")]
        if fora:
            p.append(f"sons fora do ENVIADOS.txt: {fora}")
        if not os.path.exists(os.path.join(pasta, "trilha.json")) and "sem trilha" not in (obs or "").lower():
            p.append("falta a trilha (ferramentas/trilha.py) — sem música, marque com --obs \"sem trilha\"")
    return p


def carregar(v):
    f = os.path.join(C.REMOTION, "etapas", f"{v}.json")
    return C.ler_json(f, {}), f


def conferir(v):
    st, _ = carregar(v)
    faltam = [e for e in ORDEM if not st.get(e, {}).get("feito")]
    for e in ORDEM:
        s = st.get(e, {})
        print(("✔ " if s.get("feito") else "· ") + e + (f"  ({s.get('quando')})" if s.get("feito") else ""))
    if faltam:
        print(f"FALTA: {', '.join(faltam)} — próxima etapa: {faltam[0]}")
        sys.exit(1)
    print("todas as etapas feitas: pode renderizar")


def marcar(v, etapa, obs):
    if etapa not in ORDEM:
        sys.exit(f"etapa desconhecida: {etapa}. Ordem: {', '.join(ORDEM)}")
    st, f = carregar(v)
    antes = [e for e in ORDEM[: ORDEM.index(etapa)] if not st.get(e, {}).get("feito")]
    if antes:
        sys.exit(f"TRAVA: '{etapa}' não pode ser marcada antes de {', '.join(antes)}.")
    prob = checar(v, etapa, obs)
    if prob:
        sys.exit("TRAVA: " + " · ".join(prob))
    st[etapa] = {"feito": True, "quando": time.strftime("%Y-%m-%d %H:%M"), **({"obs": obs} if obs else {})}
    C.gravar_json(f, st)
    print(f"ok: {v} · {etapa}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("conferir", "marcar"):
        sys.exit(__doc__)
    v = C.validar_video(a[1])
    if a[0] == "conferir":
        conferir(v)
    else:
        if len(a) < 3:
            sys.exit(__doc__)
        marcar(v, a[2], a[a.index("--obs") + 1] if "--obs" in a else None)
