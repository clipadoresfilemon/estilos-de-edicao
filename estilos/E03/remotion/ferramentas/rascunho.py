#!/usr/bin/env python3
"""Rascunho automático do desenho do E03: da fala (palavras + pausas) aos planos, B-rolls e janela.

  ../../../py ferramentas/rascunho.py VideoN            # primeiro rascunho (depois da transcrição corrigida)
  ../../../py ferramentas/rascunho.py VideoN --emendas  # encaixa os cortes nas emendas do bruto (enquadramento.json)

Lê src/VideoN/transcricao.json e videos/VideoN_trabalho/{pausas,info}.json (do preparar.py).
Grava src/VideoN/desenho.json (o que o VideoN.tsx lê; mantém headline e topo_cabelo_fator se já existirem),
videos/VideoN_trabalho/EDICAO-VideoN.md (a tabela para ler) e videos/VideoN_trabalho/brolls/momentos.json (um momento
por B-roll, com a fala e a duração; quem escreve as buscas é o editor).
Regras (PROCESSO.md §2): planos 1 e 2 em tela dividida (hook ~4 s + ~2,5 s, borrão e câmera de filme na saída);
rosto aberto/fechado alternando a cada ~2 s; dividida e B-roll cheio em ciclo (B A C A B D B A C: rosto ~60 %,
dividida ~28 %, cheio ~9 %); 1 janela TV de ~3 s (4 planos) no meio; flash na 1ª dividida depois do hook; termina em
B-roll cheio com borrão. Os cortes caem antes de uma palavra, de preferência em ponto, vírgula ou pausa.
A manchete (tipo M) não sai daqui: o editor troca um plano B por M quando a fala cita um fato (PROCESSO §2).

Vídeo longo (acima de 2 min, até 30 min; PROCESSO "Vídeo longo"): os primeiros ~20 s seguem o ritmo do hook acima; depois
o ciclo assenta (rosto ~2,6 s, dividida ~4 s, cheio ~2 s: rosto ~65 %, dividida ~25 %, cheio ~6 %), a janela TV entra
1 vez a cada ~2,5 min, o borrão cai em troca de assunto (fim de frase seguido de pausa ≥ 0,6 s, no máximo 1 a cada
~45 s, mais a entrada de cada janela), o flash 1 vez a cada ~5 min, e cada momento de B-roll recebe o "lote" do trecho
(1 lote a cada 5 min) para os subagentes de B-roll dividirem o trabalho. Os B-rolls são marcados onde o ritmo pede:
o editor tira os que a fala não sustenta (C/D → A/B) e nenhum clipe se repete.
"""
import bisect, json, math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comum as C  # noqa: E402

CICLO = ["B", "A", "C", "A", "B", "D", "B", "A", "C"]
ALVO = {"A": 1.8, "B": 1.8, "C": 2.4, "D": 1.6, "E": 3.0}
LIM = {"A": (1.0, 3.2), "B": (1.0, 3.2), "C": (1.6, 4.0), "D": (1.2, 2.2), "E": (2.6, 3.6)}
# vídeo longo, depois do hook: o vídeo assenta no rosto, com a dividida mais longa (1 a 2 B-rolls por bloco)
CICLO_LONGO = ["B", "A", "C", "A", "B", "D", "A", "B", "C", "A", "B"]
ALVO_LONGO = {"A": 2.6, "B": 2.6, "C": 4.0, "D": 2.0, "E": 3.6}
LIM_LONGO = {"A": (1.5, 4.0), "B": (1.5, 4.0), "C": (2.4, 6.0), "D": (1.4, 2.6), "E": (3.0, 5.0)}
HOOK_LONGO_S = 20.0      # até aqui o vídeo longo usa o ritmo do curto
JANELA_CADA_S = 150.0    # janela TV: 1 a cada ~2,5 min (a 1ª perto de 1 min 30 s)
BORRAO_MIN_S = 45.0      # borrão de troca de assunto: no máximo 1 a cada ~45 s
FLASH_CADA_S = 300.0     # flash: 1 a cada ~5 min
VOZ_ALVO = -22.7  # LUFS da voz com que os volumes dos efeitos foram calibrados


def candidatos(pal, pausas, dur):
    c = []
    inicios = [p[0] for p in pausas]  # pausas em ordem: busca binária em vez de varrer todas a cada palavra
    for i in range(len(pal) - 1):
        a, b = pal[i], pal[i + 1]
        gap = b["s"] - a["e"]
        nota = 3 if a["w"][-1:] in ".?!" else 2 if a["w"][-1:] in ",;:" else 0
        k = bisect.bisect_right(inicios, b["s"]) - 1
        if k >= 0 and pausas[k][0] <= b["s"] <= pausas[k][1] + 0.05:
            nota += 1
        if gap >= 0.15:
            nota += 1
        # toda troca de palavra entra (nota 0 = só se não houver pontuação nem pausa por perto): texto sem pontuação
        # não pode virar um plano de minutos
        c.append({"t": round(max(a["e"], b["s"] - 0.04), 3), "nota": nota, "fim_frase": a["w"][-1:] in ".?!", "gap": gap})
    return c


def escolher(cands, ts, t, tipo, ate_max, alvo=ALVO, lim=LIM):
    lo, hi = lim[tipo]

    def faixa(a, b):
        return cands[bisect.bisect_left(ts, a): bisect.bisect_right(ts, b)]

    ok = faixa(t + lo, min(t + hi, ate_max))
    if not ok:  # sem corte na faixa: alarga até 1,5 s de cada lado antes de desistir
        ok = faixa(t + max(0.8, lo - 1.5), min(t + hi + 1.5, ate_max))
    if not ok:
        return None
    return min(ok, key=lambda c: abs(c["t"] - (t + alvo[tipo])) - 0.25 * c["nota"])


def fala(pal, de, ate):
    """texto falado entre de e ate (busca binária: num vídeo de 30 min são milhares de palavras e de planos)"""
    inicios = [w["s"] for w in pal] if fala.cache_id != id(pal) else fala.cache
    fala.cache_id, fala.cache = id(pal), inicios
    a, b = bisect.bisect_left(inicios, de - 0.01), bisect.bisect_left(inicios, ate)
    return " ".join(w["w"] for w in pal[a:b])


fala.cache_id, fala.cache = None, []


def rascunho(v):
    pal = C.ler_json(os.path.join(C.SRC, v, "transcricao.json"))["palavras"]
    pm = C.ler_json(os.path.join(C.trabalho(v), "pausas.json"))
    info = C.ler_json(os.path.join(C.trabalho(v), "info.json"))
    dur = round(math.floor(pm["dur"] * 30) / 30, 3)
    longo = C.eh_longo(dur)
    cands = candidatos(pal, pm["pausas"], dur)
    ts = [c["t"] for c in cands]
    fim_rosto = max(c["t"] for c in cands if c["t"] <= dur - 1.2)  # o último plano é B-roll cheio (≥ 1,2 s)
    fim_rosto = min([c["t"] for c in cands if dur - 2.2 <= c["t"] <= dur - 1.2] or [fim_rosto], key=lambda x: abs(dur - 1.6 - x))
    segs = []
    t1 = min([c["t"] for c in cands if 3.0 <= c["t"] <= 5.0 and c["nota"] >= 2] or [c["t"] for c in cands if 3.0 <= c["t"] <= 5.0]
             or [4.0], key=lambda x: abs(x - 4.0))
    t2 = min([c["t"] for c in cands if t1 + 1.8 <= c["t"] <= t1 + 3.5 and c["nota"]] or
             [c["t"] for c in cands if t1 + 1.8 <= c["t"] <= t1 + 3.5] or [t1 + 2.5], key=lambda x: abs(x - t1 - 2.6))
    segs.append({"de": 0.0, "ate": t1, "tipo": "C", "pushIn": 0.15})
    segs.append({"de": t1, "ate": t2, "tipo": "C", "pushIn": 0.18, "borrao": True, "somSaida": "camera-filme"})
    t, k, kl = t2, 0, 0
    meio = dur / 2
    janela_feita = False
    prox_janela = 90.0
    ult_borrao = t1
    while t < fim_rosto - 0.9:
        assentado = longo and t >= HOOK_LONGO_S
        if assentado:
            tipo, alvo, lim = CICLO_LONGO[kl % len(CICLO_LONGO)], ALVO_LONGO, LIM_LONGO
            kl += 1
            if tipo == "C" and t >= prox_janela and fim_rosto - t > 30:
                tipo, prox_janela, ult_borrao = "E", t + JANELA_CADA_S, t
        else:
            tipo, alvo, lim = CICLO[k % len(CICLO)], ALVO, LIM
            k += 1
            if not longo and tipo == "C" and not janela_feita and t >= meio - 6:
                tipo, janela_feita = "E", True
        c = escolher(cands, ts, t, tipo, fim_rosto, alvo, lim)
        ate = c["t"] if c else None
        if ate is None or fim_rosto - ate < 0.9:
            ate, tipo, c = fim_rosto, (tipo if tipo in "AB" else "A"), None
        if segs and tipo in "AB" and segs[-1]["tipo"] in "AB" and segs[-1]["tipo"] == tipo:  # rosto nunca repete seguido
            tipo = "A" if tipo == "B" else "B"
        seg = {"de": t, "ate": ate, "tipo": tipo}
        # vídeo longo: borrão na troca de assunto (fim de frase + pausa longa no corte de entrada deste plano)
        if longo and segs and t - ult_borrao >= BORRAO_MIN_S and segs[-1].get("_fim_frase") and segs[-1].get("_gap", 0) >= 0.6:
            seg["borrao"], ult_borrao = True, t
        if c:
            seg["_fim_frase"], seg["_gap"] = c["fim_frase"], c["gap"]
        segs.append(seg)
        t = ate
    segs.append({"de": fim_rosto, "ate": dur, "tipo": "D", "pushIn": 0.08, "borrao": True})
    for s_ in segs:
        s_.pop("_fim_frase", None)
        s_.pop("_gap", None)
    # B-rolls (nomes únicos: b1…bN e j1…jN no vídeo inteiro, nunca o mesmo clipe duas vezes), flash, zoom lento, janela
    nb, nj, nrosto, ncs, prox_flash = 0, 0, 0, 0, 0.0
    for s in segs:
        if s["tipo"] in "CD":
            nb += 1
            s["broll"], s["ini"] = f"b{nb}", 0
            s.setdefault("pushIn", 0.18 if s["tipo"] == "C" else 0.12)
            if s["tipo"] == "C":
                ncs += 1
                if ncs >= 3 and s["de"] >= prox_flash:  # a 1ª dividida depois do hook; no longo, de novo a cada ~5 min
                    s["flash"] = True
                    prox_flash = s["de"] + FLASH_CADA_S if longo else float("inf")
        elif s["tipo"] in "AB":
            nrosto += 1
            if nrosto % 3 == 2 or s["ate"] - s["de"] >= 2.5:
                s["zoomLento"] = True
        elif s["tipo"] == "E":
            s["borrao"] = True
            i0 = bisect.bisect_left([w["s"] for w in pal], s["de"] + 0.4)
            ws = []
            for w in pal[i0:]:
                if w["s"] > s["ate"] - 0.4:
                    break
                ws.append(w["s"])
            alvo = [s["de"] + (s["ate"] - s["de"]) * q / 4 for q in (1, 2, 3)]
            cortes = [min(ws, key=lambda x: abs(x - a)) for a in alvo] if ws else alvo
            cortes = sorted(set(round(c - 0.02, 3) for c in cortes))
            planos = []
            for d in [s["de"]] + cortes:
                nj += 1
                planos.append({"broll": f"j{nj}", "de": d})
            s["planos"] = planos
    gan = min(10 ** ((VOZ_ALVO - info["voz_lufs"]) / 20), 10 ** ((-0.3 - info["voz_pico_db"]) / 20))
    voz_final = info["voz_lufs"] + 20 * math.log10(gan)
    antigo = C.ler_json(os.path.join(C.SRC, v, "desenho.json"), {})
    desenho = {"dur": dur, "bruto": [info["w"], info["h"]], "voz_volume": round(gan, 2),
               "efeitos_fator": round(10 ** ((voz_final - VOZ_ALVO) / 20), 2), "headline": antigo.get("headline", ""),
               "topo_cabelo_fator": antigo.get("topo_cabelo_fator", 1.05), "segs": segs}
    return desenho, pal


def emendas(v, desenho):
    enq = C.ler_json(os.path.join(C.SRC, v, "enquadramento.json"))
    em = enq["emendas"]
    for a, b in zip(desenho["segs"], desenho["segs"][1:]):
        perto = [e for e in em if abs(e - a["ate"]) <= 0.3]
        if perto:
            a["ate"] = b["de"] = min(perto, key=lambda e: abs(e - a["ate"]))
    return desenho


def gravar(v, desenho, pal):
    C.gravar_json(os.path.join(C.SRC, v, "desenho.json"), desenho)
    linhas = [f"# EDICAO-{v} — rascunho automático (ferramentas/rascunho.py)\n", "| # | Tempo (s) | Layout | Fala | B-roll |",
              "|---|---|---|---|---|"]
    nomes = {"A": "A aberto", "B": "B fechado", "C": "C dividida", "D": "D cheio", "E": "E janela TV"}
    momentos = []
    for i, s in enumerate(desenho["segs"], 1):
        f = fala(pal, s["de"], s["ate"])
        extra = (" + zoom lento" if s.get("zoomLento") else "") + (" + borrão" if s.get("borrao") else "") + (" + flash" if s.get("flash") else "")
        br = s.get("broll") or ", ".join(p["broll"] for p in s.get("planos", [])) or "—"
        linhas.append(f"| {i} | {s['de']:.2f}–{s['ate']:.2f} | {nomes[s['tipo']]}{extra} | {f} | {br} |")
        lote = C.lote_de(s["de"], desenho["dur"])
        if s.get("broll"):
            momentos.append({"id": s["broll"], "fala": f, "dur": round(s["ate"] - s["de"], 2), "cheio": s["tipo"] == "D",
                             "de": round(s["de"], 2), "lote": lote, "busca": []})
        for j, p in enumerate(s.get("planos", [])):
            fim = s["planos"][j + 1]["de"] if j + 1 < len(s["planos"]) else s["ate"]
            momentos.append({"id": p["broll"], "fala": fala(pal, p["de"], fim) or f, "dur": round(fim - p["de"], 2),
                             "cheio": False, "janela": True, "de": round(p["de"], 2), "lote": lote, "busca": []})
    tot = desenho["dur"]
    prop = {t: sum(s["ate"] - s["de"] for s in desenho["segs"] if s["tipo"] in t) / tot for t in ("AB", "C", "D", "E")}
    linhas.append(f"\nProporção: rosto {prop['AB']:.0%}, dividida {prop['C']:.0%}, cheio {prop['D']:.0%}, janela {prop['E']:.0%}. "
                  f"Voz ×{desenho['voz_volume']} (efeitos ×{desenho['efeitos_fator']}).")
    segs = desenho["segs"]
    linhas.append(f"Planos {len(segs)} · B-rolls {len(momentos)} · janelas {sum(s['tipo'] == 'E' for s in segs)} · "
                  f"borrões {sum(bool(s.get('borrao')) for s in segs)} · flashes {sum(bool(s.get('flash')) for s in segs)} · "
                  f"manchetes {sum(s['tipo'] == 'M' for s in segs)}.")
    if C.eh_longo(tot):
        lotes = {}
        for m in momentos:
            lotes[m["lote"]] = lotes.get(m["lote"], 0) + 1
        linhas.append("Vídeo longo: lotes de B-roll (5 min cada) → " + ", ".join(f"lote {k}: {n}" for k, n in sorted(lotes.items())) +
                      " (brolls_lote.py … --lote N).")
    open(os.path.join(C.trabalho(v), f"EDICAO-{v}.md"), "w").write("\n".join(linhas) + "\n")
    mb = os.path.join(C.trabalho(v), "brolls")
    os.makedirs(mb, exist_ok=True)
    arq = os.path.join(mb, "momentos.json")
    if os.path.exists(arq):  # mantém as buscas já escritas
        antigos = {m["id"]: m.get("busca", []) for m in json.load(open(arq))}
        for m in momentos:
            m["busca"] = antigos.get(m["id"], [])
    json.dump(momentos, open(arq, "w"), ensure_ascii=False, indent=1)
    if len(linhas) > 80:  # vídeo longo: a tabela inteira está no EDICAO-VideoN.md; na tela, o começo, o fim e o resumo
        print("\n".join(linhas[:40] + [f"| … | ({len(linhas) - 60} linhas no {os.path.relpath(os.path.join(C.trabalho(v), f'EDICAO-{v}.md'), C.E03)}) | | | |"] + linhas[-20:]))
    else:
        print("\n".join(linhas))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    v = C.validar_video(sys.argv[1])
    if "--emendas" in sys.argv:
        d = C.ler_json(os.path.join(C.SRC, v, "desenho.json"))
        pal = C.ler_json(os.path.join(C.SRC, v, "transcricao.json"))["palavras"]
        gravar(v, emendas(v, d), pal)
    else:
        d, pal = rascunho(v)
        gravar(v, d, pal)
