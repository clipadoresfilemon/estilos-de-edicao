import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo} from 'remotion';

// Mídia (vídeo ou imagem) que preenche a caixa do pai em "cover".
// Usada pelo B-roll cheio, pela metade de cima da tela dividida e pela janela TV.

const EXTENSOES_IMAGEM = /\.(png|jpe?g|webp|gif|avif|svg)(\?.*)?$/i;

export type MidiaProps = {
  /** caminho já resolvido (staticFile(...) ou URL) */
  src: string;
  /** força o tipo; se faltar, decide pela extensão */
  tipo?: 'video' | 'imagem';
  /** frame do arquivo em que começa (só vídeo) */
  startFrom?: number;
  /** ponto de foco do cover, ex. '50% 30%' */
  foco?: string;
  muted?: boolean;
  volume?: number;
  /** velocidade do vídeo (0.75 = câmera lenta; padrão 1) */
  velocidade?: number;
  /** filtro CSS extra (ex. 'blur(6px)' para esconder rosto de terceiro) */
  filtroCss?: string;
};

export const ehImagem = (src: string, tipo?: 'video' | 'imagem') =>
  tipo ? tipo === 'imagem' : EXTENSOES_IMAGEM.test(src);

export const MidiaCover: React.FC<MidiaProps> = ({
  src,
  tipo,
  startFrom = 0,
  foco = '50% 50%',
  muted = true,
  volume,
  velocidade,
  filtroCss,
}) => {
  const estilo: React.CSSProperties = {
    width: '100%',
    height: '100%',
    objectFit: 'cover',
    objectPosition: foco,
    filter: filtroCss,
  };
  return (
    <AbsoluteFill style={{overflow: 'hidden'}}>
      {ehImagem(src, tipo) ? (
        <Img src={src} style={estilo} />
      ) : (
        <OffthreadVideo
          src={src}
          trimBefore={startFrom > 0 ? startFrom : undefined}
          muted={muted}
          volume={volume}
          playbackRate={velocidade}
          style={estilo}
        />
      )}
    </AbsoluteFill>
  );
};
