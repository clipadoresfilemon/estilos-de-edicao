import React from 'react';
import {AbsoluteFill, Img, random, useCurrentFrame} from 'remotion';
import {ALTURA, LARGURA} from './constantes';

// ---- medidas (FICHA-DO-ESTILO §2, layout F) ----
/** colagem: um ou dois prints novos a cada ~125 ms = 4 quadros */
const COLAGEM_CADA = 4;
/** largura de cada print na colagem: 35–45 % da largura */
const COLAGEM_LARG_MIN = 0.35;
const COLAGEM_LARG_MAX = 0.45;
/** centro dos prints na colagem: espalhados por quase toda a tela */
const COLAGEM_X = [0.2, 0.8] as const;
const COLAGEM_Y = [0.14, 0.86] as const;
/** par: um em cima (22–45 % da altura) e um embaixo (53–78 %), vão no meio para a legenda */
const PAR_CIMA = [0.22, 0.45] as const;
const PAR_BAIXO = [0.53, 0.78] as const;
const PAR_LARG_MAX = 0.82;
/** cada par fica ~1,4 s e troca por corte */
const PAR_QUADROS_PADRAO = 42;
const SOMBRA_PRINT = '0 10px 30px rgba(0,0,0,0.55)';
const RAIO_PRINT = 14;

export type PrintsSobreRostoProps = {
  /** o fundo (o rosto P&B borrado e escurecido, feito por outro componente) */
  fundo: React.ReactNode;
  /** caminhos já resolvidos (staticFile(...)) */
  prints: string[];
  modo: 'colagem' | 'par';
  /** colagem: quadros entre levas (padrão 4) */
  cada?: number;
  /** par: quadros por par (padrão 42 ≈ 1,4 s); prints [0,1], depois [2,3]… */
  quadrosPorPar?: number;
  /** semente do sorteio das posições (muda a colagem) */
  semente?: string;
};

export const PrintsSobreRosto: React.FC<PrintsSobreRostoProps> = ({
  fundo,
  prints,
  modo,
  cada = COLAGEM_CADA,
  quadrosPorPar = PAR_QUADROS_PADRAO,
  semente = 'prints',
}) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{backgroundColor: 'black'}}>
      <AbsoluteFill>{fundo}</AbsoluteFill>
      {prints.length === 0 ? null : modo === 'colagem' ? (
        <Colagem frame={frame} prints={prints} cada={cada} semente={semente} />
      ) : (
        <Par frame={frame} prints={prints} quadrosPorPar={quadrosPorPar} />
      )}
    </AbsoluteFill>
  );
};

const Colagem: React.FC<{frame: number; prints: string[]; cada: number; semente: string}> = ({
  frame,
  prints,
  cada,
  semente,
}) => {
  const levas = Math.floor(Math.max(0, frame) / cada) + 1;
  const itens: {src: string; x: number; y: number; w: number; chave: string}[] = [];
  let n = 0;
  for (let i = 0; i < levas; i++) {
    const quantos = random(`${semente}-q-${i}`) > 0.5 ? 2 : 1;
    for (let k = 0; k < quantos; k++) {
      const chave = `${semente}-${i}-${k}`;
      itens.push({
        src: prints[n % prints.length],
        x: lerp(COLAGEM_X, random(`${chave}-x`)) * LARGURA,
        y: lerp(COLAGEM_Y, random(`${chave}-y`)) * ALTURA,
        w: lerp([COLAGEM_LARG_MIN, COLAGEM_LARG_MAX], random(`${chave}-w`)) * LARGURA,
        chave,
      });
      n++;
    }
  }
  return (
    <AbsoluteFill>
      {itens.map((it) => (
        <Img
          key={it.chave}
          src={it.src}
          style={{
            position: 'absolute',
            left: it.x,
            top: it.y,
            width: it.w,
            height: 'auto',
            transform: 'translate(-50%, -50%)',
            borderRadius: RAIO_PRINT,
            boxShadow: SOMBRA_PRINT,
          }}
        />
      ))}
    </AbsoluteFill>
  );
};

const Par: React.FC<{frame: number; prints: string[]; quadrosPorPar: number}> = ({
  frame,
  prints,
  quadrosPorPar,
}) => {
  const pares = Math.max(1, Math.ceil(prints.length / 2));
  const i = Math.floor(Math.max(0, frame) / quadrosPorPar) % pares;
  const cima = prints[(i * 2) % prints.length];
  const baixo = prints[(i * 2 + 1) % prints.length];
  return (
    <AbsoluteFill>
      <Caixa faixa={PAR_CIMA} src={cima} />
      <Caixa faixa={PAR_BAIXO} src={baixo} />
    </AbsoluteFill>
  );
};

const Caixa: React.FC<{faixa: readonly [number, number]; src: string}> = ({faixa, src}) => {
  const top = faixa[0] * ALTURA;
  const altura = (faixa[1] - faixa[0]) * ALTURA;
  return (
    <div
      style={{
        position: 'absolute',
        left: 0,
        right: 0,
        top,
        height: altura,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
      }}
    >
      <Img
        src={src}
        style={{
          maxWidth: PAR_LARG_MAX * LARGURA,
          maxHeight: altura,
          objectFit: 'contain',
          borderRadius: RAIO_PRINT,
          boxShadow: SOMBRA_PRINT,
        }}
      />
    </div>
  );
};

const lerp = (faixa: readonly [number, number], t: number) => faixa[0] + (faixa[1] - faixa[0]) * t;
