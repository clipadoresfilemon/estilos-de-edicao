import React from 'react';
import {AbsoluteFill, Img} from 'remotion';
import {ALTURA, LARGURA} from './constantes';

// ---- medidas (FICHA-DO-ESTILO §8) ----
/** ~78 % da largura, centrada */
const LARGURA_FAIXA = Math.round(LARGURA * 0.78); // 842
/** topo logo abaixo da legenda: ~51 % da altura (padrão; o modelo passa `topo` quando a legenda desce para o peito) */
const TOPO = Math.round(ALTURA * 0.51); // 979
/** versão em texto: caixa branca, texto preto sem serifa em negrito, 2 linhas */
const FUNDO_TEXTO = '#FFFFFF';
const COR_TEXTO = '#000000';
const TAMANHO_TEXTO = 40;
const ENTRELINHA = 1.18;
const PADDING = '22px 30px';
// Fontes sem serifa comuns (Liberation/DejaVu no Linux, Arial no Mac).
const FONTE_TEXTO = "'Liberation Sans', Arial, Helvetica, 'DejaVu Sans', sans-serif";

export type MancheteProps =
  | {/** PNG pronto (staticFile(...)) */ imagem: string; texto?: undefined; topo?: number}
  | {imagem?: undefined; /** texto da manchete (2 linhas) */ texto: string; topo?: number};

/** Entra e sai seca: aparece o tempo todo em que a Sequence dela está ativa. */
export const Manchete: React.FC<MancheteProps> = ({imagem, texto, topo = TOPO}) => {
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div
        style={{
          position: 'absolute',
          top: topo,
          left: (LARGURA - LARGURA_FAIXA) / 2,
          width: LARGURA_FAIXA,
        }}
      >
        {imagem ? (
          <Img src={imagem} style={{width: '100%', height: 'auto', display: 'block'}} />
        ) : (
          <div
            style={{
              backgroundColor: FUNDO_TEXTO,
              color: COR_TEXTO,
              fontFamily: FONTE_TEXTO,
              fontWeight: 700,
              fontSize: TAMANHO_TEXTO,
              lineHeight: ENTRELINHA,
              padding: PADDING,
              display: '-webkit-box',
              WebkitLineClamp: 2,
              WebkitBoxOrient: 'vertical',
              overflow: 'hidden',
            }}
          >
            {texto}
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};
