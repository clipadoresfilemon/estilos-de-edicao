import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {ALTURA, CURVA_ZOOM, LARGURA} from './constantes';

// ---- medidas (FICHA-DO-ESTILO §5) ----
/** push-in: entre 10 % e 40 % no tempo do plano */
const PUSH_IN_MIN = 0;
const PUSH_IN_MAX = 0.4;
/** rotação/deriva leve: até 3° */
const ROTACAO_MAX = 3;
/** saltos de zoom: ~30–50 % a cada ~0,6–1,3 s (18–39 quadros a 30 fps) */
const SALTO_FATOR_PADRAO = 1.35;
const SALTO_CADA_PADRAO = 24;

export type MovimentoProps = {
  /** push-in no tempo do plano (0.1–0.4), na curva CURVA_ZOOM (rápido no começo, quase parando no fim). 0 = sem */
  pushIn?: number;
  /** rotação em graus, de -rotacao/2 a +rotacao/2 no tempo do plano (até 3) */
  rotacao?: number;
  /** deriva horizontal total em px, de -deriva/2 a +deriva/2 */
  deriva?: number;
  /** saltos de zoom secos alternando aberto/fechado */
  saltos?: {cada?: number; fator?: number};
  /** caixa onde o B-roll está (para calcular a sobra que esconde as bordas) */
  largura?: number;
  altura?: number;
  children: React.ReactNode;
};

export const MovimentoBroll: React.FC<MovimentoProps> = ({
  pushIn = 0.2,
  rotacao = 0,
  deriva = 0,
  saltos,
  largura = LARGURA,
  altura = ALTURA,
  children,
}) => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const p = durationInFrames > 1 ? Math.min(1, frame / (durationInFrames - 1)) : 0;

  const push = clamp(pushIn, PUSH_IN_MIN, PUSH_IN_MAX);
  const rot = clamp(rotacao, -ROTACAO_MAX, ROTACAO_MAX);
  const anguloAgora = -rot / 2 + rot * p;
  const xAgora = -deriva / 2 + deriva * p;

  // Sobra mínima para a rotação e a deriva não mostrarem borda.
  const th = (Math.abs(rot / 2) * Math.PI) / 180;
  const razao = Math.max(largura / altura, altura / largura);
  const sobra = Math.cos(th) + razao * Math.sin(th) + Math.abs(deriva) / largura;

  // zoom nunca linear: a maior parte do push-in acontece no começo do plano (CURVA_ZOOM)
  let s = Math.max(1, sobra) * (1 + push * CURVA_ZOOM(p));
  if (saltos) {
    const cada = saltos.cada ?? SALTO_CADA_PADRAO;
    const fator = saltos.fator ?? SALTO_FATOR_PADRAO;
    if (Math.floor(frame / cada) % 2 === 1) s *= fator;
  }

  return (
    <AbsoluteFill style={{overflow: 'hidden'}}>
      <AbsoluteFill
        style={{
          transform: `translateX(${xAgora}px) rotate(${anguloAgora}deg) scale(${s})`,
          transformOrigin: '50% 50%',
        }}
      >
        {children}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const clamp = (v: number, min: number, max: number) => Math.min(max, Math.max(min, v));
