import React from 'react';
import {AbsoluteFill} from 'remotion';
import {ALTURA, LARGURA} from './constantes';
import {MidiaCover, type MidiaProps} from './MidiaCover';

// ---- medidas (FICHA-DO-ESTILO §2, layout E) ----
/** quadro centrado: 13–87 % da largura × 28–72 % da altura */
const ESQ = 0.13;
const DIR = 0.87;
const TOPO = 0.28;
const BASE = 0.72;
const QX = Math.round(LARGURA * ESQ); // 140
const QY = Math.round(ALTURA * TOPO); // 538
const QL = Math.round(LARGURA * (DIR - ESQ)); // 799
const QA = Math.round(ALTURA * (BASE - TOPO)); // 845
/** cantos bem arredondados */
const RAIO = 70;
/** borda mole: o quadro se desfaz no preto */
const BORDA_MOLE_PX = 6;
/** vinheta escura forte nas bordas (sombra interna) */
const VINHETA = 'inset 0 0 120px 50px rgba(0,0,0,0.95), inset 0 0 300px 110px rgba(0,0,0,0.6)';
const FUNDO = '#000';

export type JanelaTVProps = {
  /** um vídeo/imagem só; ou use children para os planos internos que trocam rápido */
  midia?: MidiaProps;
  /** conteúdo do quadro (ex. várias <Sequence> com <MidiaCover>) */
  children?: React.ReactNode;
};

export const JanelaTV: React.FC<JanelaTVProps> = ({midia, children}) => {
  return (
    <AbsoluteFill style={{backgroundColor: FUNDO}}>
      <div
        style={{
          position: 'absolute',
          left: QX,
          top: QY,
          width: QL,
          height: QA,
          borderRadius: RAIO,
          overflow: 'hidden',
          filter: `blur(${BORDA_MOLE_PX / 6}px)`,
          // borda mole: a máscara apaga as beiradas aos poucos
          WebkitMaskImage: mascaraBorda(),
          maskImage: mascaraBorda(),
          WebkitMaskComposite: 'source-in',
          maskComposite: 'intersect',
        }}
      >
        {midia ? <MidiaCover {...midia} /> : null}
        {children}
        <AbsoluteFill style={{boxShadow: VINHETA, borderRadius: RAIO}} />
      </div>
    </AbsoluteFill>
  );
};

// Duas rampas lineares cruzadas (horizontal × vertical) que somem nas bordas.
const mascaraBorda = () => {
  const b = BORDA_MOLE_PX * 3;
  const h = `linear-gradient(to right, transparent 0px, black ${b}px, black calc(100% - ${b}px), transparent 100%)`;
  const v = `linear-gradient(to bottom, transparent 0px, black ${b}px, black calc(100% - ${b}px), transparent 100%)`;
  return `${h}, ${v}`;
};
