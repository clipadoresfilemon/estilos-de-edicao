// Filtro do ROSTO no E03: o look da referência (quente, escuro, low-key, sombras fundas, leve vinheta).
// Só recursos que renderizam igual no Chrome headless do Remotion: filtro SVG (feColorMatrix + feComponentTransfer
// em espaço sRGB) e camadas CSS (radial-gradient) por cima. Nada de Mac.
//
// Ordem: 1) saturação um pouco abaixo (tira o vermelho gritante da parede);
//        2) curva por canal: "pé" que afunda as sombras, "ombro" que segura o branco da blusa, gama/ganho por canal
//           (R > G > B = quente), e um levantar quente dos pretos (pretos marrom-avermelhados, não neutros);
//        3) vinheta escura centrada na cabeça;  4) opcional: escurecer mais o fundo em volta da cabeça.
// v2: mais contraste, preto de verdade, sem levantar os pretos (a v1 ficou leitosa).
// Os valores foram simulados em Python sobre quadros de um vídeo de estúdio quente.
// O modelo NÃO aplica este filtro no rosto (regra do estilo: o rosto é o bruto, ou a cor por recorte opcional);
// o arquivo fica pela matrizSaturacao, usada no FiltroBroll.
import React, { useId } from "react";
import { AbsoluteFill } from "remotion";

export const ROSTO = {
  saturacao: 1.0, // 1 = original
  pe: 0.05, // tudo abaixo de 10 % vira preto antes da curva
  joelho: 0.8, // acima de 60 % a luz é comprimida (o branco da blusa não estoura)
  inclinacaoOmbro: 0.6, // quanto sobra acima do joelho
  gama: [1.45, 1.7, 2.0] as [number, number, number], // R, G, B (>1 escurece os meios-tons)
  ganho: [1.0, 0.82, 0.64] as [number, number, number], // R, G, B (o teto de cada canal: puxa para o laranja)
  levantarPretos: [0.015, 0.006, 0.003] as [number, number, number], // pretos quentes
  vinheta: 0.7, // opacidade do preto na borda
  vinhetaRaio: [75, 62] as [number, number], // raio da elipse, % da largura e da altura
  vinhetaInicio: 45, // % do raio onde a vinheta começa
  pontosDaCurva: 17,
};

const LUMA = [0.2126, 0.7152, 0.0722];

/** Matriz 4x5 do feColorMatrix para saturação s (coeficientes Rec.709, em sRGB). */
export const matrizSaturacao = (s: number): string => {
  const [r, g, b] = LUMA;
  const m = [
    [r + (1 - r) * s, g - g * s, b - b * s],
    [r - r * s, g + (1 - g) * s, b - b * s],
    [r - r * s, g - g * s, b + (1 - b) * s],
  ];
  return [...m.map((l) => [...l, 0, 0]), [0, 0, 0, 1, 0]]
    .flat()
    .map((v) => +v.toFixed(5))
    .join(" ");
};

/** Valor da curva do canal c (0=R,1=G,2=B) para a entrada x (0..1). */
export const curvaRosto = (x: number, c: number, p = ROSTO): number => {
  let v = Math.min(Math.max((x - p.pe) / (1 - p.pe), 0), 1);
  v = v < p.joelho ? v : p.joelho + (v - p.joelho) * p.inclinacaoOmbro;
  v = p.ganho[c] * Math.pow(v, p.gama[c]);
  v = v + p.levantarPretos[c] * (1 - v);
  return Math.min(Math.max(v, 0), 1);
};

/** tableValues do feFuncR/G/B; intensidade 0 = sem filtro, 1 = filtro cheio. */
export const tabelaRosto = (c: number, intensidade = 1, p = ROSTO): string =>
  Array.from({ length: p.pontosDaCurva }, (_, i) => {
    const x = i / (p.pontosDaCurva - 1);
    return +(x + (curvaRosto(x, c, p) - x) * intensidade).toFixed(4);
  }).join(" ");

export type FiltroRostoProps = {
  children: React.ReactNode;
  /** 0..1 — mistura entre o original e o look (padrão 1). */
  intensidade?: number;
  /** 0..1 — opacidade do preto na borda da vinheta (padrão 0,55). */
  vinheta?: number;
  /** Centro da vinheta em % da área (onde está a cabeça na tela). Padrão 50 % / 33 %. */
  centroX?: number;
  centroY?: number;
  /** 0..1 — escurece mais o que está longe da cabeça (fundo e cantos). Padrão 0 (desligado). */
  escurecerFundo?: number;
  style?: React.CSSProperties;
};

export const FiltroRosto: React.FC<FiltroRostoProps> = ({
  children,
  intensidade = 1,
  vinheta = ROSTO.vinheta,
  centroX = 50,
  centroY = 33,
  escurecerFundo = 0,
  style,
}) => {
  const id = "filtro-rosto-" + useId().replace(/[^a-zA-Z0-9_-]/g, "");
  const sat = 1 + (ROSTO.saturacao - 1) * intensidade;
  const [rx, ry] = ROSTO.vinhetaRaio;
  return (
    <AbsoluteFill style={{ overflow: "hidden", ...style }}>
      <svg width={0} height={0} style={{ position: "absolute" }} aria-hidden>
        <defs>
          <filter id={id} colorInterpolationFilters="sRGB" x="0" y="0" width="100%" height="100%">
            <feColorMatrix type="matrix" values={matrizSaturacao(sat)} />
            <feComponentTransfer>
              <feFuncR type="table" tableValues={tabelaRosto(0, intensidade)} />
              <feFuncG type="table" tableValues={tabelaRosto(1, intensidade)} />
              <feFuncB type="table" tableValues={tabelaRosto(2, intensidade)} />
            </feComponentTransfer>
          </filter>
        </defs>
      </svg>
      <AbsoluteFill style={{ filter: `url(#${id})` }}>{children}</AbsoluteFill>
      {vinheta > 0 ? (
        <AbsoluteFill
          style={{
            background: `radial-gradient(ellipse ${rx}% ${ry}% at ${centroX}% ${centroY}%, rgba(0,0,0,0) ${ROSTO.vinhetaInicio}%, rgba(0,0,0,${vinheta * intensidade}) 100%)`,
            pointerEvents: "none",
          }}
        />
      ) : null}
      {escurecerFundo > 0 ? (
        <AbsoluteFill
          style={{
            background: `radial-gradient(ellipse 34% 22% at ${centroX}% ${centroY}%, rgba(12,5,3,0) 55%, rgba(12,5,3,${0.6 * escurecerFundo}) 100%)`,
            pointerEvents: "none",
          }}
        />
      ) : null}
    </AbsoluteFill>
  );
};
