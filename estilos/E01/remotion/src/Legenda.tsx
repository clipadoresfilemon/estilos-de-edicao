// Texto em blocos de ~3 linhas empilhadas: linhas na fonte reta (Inter Tight Bold) e 1 palavra em destaque
// na serifada itálica (Instrument Serif), grande. Cada palavra aparece quando é falada.
// A linha do tempo vem de src/VideoN/texto.json (gerado por ferramentas/texto.py; pode ser editado à mão).
import React, { useMemo } from "react";
import { AbsoluteFill, Easing, interpolate, Sequence, useCurrentFrame, useVideoConfig } from "remotion";
import { E01 } from "./estilo-e01";

// pequena = palavra de ligação ("o", "de", "por", "é") que entra pequena no espaço ao lado da palavra grande, na mesma linha
// dx, dy, escala: ajuste fino da palavra dentro da linha (usado nas palavras de uma linha com pequena encaixada)
type Palavra = { t: string; s: number; e: number; pequena?: boolean; dx?: number; dy?: number; escala?: number };
// x, y (px) e escala: ajuste fino da linha inteira (encaixe do conjunto, acertado no Studio ou calculado)
// sombra: a palavra da frente ganha uma sombra mínima no alto, quando a reta passa por cima de uma letra alta dela
type Linha = { destaque: boolean; palavras: Palavra[]; x?: number; y?: number; escala?: number; sombra?: boolean };
// branco: bloco branco (frase inteira, texto escuro); centroY: altura do conjunto na tela
export type Bloco = { linhas: Linha[]; branco?: boolean; centroY?: number };
// Linha do tempo do texto: combinação (bloco, só no início e nos destaques) ou legenda de uma palavra
// centroY (palavra): altura própria, quando o rosto está baixo e o texto precisa descer (legenda nunca no rosto)
export type Elemento = { tipo: "bloco"; bloco: Bloco } | { tipo: "palavra"; p: Palavra; centroY?: number };

// Letra reta: 70 px na fonte (a escala de cada linha leva aos 77–93 px visíveis das combinações)
const TAMANHO_RETA = 70;
const LARGURA_MAX = 940; // px úteis dentro do quadro de 1080
const SOBRA_FIM_S = 0.4; // quanto o bloco fica na tela depois da última palavra (se o próximo não entrar antes)
const MUITOS_TEXTOS = 400; // acima disso (vídeo longo), só os textos em volta do quadro entram na árvore
const ANTES_S = 2; // monta cada texto até 2 s antes de entrar (o mesmo premount do remotion.config.ts)

const tamanhoDestaque = (texto: string) =>
  // Instrument Serif itálica ≈ 0,42 em por letra; reduz se a palavra não couber
  Math.min(E01.estilos.destaque.tamanho, LARGURA_MAX / (Math.max(texto.length, 1) * 0.42));

// Entrada das palavras (regra do estilo):
// as retas vêm da lateral, a de destaque vem de baixo para cima; as duas com blur forte que some
// e freio suave (começa rápido e vai diminuindo).
export const ENTRADA = {
  normal: { duracaoS: 0.5, desfoquePx: 12, x: -70, y: 0 }, // da esquerda para o lugar
  destaque: { duracaoS: 0.65, desfoquePx: 18, x: 0, y: 70 }, // de baixo para cima
};
export const FREIO = Easing.bezier(0.16, 1, 0.3, 1); // rápido no começo, desacelerando até parar

type Entrada = (typeof ENTRADA)["normal"];

const useEntrada = (p: Palavra, tempoBloco: number, e: Entrada) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  // em quadros inteiros (o bloco começa no quadro da 1ª palavra, arredondado para baixo)
  const inicio = Math.floor(p.s * fps) - Math.round(tempoBloco * fps);
  return interpolate(frame, [inicio, inicio + e.duracaoS * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: FREIO,
  });
};

const estiloEntrada = (t: number, e: Entrada): React.CSSProperties => ({
  display: "inline-block",
  // a opacidade chega antes do movimento terminar, para o fim do freio ficar visível
  opacity: Math.min(1, t * 1.6),
  filter: t < 1 ? `blur(${(1 - t) * e.desfoquePx}px)` : undefined,
  transform: `translate(${(1 - t) * e.x}px, ${(1 - t) * e.y}px)`,
});

const PalavraNormal: React.FC<{ p: Palavra; tempoBloco: number }> = ({ p, tempoBloco }) => {
  const t = useEntrada(p, tempoBloco, ENTRADA.normal);
  return <span style={estiloEntrada(t, ENTRADA.normal)}>{p.t}</span>;
};

const PalavraDestaque: React.FC<{ p: Palavra; tempoBloco: number }> = ({ p, tempoBloco }) => {
  const t = useEntrada(p, tempoBloco, ENTRADA.destaque);
  return <span style={estiloEntrada(t, ENTRADA.destaque)}>{p.t}</span>;
};

export const BlocoTexto: React.FC<{ bloco: Bloco; tempoBloco: number; centroY: number; cor?: string }> = ({
  bloco,
  tempoBloco,
  centroY,
  cor = E01.cores.branco,
}) => {
  return (
    <AbsoluteFill>
      <div
        style={{
          position: "absolute",
          left: (E01.largura - LARGURA_MAX) / 2,
          width: LARGURA_MAX,
          top: bloco.centroY ?? centroY,
          transform: "translateY(-50%)",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          color: cor,
          textAlign: "center",
        }}
      >
        {bloco.linhas.map((linha, i) =>
          linha.destaque ? (
            <div
              key={i}
              style={{
                fontFamily: E01.fontes.serifa,
                fontStyle: "italic",
                fontWeight: 400,
                fontSize: tamanhoDestaque(linha.palavras.filter((p) => !p.pequena).map((p) => p.t).join(" ")),
                lineHeight: 0.8,
                letterSpacing: "-0.01em",
                margin: "0.04em 0 0.12em", // a serifada encosta na linha de cima, como na referência
                translate: `${linha.x ?? 0}px ${linha.y ?? 0}px`,
                scale: String(linha.escala ?? 1),
                // sombra mínima para cima, só para separar da reta que passa por cima (regra do estilo)
                // no bloco branco (texto escuro) a sombra é clara, para separar sem sujar o branco
                textShadow: linha.sombra
                  ? cor === E01.cores.branco
                    ? "0 -0.05em 0.1em rgba(0,0,0,0.55)"
                    : "0 -0.05em 0.1em rgba(254,254,254,0.95)"
                  : undefined,
              }}
            >
              <div style={{ display: "flex", alignItems: "baseline", justifyContent: "center", gap: "0.2em" }}>
                {linha.palavras.map((p, k) =>
                  p.pequena ? (
                    // ligação ("de", "no", "do", "você"): pequena, na mesma fonte da grande (regra do estilo),
                    // encaixada no meio da altura, no espaço à esquerda da grande, sem sair da ordem de leitura
                    <div
                      key={k}
                      style={{
                        fontSize: "0.42em",
                        lineHeight: 1,
                        alignSelf: "center",
                        marginRight: "-0.3em",
                        marginTop: "0.25em",
                        translate: `${p.dx ?? 0}px ${p.dy ?? 0}px`,
                        scale: String(p.escala ?? 1),
                      }}
                    >
                      <PalavraNormal p={p} tempoBloco={tempoBloco} />
                    </div>
                  ) : (
                    <div key={k} style={{ translate: `${p.dx ?? 0}px ${p.dy ?? 0}px`, scale: String(p.escala ?? 1) }}>
                      <PalavraDestaque p={p} tempoBloco={tempoBloco} />
                    </div>
                  ),
                )}
              </div>
            </div>
          ) : (
            <div
              key={i}
              style={{
                fontFamily: E01.fontes.sans,
                fontWeight: 700,
                fontSize: TAMANHO_RETA,
                lineHeight: 1.0,
                letterSpacing: "-0.02em",
                display: "flex",
                gap: "0.32em",
                translate: `${linha.x ?? 0}px ${linha.y ?? 0}px`,
                scale: String(linha.escala ?? 1),
              }}
            >
              {linha.palavras.map((p, k) => (
                <PalavraNormal key={k} p={p} tempoBloco={tempoBloco} />
              ))}
            </div>
          ),
        )}
      </div>
    </AbsoluteFill>
  );
};

// Legenda de uma palavra: centralizada, sem animação; fica até a próxima entrar (sem buraco, sem piscar)
const PalavraSolta: React.FC<{ p: Palavra; centroY: number; cor?: string }> = ({ p, centroY, cor = E01.cores.branco }) => (
  <AbsoluteFill>
    <div
      style={{
        position: "absolute",
        left: 0,
        width: E01.largura,
        top: centroY,
        transform: "translateY(-50%)",
        textAlign: "center",
        color: cor,
        fontFamily: E01.fontes.sans,
        fontWeight: 700,
        fontSize: TAMANHO_RETA,
        lineHeight: 1,
        letterSpacing: "-0.02em",
      }}
    >
      {p.t}
    </div>
  </AbsoluteFill>
);

const inicioDe = (el: Elemento) => (el.tipo === "palavra" ? el.p : el.bloco.linhas[0].palavras[0]).s;
const fimDe = (el: Elemento) => {
  if (el.tipo === "palavra") return el.p.e;
  const ult = el.bloco.linhas[el.bloco.linhas.length - 1].palavras;
  return ult[ult.length - 1].e;
};

// corEscura: trecho em que o texto sai escuro (opcional)
export const Legenda: React.FC<{
  elementos: Elemento[];
  centroY: number;
  corEscura?: { deS: number; ateS: number; cor: string };
}> = ({ elementos, centroY, corEscura }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const corDe = (el: Elemento) => {
    const ini = inicioDe(el);
    return corEscura && ini >= corEscura.deS && ini < corEscura.ateS ? corEscura.cor : E01.cores.branco;
  };
  // janela de cada texto em quadros: cada um fica até o próximo entrar; o último sai 0,4 s depois da última palavra
  const janelas = useMemo(
    () =>
      elementos.map((el, i) => {
        const prox = elementos[i + 1];
        const fimS = prox ? inicioDe(prox) : fimDe(el) + SOBRA_FIM_S;
        return { de: Math.floor(inicioDe(el) * fps), ate: Math.min(Math.floor(fimS * fps), durationInFrames) };
      }),
    [elementos, fps, durationInFrames],
  );
  // Vídeo longo tem milhares de palavras: só entram no quadro os textos em volta dele (busca binária; os fins crescem
  // junto com os inícios), em vez de milhares de <Sequence> a cada quadro. Vídeo curto: todos (a linha do tempo do
  // Studio mostra cada palavra).
  let lo = 0;
  let hi = janelas.length;
  while (lo < hi) {
    const m = (lo + hi) >> 1;
    if (janelas[m].ate <= frame) lo = m + 1;
    else hi = m;
  }
  const perto: number[] = [];
  for (let i = lo; i < janelas.length && janelas[i].de <= frame + ANTES_S * fps; i++) perto.push(i);
  const lista = janelas.length > MUITOS_TEXTOS ? perto : janelas.map((_, i) => i);
  return (
    <>
      {lista.map((i) => {
        const el = elementos[i];
        const { de, ate } = janelas[i];
        if (ate <= de) return null;
        if (el.tipo === "bloco" && el.bloco.branco) return null; // desenhado em BlocosBrancos (Hook.tsx)
        return (
          <Sequence key={i} from={de} durationInFrames={ate - de} name={el.tipo === "bloco" ? `combinação ${i + 1}` : el.p.t} layout="none">
            {el.tipo === "bloco" ? (
              <BlocoTexto bloco={el.bloco} tempoBloco={de / fps} centroY={centroY} cor={corDe(el)} />
            ) : (
              <PalavraSolta p={el.p} centroY={el.centroY ?? centroY} cor={corDe(el)} />
            )}
          </Sequence>
        );
      })}
    </>
  );
};
