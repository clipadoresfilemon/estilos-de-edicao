#!/usr/bin/env python3
"""Trilha do E03: escolhe a música, abaixa e deixa o volume LINEAR, e grava public/VideoN/trilha.wav pronto.

  ../../../py ferramentas/trilha.py VideoN [--tema motivacional] [--musica arquivo] [--corte 0] [--abaixo 18]

Qual música (prioridade do pacote):
  1. estilos/E03/videos/VideoN-musica.* (subida pelo painel);
  2. --musica <arquivo>, ou uma faixa de <raiz>/musicas/<tema>/ (descolada, drama, emocional, motivacional,
     pensativa; o editor escolhe o tema pela transcrição), de preferência uma que nenhum outro vídeo do E03 usou;
  3. nenhuma: não grava trilha.wav (o vídeo sai sem trilha) e escreve "SEM TRILHA" — avisar no fim.
Como fica:
  - do começo ao fim do vídeo, `--abaixo` dB (18) abaixo da VOZ como ela toca no vídeo (voz.wav × voz_volume do desenho);
  - mede a música a cada 0,1 s (janela de 1 s) e ajusta o ganho para ela ficar RETA no alvo (sobe no máximo 12 dB;
    silêncio não sobe); entrada de 0,4 s e saída de 1,2 s; nunca estoura.
Música mais curta que o vídeo (vídeo longo): emenda com cruzamento de 3 s (potência constante, sem estalo). A música
subida pelo painel ou passada em --musica se repete; uma faixa de musicas/<tema>/ emenda nas outras faixas do mesmo
tema (as que nenhum vídeo usou primeiro) antes de repetir alguma.
Tudo em blocos de 10 s (a memória fica pequena mesmo num vídeo de 30 min).
Grava também src/VideoN/trilha.json (as faixas, o alvo e o nível medido a cada 4 s, para conferir).
"""
import argparse, glob, os, subprocess, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comum as C  # noqa: E402

SR = 48000
EXT = (".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg")
CRUZA_S = 3.0          # cruzamento entre uma passada da música e a próxima
BLOCO = SR * 10        # 10 s por bloco
PASSO = SR // 10       # nível a cada 0,1 s (janela de 1 s)


def ler(p, canais=2):
    """a faixa inteira em float32 (uma música de 4 min ≈ 90 MB; o vídeo nunca é lido inteiro)"""
    raw = subprocess.run([C.ferramenta("ffmpeg"), "-v", "error", "-i", p, "-ac", str(canais), "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return (np.frombuffer(raw, np.int16).astype(np.float32) / 32767).reshape(-1, canais)


def db(x):
    return 20 * np.log10(np.sqrt((np.asarray(x, np.float64) ** 2).mean() + 1e-12))


def nivel_da_voz(arq, ganho):
    """média em dB da voz como ela toca (× voz_volume) só onde há fala, lendo o voz.wav aos pedaços de 0,5 s"""
    proc = subprocess.Popen([C.ferramenta("ffmpeg"), "-v", "error", "-i", arq, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                            stdout=subprocess.PIPE)
    meio = SR // 2
    jan = []
    while True:
        b = proc.stdout.read(meio * 2 * 120)  # 60 s por vez
        if not b:
            break
        x = np.frombuffer(b[: len(b) // 2 * 2], np.int16).astype(np.float32) / 32767 * ganho
        n = len(x) // meio
        if n:
            q = x[: n * meio].reshape(n, meio).astype(np.float64)
            jan += list(10 * np.log10((q ** 2).mean(1) + 1e-12))
    proc.wait()
    jan = np.array(jan)
    return float(jan[jan > np.percentile(jan, 30)].mean())


def escolher(v, tema, musica):
    """(lista de faixas na ordem de emenda, de onde, se repete só a 1ª)"""
    subida = [p for p in glob.glob(os.path.join(C.E03, "videos", f"{v}-musica.*")) if p.lower().endswith(EXT)]
    if subida:
        return [subida[0]], "subida pelo painel"
    if musica:
        return [musica], "--musica"
    if not tema:
        return [], "sem tema"
    faixas = sorted(p for p in glob.glob(os.path.join(C.RAIZ, "musicas", tema, "*")) if p.lower().endswith(EXT))
    if not faixas:
        return [], f"musicas/{tema}/ vazia"
    usadas = set()
    for t in glob.glob(os.path.join(C.SRC, "Video*", "trilha.json")):
        if os.path.dirname(t).endswith(os.sep + v):
            continue
        d = C.ler_json(t, {})
        usadas.update(d.get("faixas") or [d.get("musica", "")])
    novas = [p for p in faixas if os.path.basename(p) not in usadas]
    return novas + [p for p in faixas if p not in novas], f"musicas/{tema}/"


class Emenda:
    """A trilha do tamanho do vídeo: as faixas uma depois da outra (e de novo, se faltar), com cruzamento de CRUZA_S.
    Gera qualquer pedaço [a, b) sem montar a trilha inteira na memória."""

    def __init__(self, faixas, n, corte):
        self.audios, self.partes = {}, []  # partes: (faixa, início na faixa, início na trilha, tamanho)
        cruza = int(CRUZA_S * SR)
        pos, k, ini, puladas = 0, 0, int(corte * SR), 0
        while pos < n:
            f = faixas[k % len(faixas)]
            if f not in self.audios:
                self.audios[f] = ler(f, 2)
            tam = len(self.audios[f]) - ini
            if tam <= cruza * 2:  # curta demais para cruzar (ou o --corte passou do fim): vai para a próxima
                puladas += 1
                if puladas > len(faixas):
                    sys.exit(f"PAROU: música curta demais para emendar ({os.path.basename(f)}; precisa de mais de {2 * CRUZA_S:g} s)")
                k, ini = k + 1, 0
                continue
            puladas = 0
            self.partes.append((f, ini, pos, tam))
            pos += tam - cruza
            k, ini = k + 1, 0
        self.cruza, self.n = cruza, n
        self.usadas = []
        for f, *_ in self.partes:
            if os.path.basename(f) not in self.usadas:
                self.usadas.append(os.path.basename(f))

    def pedaco(self, a, b):
        out = np.zeros((b - a, 2), np.float32)
        for j, (f, ini, pos, tam) in enumerate(self.partes):
            if pos >= b or pos + tam <= a:
                continue
            x0, x1 = max(a, pos), min(b, pos + tam)
            seg = self.audios[f][ini + x0 - pos: ini + x1 - pos].copy()
            idx = np.arange(x0, x1) - pos
            env = np.ones(len(idx), np.float32)
            if j > 0:  # entra cruzando com a anterior (potência constante)
                m = idx < self.cruza
                env[m] = np.sin(0.5 * np.pi * idx[m] / self.cruza)
            if j + 1 < len(self.partes):  # sai cruzando com a próxima
                m = idx >= tam - self.cruza
                env[m] *= np.cos(0.5 * np.pi * (idx[m] - (tam - self.cruza)) / self.cruza)
            out[x0 - a: x1 - a] += seg * env[:, None]
        return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--tema")
    ap.add_argument("--musica")
    ap.add_argument("--corte", type=float, default=0, help="segundo da música em que a trilha começa")
    ap.add_argument("--abaixo", type=float, default=18)
    ap.add_argument("--sai", type=float, default=1.2)
    ap.add_argument("--subida_max", type=float, default=12)
    a = ap.parse_args()
    v = C.validar_video(a.video)
    saida = os.path.join(C.PUBLIC, v, "trilha.wav")
    faixas, de_onde = escolher(v, a.tema, a.musica)
    if not faixas:
        if os.path.exists(saida):
            os.remove(saida)
        print(f"SEM TRILHA ({de_onde}): o vídeo sai sem música; avisar no fim.")
        return
    des = C.ler_json(os.path.join(C.SRC, v, "desenho.json"))
    n = int(round(des["dur"] * SR))
    voz_media = nivel_da_voz(os.path.join(C.PUBLIC, v, "voz.wav"), des.get("voz_volume", 1.0))
    alvo = voz_media - a.abaixo
    em = Emenda(faixas, n, a.corte)

    # 1) nível da música a cada 0,1 s (janela de 1 s), em blocos
    energia = []  # soma dos quadrados de cada 0,1 s (mono)
    for b0 in range(0, n, BLOCO):
        mono = em.pedaco(b0, min(n, b0 + BLOCO)).mean(1).astype(np.float64)
        k = len(mono) // PASSO * PASSO
        energia += list((mono[:k].reshape(-1, PASSO) ** 2).sum(1))
        if k < len(mono):
            energia.append(float((mono[k:] ** 2).sum()))
    energia = np.array(energia)
    pontos = np.arange(len(energia)) * PASSO
    acum = np.concatenate([[0], np.cumsum(energia)])
    g = []
    for i in range(len(energia)):
        i0, i1 = max(0, i - 5), min(len(energia), i + 5)  # ±0,5 s
        amostras = max(1, min(n, i1 * PASSO) - i0 * PASSO)
        nivel = 10 * np.log10((acum[i1] - acum[i0]) / amostras + 1e-12)
        g.append(0.0 if nivel < -70 else float(np.clip(alvo - nivel, -40, a.subida_max)))
    g = np.array(g)
    k = 5                                                     # suaviza 0,5 s (não bombeia)
    g = np.convolve(np.pad(g, k // 2, mode="edge"), np.ones(k) / k, mode="valid")
    ent, sai = int(0.4 * SR), int(a.sai * SR)

    def bloco_final(b0, b1):
        idx = np.arange(b0, b1)
        curva = (10 ** (np.interp(idx, pontos, g) / 20)).astype(np.float32)
        m = idx < ent
        curva[m] *= idx[m] / ent
        m = idx >= n - sai
        curva[m] *= (n - idx[m]) / sai
        return em.pedaco(b0, b1) * curva[:, None]

    # 2) pico (nunca estoura) e 3) grava em blocos, medindo o nível a cada 4 s
    pico = max(float(np.abs(bloco_final(b0, min(n, b0 + BLOCO))).max()) for b0 in range(0, n, BLOCO))
    fator = 0.89 / pico if pico > 0.89 else 1.0
    proc = subprocess.Popen([C.ferramenta("ffmpeg"), "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", saida],
                            stdin=subprocess.PIPE)
    medido, marcas = [], list(range(int(0.5 * SR), max(int(0.5 * SR) + 1, n - SR), 4 * SR))
    for b0 in range(0, n, BLOCO):
        b1 = min(n, b0 + BLOCO)
        out = bloco_final(b0, b1) * fator
        for mk in marcas:
            if b0 <= mk and mk + SR <= b1:
                medido.append(round(db(out[mk - b0: mk - b0 + SR].mean(1))))
            elif b0 <= mk < b1:  # a janela de 1 s atravessa o bloco: mede só o pedaço deste bloco
                medido.append(round(db(out[mk - b0:].mean(1))))
        proc.stdin.write((np.clip(out, -1, 1) * 32767).astype(np.int16).tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        sys.exit("PAROU: o ffmpeg não gravou a trilha")
    musica = em.usadas[0]
    voltas = len(em.partes)
    C.gravar_json(os.path.join(C.SRC, v, "trilha.json"), dict(arquivo=f"{v}/trilha.wav", musica=musica, faixas=em.usadas,
                  emendas=voltas - 1, de_onde=de_onde, corteS=a.corte, vozMediaDb=round(float(voz_media), 1),
                  alvoDb=round(float(alvo), 1), abaixoDb=a.abaixo, nivelA4s=medido))
    fora = sum(1 for x in medido if abs(x - alvo) > 3 and x > -70)
    print(f"trilha: {', '.join(em.usadas)} ({de_onde}; {voltas} passada(s), {voltas - 1} emenda(s) com cruzamento de {CRUZA_S:g} s) · "
          f"voz {voz_media:.1f} dB · alvo {alvo:.1f} dB · {len(medido)} medidas a cada 4 s, {fora} fora de ±3 dB"
          + (f": {medido}" if len(medido) <= 30 else f" (primeiras: {medido[:15]})"))


if __name__ == "__main__":
    main()
