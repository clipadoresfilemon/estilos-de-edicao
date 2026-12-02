"""Trilha (skill habilidades/trilha.md): escolhe a faixa, o trecho, abaixa e deixa o volume LINEAR, e grava o resultado.

  ../../../py ferramentas/trilha.py VideoN --tema motivacional            # tudo automático
  ../../../py ferramentas/trilha.py VideoN --musica <arquivo> [--corte S]  # faixa escolhida à mão
  ../../../py ferramentas/trilha.py VideoN --energia <arquivo>             # só mostra a energia da faixa (1 s)

Faixa, nesta ordem: 1) estilos/E01/videos/VideoN-musica.* (enviada pelo painel); 2) uma faixa de musicas/<tema>/ na raiz
do pacote, variando (não repete a do vídeo anterior, anotada em estilos/E01/trilhas-usadas.md); 3) nenhuma: grava
"sem trilha" e avisa (o vídeo sai sem música).

Regras do estilo:
1. a música toca do começo ao fim do vídeo (`--de 0`); o melhor trecho se escolhe só pelo `--corte` (o ponto da faixa que
   toca no 1º quadro): sem --corte, mede a energia da faixa e escolhe o corte que faz uma subida dela cair no momento
   forte (a entrada do 2º bloco branco; sem ele, a do 1º), e que deixa a trilha reta;
2. faixa mais curta que o vídeo (o normal num anúncio longo ou numa VSL): EMENDA — quando ela acaba, volta ao começo útil
   (sem o silêncio do começo nem a queda do fim) com uma fusão de 2 s, quantas vezes precisar; o aviso diz quantas
   emendas, e a trava confere que a trilha continuou reta;
3. nível alvo 18 dB abaixo da média da voz (a voz já em −19,5 LUFS, voz.py);
4. mede a música a cada 0,1 s (janela de 1 s) e ajusta o ganho para ela ficar RETA no alvo: abaixa onde cresce e sobe onde
   é baixa (no máximo +12 dB; silêncio não sobe), suavizado em 0,5 s;
5. entrada de 0,4 s e saída de 1,2 s; nunca estoura;
6. grava public/VideoN/trilha.wav pronta e src/VideoN/trilha.json (com o nível a cada 4 s, para a trava conferir).
Vídeo de 30 min: tudo é medido e gravado em pedaços de 20 s (a trilha inteira em memória passaria de 1 GB).
"""
import argparse, glob, json, os, subprocess, sys
import numpy as np
from comum import ESTILO, RAIZ, no_projeto, nome_video, programa, sondar, video_do_projeto

SR = 48000
BLOCO = SR // 10           # 0,1 s: a medida do nível
PEDACO = BLOCO * 200       # 20 s: a saída é feita em pedaços (vídeo longo não cabe inteiro na memória)
FUSAO_S = 2.0              # fusão de cada emenda da faixa
FF = programa("ffmpeg")
EXTS = (".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".aiff", ".aif")
USADAS = os.path.join(ESTILO, "trilhas-usadas.md")


def ler(p, canais=2):
    raw = subprocess.run([FF, "-v", "error", "-i", p, "-vn", "-ac", str(canais), "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32).reshape(-1, canais) / 32767


def db(x):
    return float(10 * np.log10(np.mean(np.square(x, dtype=np.float64)) + 1e-12))


def energia(mono):
    return np.array([db(mono[i:i + SR]) for i in range(0, max(1, len(mono) - SR + 1), SR)])


def subidas(mono):
    """Segundos da faixa onde ela cresce (média dos 2 s seguintes ≥ 4 dB acima dos 2 s anteriores), da maior para a menor."""
    e = energia(mono)
    out = []
    for i in range(2, len(e) - 2):
        d = e[i:i + 2].mean() - e[i - 2:i].mean()
        if d >= 4 and e[i] > -50:
            out.append((d, float(i)))
    out.sort(reverse=True)
    escolhidas = []
    for d, t in out:
        if all(abs(t - x) > 4 for x in escolhidas):
            escolhidas.append(t)
    return escolhidas


def voz_janelas_db(p, janela_s=0.5):
    """dB de cada janela de 0,5 s da voz, lendo aos poucos (a voz de um vídeo de 30 min tem 86 milhões de amostras)."""
    jan = int(SR * janela_s)
    proc = subprocess.Popen([FF, "-v", "error", "-i", p, "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], stdout=subprocess.PIPE)
    out, resto = [], np.zeros(0, np.float32)
    while True:
        raw = proc.stdout.read(jan * 2 * 120)
        if not raw:
            break
        x = np.concatenate([resto, np.frombuffer(raw[: len(raw) // 2 * 2], np.int16).astype(np.float32) / 32767])
        k = len(x) // jan
        if k:
            out.extend(10 * np.log10(np.mean(np.square(x[: k * jan].reshape(k, jan), dtype=np.float64), 1) + 1e-12))
        resto = x[k * jan:]
    proc.wait()
    return np.array(out)


def trecho_util(mus):
    """Começo e fim úteis da faixa para a emenda: sem o silêncio do começo nem a queda do fim (o primeiro e o último
    segundo com energia a menos de 10 dB da mediana)."""
    e = energia(mus.mean(1))
    if len(e) < 8:
        return 0, len(mus)
    ok = np.where(e > np.median(e) - 10)[0]
    ini, fim = int(ok[0] * SR), int(min(len(mus), (ok[-1] + 1) * SR))
    return (ini, fim) if fim - ini >= 8 * SR else (0, len(mus))


class Faixa:
    """A faixa tocando do `corte` por `n` amostras. Se ela acabar antes do vídeo, emenda: do fim útil volta ao começo
    útil, com fusão de 2 s (seno/cosseno, volume constante), quantas vezes precisar."""

    def __init__(self, mus, corte, n):
        self.mus, self.mono, self.n = mus, mus.mean(1, keepdims=True), n
        L, X = len(mus), int(FUSAO_S * SR)
        ini_u, fim_u = trecho_util(mus)
        fonte = min(int(corte * SR), L - 1)
        fim1 = L if (L - fonte >= n or fim_u - fonte < 2 * X) else fim_u
        self.segs = [(0, fonte, fim1 - fonte)]           # (início na saída, início na faixa, comprimento)
        pos, laco = fim1 - fonte, fim_u - ini_u
        while pos < n:
            s0 = pos - X
            self.segs.append((s0, ini_u, laco))
            pos = s0 + laco
        self.X, self.emendas = X, len(self.segs) - 1

    def pedaco(self, a, b, mono=False):
        arr = self.mono if mono else self.mus
        out = np.zeros((b - a, arr.shape[1]), np.float32)
        ult = len(self.segs) - 1
        for k, (s0, f0, comp) in enumerate(self.segs):
            lo, hi = max(a, s0), min(b, s0 + comp)
            if lo >= hi:
                continue
            x = arr[f0 + lo - s0: f0 + hi - s0]
            if k == 0 and k == ult:
                out[lo - a: hi - a] += x
                continue
            i = np.arange(lo, hi)
            w = np.ones(hi - lo, np.float32)
            if k > 0:
                w *= np.sin(np.pi / 2 * np.clip((i - s0) / self.X, 0, 1))
            if k < ult:
                w *= np.cos(np.pi / 2 * np.clip((i - (s0 + comp - self.X)) / self.X, 0, 1))
            out[lo - a: hi - a] += x * w[:, None]
        return out


def processar(faixa, alvo, sai_s, subida_max=12):
    """Mede, calcula o ganho que deixa a trilha reta e confere o resultado. Devolve (ganho por bloco, fator do pico,
    nível a cada 4 s, desvio máximo)."""
    n = faixa.n
    nb = -(-n // BLOCO)
    S, C = np.zeros(nb), np.zeros(nb)                   # soma dos quadrados e amostras de cada bloco de 0,1 s
    for a in range(0, n, PEDACO):
        b = min(n, a + PEDACO)
        x = np.square(faixa.pedaco(a, b, mono=True)[:, 0], dtype=np.float64)
        i0 = a // BLOCO
        x = np.pad(x, (0, -len(x) % BLOCO))
        S[i0: i0 + len(x) // BLOCO] = x.reshape(-1, BLOCO).sum(1)
        C[i0: i0 + len(x) // BLOCO] = BLOCO
    C[-1] = n - (nb - 1) * BLOCO
    cS, cC = np.concatenate([[0], np.cumsum(S)]), np.concatenate([[0], np.cumsum(C)])
    i = np.arange(nb)
    lo, hi = np.clip(i - 5, 0, nb), np.clip(i + 5, 0, nb)
    nivel = 10 * np.log10((cS[hi] - cS[lo]) / np.maximum(cC[hi] - cC[lo], 1) + 1e-12)   # janela de 1 s em volta
    g = np.where(nivel < -70, 0.0, np.clip(alvo - nivel, -40, subida_max))
    k = 5
    g = np.convolve(np.pad(g, k // 2, mode="edge"), np.ones(k) / k, mode="valid")
    pico, S2 = 0.0, np.zeros(nb)
    for a in range(0, n, PEDACO):
        b = min(n, a + PEDACO)
        y = faixa.pedaco(a, b) * curva(g, a, b, n, sai_s)[:, None]
        pico = max(pico, float(np.abs(y).max()))
        m = np.square(y.mean(1), dtype=np.float64)
        m = np.pad(m, (0, -len(m) % BLOCO))
        S2[a // BLOCO: a // BLOCO + len(m) // BLOCO] = m.reshape(-1, BLOCO).sum(1)
    fator = 0.89 / pico if pico > 0.89 else 1.0
    medido = []
    for s in range(int(0.5 * SR), max(int(0.5 * SR) + 1, n - SR), 4 * SR):     # 1 s a cada 4 s
        j = s // BLOCO
        medido.append(round(10 * np.log10(S2[j: j + 10].sum() / SR + 1e-12) + 20 * np.log10(fator)))
    desvio = max([abs(x - alvo) for x in medido[1:-1]] or [0])
    return g, fator, medido, desvio


def curva(g, a, b, n, sai_s):
    """Ganho (linear) das amostras a..b: o ganho por bloco interpolado, com a entrada de 0,4 s e a saída de sai_s."""
    idx = np.arange(a, b)
    c = 10 ** (np.interp(idx, np.arange(len(g)) * BLOCO, g) / 20)
    ent, sai = int(0.4 * SR), int(sai_s * SR)
    c *= np.clip(idx / (ent - 1), 0, 1)
    c *= np.clip(1 - (idx - (n - sai)) / (sai - 1), 0, 1)
    return c.astype(np.float32)


def gravar(faixa, g, fator, sai_s, arquivo):
    n = faixa.n
    proc = subprocess.Popen([FF, "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", arquivo], stdin=subprocess.PIPE)
    for a in range(0, n, PEDACO):
        b = min(n, a + PEDACO)
        y = faixa.pedaco(a, b) * (curva(g, a, b, n, sai_s) * fator)[:, None]
        proc.stdin.write((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
    proc.stdin.close()
    if proc.wait():
        sys.exit(f"PAROU: o ffmpeg não gravou {arquivo}")


def momento_forte(v):
    try:
        els = json.load(open(f"src/{v}/texto.json"))
    except Exception:  # noqa: BLE001
        return None
    brancos = [e["bloco"]["linhas"][0]["palavras"][0]["s"] for e in els if e["tipo"] == "bloco" and e["bloco"].get("branco")]
    return brancos[1] if len(brancos) > 1 else (brancos[0] if brancos else None)


def ultima_usada():
    if not os.path.exists(USADAS):
        return None
    linhas = [l for l in open(USADAS) if l.startswith("- ")]
    return linhas[-1].split("·")[1].strip() if linhas and "·" in linhas[-1] else None


def candidatas(v, tema):
    enviada = sorted(f for f in glob.glob(os.path.join(ESTILO, "videos", f"{v}-musica.*")) if f.lower().endswith(EXTS))
    if enviada:
        return enviada[:1], "enviada pelo painel"
    if not tema:
        return [], "sem tema"
    pasta = os.path.join(RAIZ, "musicas", tema)
    faixas = sorted(f for f in glob.glob(os.path.join(pasta, "*")) if f.lower().endswith(EXTS) and not os.path.basename(f).startswith("."))
    ult = ultima_usada()
    faixas.sort(key=lambda f: os.path.basename(f) == ult)    # a do vídeo anterior por último (variar)
    return faixas, f"musicas/{tema}"


def gravar_sem(v, motivo):
    json.dump(dict(arquivo="", deS=0, semTrilha=True, motivo=motivo, nivelA4s=[]), open(f"src/{v}/trilha.json", "w"), ensure_ascii=False)
    print(f"AVISO: {v} sem trilha ({motivo}). O vídeo sai sem música; avise no fim.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--tema"); ap.add_argument("--musica"); ap.add_argument("--corte", type=float)
    ap.add_argument("--de", type=float, default=0); ap.add_argument("--duracao", type=float); ap.add_argument("--abaixo", type=float, default=18)
    ap.add_argument("--sai", type=float, default=1.2); ap.add_argument("--energia")
    a = ap.parse_args()
    v = nome_video(a.video)
    no_projeto()
    if a.energia:
        e = energia(ler(a.energia).mean(1))
        print("energia a cada 1 s (dB):", [round(x) for x in e]); print("subidas (s da faixa):", subidas(ler(a.energia).mean(1))[:8])
        sys.exit(0)
    if not os.path.exists(f"public/{v}/voz.wav"):
        sys.exit(f"PAROU: falta public/{v}/voz.wav (voz.py vem antes)")
    duracao = a.duracao or sondar(video_do_projeto(v))["duracao"]
    jan = voz_janelas_db(f"public/{v}/voz.wav")
    voz_media = float(jan[jan > np.percentile(jan, 30)].mean())     # média só onde há fala
    alvo = voz_media - a.abaixo
    n = int(round((duracao - a.de) * SR))

    faixas, origem = ([a.musica], "escolhida à mão") if a.musica else candidatas(v, a.tema)
    if not faixas:
        gravar_sem(v, f"nenhuma faixa em {origem}" if a.tema else "nenhuma faixa enviada e nenhum tema informado")
        sys.exit(0)
    forte = momento_forte(v)
    melhor = None
    for arq in faixas:
        mus = ler(arq, 2)
        dur_faixa = len(mus) / SR
        if a.corte is not None:
            cortes = [a.corte]
        else:
            cabe = dur_faixa >= duracao - a.de          # faixa mais curta que o vídeo: vai emendar; o corte só precisa existir
            cortes = [s - forte for s in subidas(mus.mean(1)) if forte is not None and s - forte >= 0 and (not cabe or s - forte + (duracao - a.de) <= dur_faixa)]
            cortes = cortes[:6] + [0.0]
        for c in cortes:
            faixa = Faixa(mus, c, n)
            g, fator, medido, desvio = processar(faixa, alvo, a.sai)
            if melhor is None or desvio < melhor[3]:
                melhor = (arq, c, faixa, desvio, medido, dur_faixa, g, fator)
            if desvio <= 3:
                break
        if melhor[3] <= 3:
            break
    arq, corte, faixa, desvio, medido, dur_faixa, g, fator = melhor
    if faixa.emendas:
        print(f"AVISO: a faixa ({dur_faixa:.0f} s) é mais curta que o vídeo ({duracao - a.de:.0f} s): emendada {faixa.emendas} vez(es), "
              f"voltando ao começo útil com fusão de {FUSAO_S:.0f} s (a trava confere que ficou reta)")
    arquivo = f"public/{v}/trilha.wav"
    gravar(faixa, g, fator, a.sai, arquivo)
    json.dump(dict(arquivo=f"{v}/trilha.wav", deS=a.de, musica=os.path.basename(arq), origem=origem, corteS=round(corte, 2),
                   emendas=faixa.emendas, duracaoFaixaS=round(dur_faixa, 2), momentoForteS=forte, vozMediaDb=round(voz_media, 1),
                   alvoDb=round(alvo, 1), abaixoDb=a.abaixo, nivelA4s=medido),
              open(f"src/{v}/trilha.json", "w"), ensure_ascii=False)
    antigas = [l for l in open(USADAS)] if os.path.exists(USADAS) else ["# Trilha de cada vídeo (para variar entre vídeos)\n\n"]
    antigas = [l for l in antigas if not l.startswith(f"- {v} ·")]
    open(USADAS, "w").write("".join(antigas) + f"- {v} · {os.path.basename(arq)} · corte {corte:.2f} s\n")
    print(f"{'ok' if desvio <= 3 else 'AVISO (não ficou reta: troque a faixa ou o corte)'}: {arquivo} · faixa {os.path.basename(arq)} ({origem}) · "
          f"corte {corte:.2f} s · emendas {faixa.emendas} · voz {voz_media:.1f} dB · alvo {alvo:.1f} dB · trilha a cada 4 s: "
          f"{medido if len(medido) <= 40 else str(medido[:20])[:-1] + ', …]'}")
