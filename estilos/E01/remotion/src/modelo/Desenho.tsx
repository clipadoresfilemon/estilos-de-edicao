// Animações em desenho do vídeo (1 a 2 no vídeo curto; no longo, ~1 a cada 2–3 min): traço branco de marcador que se
// desenha no tempo da fala, abaixo do rosto e acima da faixa que a interface dos apps de vídeo vertical cobre
// (y ~1300–1700). Cada vídeo troca só os dados de DESENHOS.
// Os tempos são em segundos do vídeo (os da transcrição). O desenho some nos últimos 0,25 s da janela.
//
// Exemplo (uma onda: "períodos onde você trabalha mais, períodos onde você descansa"):
//   { nome: "temporadas", deS: 15.9, ateS: 19.0, tracos: [
//       { d: "M 150 1560 C 230 1400 330 1400 410 1560 S 590 1720 670 1560", de: 16.1, ate: 17.4 },
//       { d: "M 670 1560 S 830 1400 910 1560", de: 17.4, ate: 18.5 } ] }
// Outros que funcionam: duas barras (alta e baixa) e uma seta descendo de uma para a outra ("larguei 15 mil para ganhar 5 mil");
// um gráfico com eixos, a reta da expectativa que apaga e a linha real que dispara ("não é linear… do nada você explode").
import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";

export type Traco = { d: string; de: number; ate: number; largura?: number };
export type DesenhoDados = { nome: string; deS: number; ateS: number; tracos: Traco[] };

export const DESENHOS: DesenhoDados[] = [];

const MARCADOR = Easing.bezier(0.3, 0.1, 0.2, 1); // a mão acelera no começo do traço e freia no fim
const k = (t: number, a: number, b: number, easing = MARCADOR) =>
  interpolate(t, [a, b], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing });

// traço que se desenha: pathLength=1 e o tracejado anda de 1 até 0
const Linha: React.FC<{ d: string; p: number; largura?: number }> = ({ d, p, largura = 9 }) =>
  p <= 0 ? null : (
    <path d={d} pathLength={1} fill="none" stroke="#FFFFFF" strokeWidth={largura} strokeLinecap="round" strokeLinejoin="round" strokeDasharray="1 1" strokeDashoffset={1 - p} />
  );

export const Desenho: React.FC<{ desenho: DesenhoDados }> = ({ desenho }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps + desenho.deS;
  const sai = k(t, desenho.ateS - 0.25, desenho.ateS, Easing.in(Easing.quad));
  return (
    <AbsoluteFill style={{ opacity: 1 - sai, filter: "drop-shadow(0 3px 6px rgba(0,0,0,0.55))" }}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0 }}>
        {desenho.tracos.map((tr, i) => (
          <Linha key={i} d={tr.d} p={k(t, tr.de, tr.ate)} largura={tr.largura} />
        ))}
      </svg>
    </AbsoluteFill>
  );
};
