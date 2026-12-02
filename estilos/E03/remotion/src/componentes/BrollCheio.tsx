import React from 'react';
import {AbsoluteFill} from 'remotion';
import {MidiaCover, type MidiaProps} from './MidiaCover';
import {MovimentoBroll, type MovimentoProps} from './MovimentoBroll';

// ---- medidas (FICHA-DO-ESTILO §2, layout D) ----
/** B-roll em tela cheia 1080×1920, cover, sem o rosto; 2–2,5 s por plano */
const FUNDO = 'black';

export type BrollCheioProps = MidiaProps & {
  /** movimento do B-roll (push-in, deriva, saltos). Sem = parado */
  movimento?: Omit<MovimentoProps, 'children'>;
};

export const BrollCheio: React.FC<BrollCheioProps> = ({movimento, ...midia}) => {
  return (
    <AbsoluteFill style={{backgroundColor: FUNDO}}>
      {movimento ? (
        <MovimentoBroll {...movimento}>
          <MidiaCover {...midia} />
        </MovimentoBroll>
      ) : (
        <MidiaCover {...midia} />
      )}
    </AbsoluteFill>
  );
};
