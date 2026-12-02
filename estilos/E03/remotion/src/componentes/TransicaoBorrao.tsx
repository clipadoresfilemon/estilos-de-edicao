import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';

// ---- medidas (regra do estilo: borrão de 8 quadros) ----
/** 8 quadros no total, cortando no meio: 4 de saída do anterior + 4 de entrada do novo */
export const BORRAO_QUADROS = 8;
const METADE = BORRAO_QUADROS / 2;
/** plano novo: zoom 1,15→1,0 e blur 24→0 px */
const ENTRADA_ZOOM: [number, number] = [1.15, 1.0];
const ENTRADA_BLUR: [number, number] = [24, 0];
/** plano anterior: blur 0→24 px e zoom 1,0→1,08 */
const SAIDA_ZOOM: [number, number] = [1.0, 1.08];
const SAIDA_BLUR: [number, number] = [0, 24];

const CLAMP = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

export type TransicaoBorraoProps = {
  /** borrão nos 4 primeiros quadros da Sequence (o plano entra). Padrão true */
  entrada?: boolean;
  /** borrão nos 4 últimos quadros da Sequence (o plano sai). Padrão false */
  saida?: boolean;
  /** quadros de cada metade (padrão 4 → 8 no total) */
  metade?: number;
  children: React.ReactNode;
};

/**
 * Envolve o CONTEÚDO de um plano (dentro da <Sequence> dele).
 * O corte é a própria fronteira entre as duas Sequences:
 *   <Sequence from={0} durationInFrames={90}><TransicaoBorrao entrada={false} saida><A/></TransicaoBorrao></Sequence>
 *   <Sequence from={90} durationInFrames={60}><TransicaoBorrao><B/></TransicaoBorrao></Sequence>
 * Não envolva a legenda: ela fica numa camada acima, sem borrão.
 */
export const TransicaoBorrao: React.FC<TransicaoBorraoProps> = ({
  entrada = true,
  saida = false,
  metade = METADE,
  children,
}) => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();

  let zoom = 1;
  let blur = 0;
  if (entrada && frame < metade) {
    // começa já borrado (24) e chega limpo no último quadro da metade
    zoom = interpolate(frame, [0, metade], ENTRADA_ZOOM, CLAMP);
    blur = interpolate(frame, [0, metade], ENTRADA_BLUR, CLAMP);
  } else if (saida && frame >= durationInFrames - metade) {
    // termina no máximo do borrão no último quadro antes do corte
    const t = frame - (durationInFrames - metade) + 1;
    zoom = interpolate(t, [0, metade], SAIDA_ZOOM, CLAMP);
    blur = interpolate(t, [0, metade], SAIDA_BLUR, CLAMP);
  }

  // Mesma árvore em todos os quadros (não remonta o vídeo quando o borrão acaba).
  return (
    <AbsoluteFill style={{overflow: 'hidden'}}>
      <AbsoluteFill
        style={{
          transform: zoom !== 1 ? `scale(${zoom})` : undefined,
          transformOrigin: '50% 50%',
          filter: blur > 0 ? `blur(${blur}px)` : undefined,
        }}
      >
        {children}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
