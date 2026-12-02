"""Etapas do E01: a trava local que não deixa uma etapa avançar sem a anterior concluída (ordem do PROCESSO.md).
Estado de cada vídeo em etapas/VideoN.json.

  ../../../py ferramentas/etapas.py conferir VideoN                      # onde parou; sai com erro se faltar etapa
  ../../../py ferramentas/etapas.py marcar VideoN <etapa> [--desenhos N] [--obs "texto"]

`marcar` recusa: etapa fora de ordem; arquivo que a etapa produz faltando; texto com linha passando da tela; blocos
brancos, desenhos ou combinações fora da faixa da duração do vídeo (densidade.py: vídeo curto, até 2 min, 2–3 blocos
brancos e 1–2 desenhos; vídeo longo, proporcional e espaçado); som em public/sons que não esteja em
public/sons/ENVIADOS.txt; trilha que não ficou reta (±3 dB do alvo) ou voz fora do padrão. Sem paradas para aprovação: o
que dá para conferir, confere aqui.
"""
import json, os, sys, time
from comum import duracao_do_video, no_projeto, nome_video
from densidade import GANCHO_S, regras, texto_regras

ETAPAS = ["voz", "transcricao", "cor", "texto", "inicio", "blocos", "sons", "trilha"]


def checar(v, etapa, args):
    """Devolve a lista de problemas (vazia = ok) do que dá para conferir sozinho."""
    p = []
    if etapa == "voz":
        if not os.path.exists(f"src/{v}/Composicao.tsx"):
            p.append(f"falta src/{v}/ (ferramentas/novo_video.py {v})")
        if not os.path.exists(f"public/{v}/voz.wav"):
            p.append(f"falta public/{v}/voz.wav (ferramentas/voz.py {v})")
    if etapa == "transcricao":
        try:
            if not json.load(open(f"public/{v}/transcricao.json"))["palavras"]:
                p.append("a transcrição está vazia")
        except Exception as e:  # noqa: BLE001
            p.append(f"falta public/{v}/transcricao.json ({e})")
    if etapa == "cor":
        try:
            if not json.load(open(f"src/{v}/enquadramento.json")).get("video"):
                p.append(f"src/{v}/enquadramento.json ainda é o do modelo (ferramentas/enquadramento.py {v})")
        except Exception as e:  # noqa: BLE001
            p.append(f"não li o enquadramento: {e}")
        try:
            if "mistura" not in json.load(open(f"src/{v}/cor.json")):
                p.append(f"src/{v}/cor.json ainda é o do modelo (ferramentas/casar_cor.py {v})")
        except Exception as e:  # noqa: BLE001
            p.append(f"não li a cor: {e}")
    if etapa == "texto":
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            from medidas import bordas_linha
            els = json.load(open(f"src/{v}/texto.json"))
            if not els:
                p.append(f"src/{v}/texto.json está vazio (ferramentas/texto.py {v})")
            for el in els:
                if el["tipo"] == "bloco":
                    for l in el["bloco"]["linhas"]:
                        e, d = bordas_linha(l)
                        if e < 60 or d > 1020:
                            p.append(f"linha passando da tela ({round(e)}–{round(d)} px): {' '.join(w['t'] for w in l['palavras'])}")
        except Exception as ex:  # noqa: BLE001
            p.append(f"não conferi o texto: {ex}")
    if etapa == "inicio" and not all(os.path.exists(f"public/{v}/mascaras/corpo-{n:02d}.png") for n in range(9)):
        p.append(f"faltam as máscaras do corpo (ferramentas/mascaras.py {v})")
    if etapa == "blocos":
        dur = duracao_do_video(v)
        r = regras(dur)
        print(texto_regras(dur))
        try:
            els = json.load(open(f"src/{v}/texto.json"))
            ini = lambda e: e["bloco"]["linhas"][0]["palavras"][0]["s"]
            brancos = [ini(e) for e in els if e["tipo"] == "bloco" and e["bloco"].get("branco")]
            lo, hi = r["brancos"]
            if not lo <= len(brancos) <= hi:
                p.append(f"{len(brancos)} bloco(s) branco(s): para {dur:.0f} s têm de ser {lo} a {hi}")
            perto = [(round(a), round(b)) for a, b in zip(brancos, brancos[1:]) if b - a < r["dist_branco"]]
            if perto:
                p.append(f"blocos brancos a menos de {r['dist_branco']} s um do outro (s): {perto}")
            if r["longo"]:
                comb = [ini(e) for e in els if e["tipo"] == "bloco" and not e["bloco"].get("branco") and ini(e) >= GANCHO_S]
                lo, hi = r["combinacoes"]
                if not lo <= len(comb) <= hi:
                    p.append(f"{len(comb)} combinações depois dos primeiros {GANCHO_S} s: para {dur:.0f} s têm de ser {lo} a {hi} (~1 a cada 10–20 s)")
        except Exception as e:  # noqa: BLE001
            p.append(f"não li o texto: {e}")
        d = args.get("desenhos")
        lo, hi = r["desenhos"]
        if d is None or not lo <= d <= hi:
            p.append(f"informe --desenhos N ({lo} a {hi} animações em desenho para {dur:.0f} s, em src/VideoN/Desenho.tsx)")
        elif "DESENHOS: DesenhoDados[] = [];" in open(f"src/{v}/Desenho.tsx").read():
            p.append(f"src/{v}/Desenho.tsx ainda está vazio (DESENHOS = [])")
    if etapa == "sons":
        enviados = set(l.strip() for l in open("public/sons/ENVIADOS.txt") if l.strip() and not l.startswith("#")) if os.path.exists("public/sons/ENVIADOS.txt") else set()
        fora = [f for f in os.listdir("public/sons") if f not in enviados and f != "ENVIADOS.txt" and not f.endswith(".md") and not f.startswith(".")]
        if fora:
            p.append(f"sons fora da lista do estilo em public/sons: {fora}")
    if etapa == "trilha":
        f = f"src/{v}/trilha.json"
        t = json.load(open(f)) if os.path.exists(f) else {}
        if t.get("semTrilha"):
            print(f"aviso: {v} sem trilha ({t.get('motivo')}); o vídeo sai sem música")
        elif not t.get("arquivo"):
            p.append(f"falta a trilha (ferramentas/trilha.py {v} --tema <tema>)")
        else:
            meio = t.get("nivelA4s", [])[1:-1]
            if not meio:
                p.append("a trilha não tem a conferência de nível (nivelA4s)")
            elif any(abs(x - t["alvoDb"]) > 3 for x in meio):
                p.append(f"a trilha não está reta: {meio} (alvo {t['alvoDb']} dB ± 3): outra faixa ou outro --corte")
            if abs(t.get("vozMediaDb", -99) - (-21.5)) > 2.5:
                p.append(f"a voz não está no padrão (−19,5 LUFS ≈ −21,5 dB de média com fala): {t.get('vozMediaDb')}")
    return p


def carregar(v):
    os.makedirs("etapas", exist_ok=True)
    f = f"etapas/{v}.json"
    return (json.load(open(f)) if os.path.exists(f) else {}), f


def conferir(v):
    st, _ = carregar(v)
    faltam = [e for e in ETAPAS if not st.get(e, {}).get("feito")]
    for e in ETAPAS:
        s = st.get(e, {})
        print(("✔ " if s.get("feito") else "· ") + e + (f"  ({s.get('quando')}{' · ' + s['obs'] if s.get('obs') else ''})" if s.get("feito") else ""))
    if faltam:
        print(f"FALTA: {', '.join(faltam)} — próxima etapa: {faltam[0]}")
        sys.exit(1)
    print("todas as etapas feitas: pode renderizar")


def marcar(v, etapa, args):
    if etapa not in ETAPAS:
        sys.exit(f"etapa desconhecida: {etapa}. Ordem: {', '.join(ETAPAS)}")
    st, f = carregar(v)
    antes = [e for e in ETAPAS[: ETAPAS.index(etapa)] if not st.get(e, {}).get("feito")]
    if antes:
        sys.exit(f"TRAVA: '{etapa}' não pode ser marcada antes de {', '.join(antes)}.")
    prob = checar(v, etapa, args)
    if prob:
        sys.exit("TRAVA: " + " · ".join(prob))
    st[etapa] = {"feito": True, "quando": time.strftime("%d/%m %H:%M"), **({"obs": args["obs"]} if args.get("obs") else {})}
    json.dump(st, open(f, "w"), ensure_ascii=False, indent=1)
    print(f"ok: {v} · {etapa}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("conferir", "marcar"):
        sys.exit(__doc__)
    no_projeto()
    v = nome_video(a[1])
    if a[0] == "conferir":
        conferir(v)
    else:
        if len(a) < 3:
            sys.exit(__doc__)
        extra = {}
        if "--desenhos" in a:
            extra["desenhos"] = int(a[a.index("--desenhos") + 1])
        if "--obs" in a:
            extra["obs"] = a[a.index("--obs") + 1]
        marcar(v, a[2], extra)
