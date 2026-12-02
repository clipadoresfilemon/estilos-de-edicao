import React from 'react';
import {AbsoluteFill} from 'remotion';
import {ALTURA, EMENDA_Y, LARGURA} from './constantes';
import {Flash} from './Flash';
import {MidiaCover, type MidiaProps} from './MidiaCover';
import {MovimentoBroll, type MovimentoProps} from './MovimentoBroll';
import {Rosto, type RostoProps} from './Rosto';

// ---- medidas (FICHA-DO-ESTILO §2, layout C) ----
/** emenda reta a 49,5 % da altura = 950 px; sem borda */
const EMENDA = EMENDA_Y;
export const ALTURA_BAIXO = ALTURA - EMENDA; // 970
/**
 * Rosto embaixo: recorte cabeça-e-ombros, mais fechado que o rosto cheio.
 * 1,9 px de saída por px do bruto (o rosto cheio aberto usa 1,78; o fechado, 2,04).
 */
export const ESCALA_ROSTO_DIVIDIDA = 1.6;
/** cabeça centrada em ~65–70 % da altura total → (0,675·1920 − 950) / 970 ≈ 0,36 da metade de baixo */
const CABECA_Y_NA_METADE = 0.42; // a 0,36 cortava a testa
// No modelo a altura da cabeça é calculada por plano (Modelo.tsx, posRostoDividida): topo do cabelo
// a ~70–100 px abaixo da emenda (FOLGA_CABELO). Este valor fica só como padrão para quem não passar cabecaY.

export type TelaDivididaProps = {
  /** B-roll de cima (vídeo ou imagem, cover) */
  broll: MidiaProps;
  /** movimento do B-roll (push-in, deriva, saltos). Sem = parado */
  movimento?: Omit<MovimentoProps, 'children' | 'largura' | 'altura'>;
  /** rosto de baixo (as props de caixa são preenchidas aqui) */
  rosto: Omit<RostoProps, 'largura' | 'altura' | 'cabecaY'> & {cabecaY?: number};
  /** liga o flash de 2 quadros na entrada (usar 1 vez por vídeo) */
  flash?: boolean;
};

export const TelaDividida: React.FC<TelaDivididaProps> = ({broll, movimento, rosto, flash = false}) => {
  const brollNode = movimento ? (
    <MovimentoBroll {...movimento} largura={LARGURA} altura={EMENDA}>
      <MidiaCover {...broll} />
    </MovimentoBroll>
  ) : (
    <MidiaCover {...broll} />
  );

  return (
    <AbsoluteFill style={{backgroundColor: 'black'}}>
      <div style={{position: 'absolute', left: 0, top: 0, width: LARGURA, height: EMENDA, overflow: 'hidden'}}>
        {brollNode}
      </div>
      <div
        style={{
          position: 'absolute',
          left: 0,
          top: EMENDA,
          width: LARGURA,
          height: ALTURA_BAIXO,
          overflow: 'hidden',
        }}
      >
        <Rosto
          escalaBase={ESCALA_ROSTO_DIVIDIDA}
          cabecaY={CABECA_Y_NA_METADE}
          {...rosto}
          largura={LARGURA}
          altura={ALTURA_BAIXO}
        />
      </div>
      {flash ? <Flash broll={brollNode} emenda={EMENDA} /> : null}
    </AbsoluteFill>
  );
};
