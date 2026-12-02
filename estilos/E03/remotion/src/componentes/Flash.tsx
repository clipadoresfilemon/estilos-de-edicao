import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {ALTURA, EMENDA_Y} from './constantes';

// ---- medidas (FICHA-DO-ESTILO §3, visto quadro a quadro) ----
/** 2 quadros (~67 ms a 30 fps); no 3º some */
export const FLASH_QUADROS = 2;
/** metade de cima superexposta, quase branca */
const CIMA_BRILHO = 2.6;
const CIMA_SATURACAO = 0.35;
const CIMA_BRANCO = 0.55;
/** véu claro e meio transparente do B-roll sobre o rosto */
const BAIXO_OPACIDADE_BROLL = 0.45;
const BAIXO_BRILHO = 1.7;
const BAIXO_BRANCO = 0.2;

export type FlashProps = {
  /** o mesmo B-roll da metade de cima (mesmo startFrom e movimento) */
  broll: React.ReactNode;
  /** altura da emenda em px (padrão 950) */
  emenda?: number;
  /** quantos quadros dura (padrão 2) */
  quadros?: number;
};

/**
 * Camada que vai POR CIMA da tela dividida, no começo da Sequence dela.
 * Nos 2 primeiros quadros: cima superexposta (quase branca) e véu claro do B-roll
 * sobre o rosto. Do 3º quadro em diante não desenha nada.
 */
export const Flash: React.FC<FlashProps> = ({broll, emenda = EMENDA_Y, quadros = FLASH_QUADROS}) => {
  const frame = useCurrentFrame();
  if (frame < 0 || frame >= quadros) return null;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {/* metade de cima: o B-roll estourado + branco por cima */}
      <div style={{position: 'absolute', left: 0, top: 0, right: 0, height: emenda, overflow: 'hidden'}}>
        <AbsoluteFill style={{filter: `brightness(${CIMA_BRILHO}) saturate(${CIMA_SATURACAO})`}}>
          {broll}
        </AbsoluteFill>
        <AbsoluteFill style={{backgroundColor: `rgba(255,255,255,${CIMA_BRANCO})`}} />
      </div>
      {/* metade de baixo: o B-roll claro e meio transparente sobre o rosto */}
      <div
        style={{
          position: 'absolute',
          left: 0,
          top: emenda,
          right: 0,
          height: ALTURA - emenda,
          overflow: 'hidden',
        }}
      >
        <AbsoluteFill style={{opacity: BAIXO_OPACIDADE_BROLL, filter: `brightness(${BAIXO_BRILHO})`}}>
          {broll}
        </AbsoluteFill>
        <AbsoluteFill style={{backgroundColor: `rgba(255,255,255,${BAIXO_BRANCO})`}} />
      </div>
    </AbsoluteFill>
  );
};
