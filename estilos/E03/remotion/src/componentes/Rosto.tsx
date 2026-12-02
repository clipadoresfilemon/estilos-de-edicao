import React from 'react';
import {AbsoluteFill, OffthreadVideo, useCurrentFrame, useVideoConfig} from 'remotion';
import {ALTURA, BRUTO_ALTURA, BRUTO_LARGURA, CURVA_ZOOM, LARGURA, type Filtro} from './constantes';

// ---- medidas (FICHA-DO-ESTILO §2 e §4) ----
/** enquadramento fechado = +15 % sobre o aberto */
const FATOR_FECHADO = 1.15;
/** zoom lento: +12 % no tempo da Sequence, na curva CURVA_ZOOM (rápido no começo, quase parando no fim) */
const ZOOM_LENTO_PADRAO = 0.12;
/** altura da cabeça no bruto (px) quando não informada */
const CENTRO_Y_PADRAO = 320;
/** quando o vídeo desce além do topo (bordaTopoMax): a faixa de cima é preenchida pelo próprio vídeo ampliado e
 * desfocado (extensão de fundo, sem preto) e a borda de cima do vídeo some nela por esta altura */
const FUNDE_TOPO_PX = 140;
const FUNDO_EXT_BLUR = 34;
const FUNDO_EXT_ZOOM = 1.35;
/** espera máxima por um quadro do bruto: bruto 4K com quadro-chave a cada ~10 s demora mais que os
 * 30 s padrão para achar o 1º quadro de um pedaço do render; só aumenta a espera, não muda a imagem */
const ESPERA_QUADRO_MS = 180000;

export type Enquadramento = 'aberto' | 'fechado';

export type RostoProps = {
  /** bruto horizontal 1920×1080, já resolvido (staticFile(...)) */
  src: string;
  /** frame do bruto em que a tomada começa */
  startFrom: number;
  /** centro da cabeça no bruto, em px (eixo x) */
  centroX: number;
  /** centro da cabeça no bruto, em px (eixo y). Padrão 320 */
  centroY?: number;
  /** 'aberto' (padrão) ou 'fechado' (+15 %) */
  escala?: Enquadramento;
  /** zoom lento (curva CURVA_ZOOM) no tempo da Sequence: true = +12 %, ou um número (0.1 = +10 %) */
  zoomLento?: boolean | number;
  /** componente de filtro de cor que envolve o vídeo (vem de src/filtro/) */
  Filtro?: Filtro;
  /** caixa em que o rosto é desenhado (padrão: tela cheia 1080×1920) */
  largura?: number;
  altura?: number;
  /**
   * escala base (px de saída por px do bruto). Padrão: cover da caixa.
   * A tela dividida usa um valor maior para o recorte cabeça-e-ombros.
   */
  escalaBase?: number;
  /** onde a cabeça fica na caixa (0–1 da altura). Padrão: a posição natural do bruto */
  cabecaY?: number;
  /**
   * px que o vídeo pode descer além do topo da caixa (padrão 0 = nunca mostra borda).
   * A tela dividida usa para pôr a cabeça mais baixa do que o bruto permite; a faixa vazia
   * é preenchida pela extensão de fundo desfocada (nunca preto) e funde no vídeo por um degradê (ver FUNDE_TOPO_PX).
   */
  bordaTopoMax?: number;
  /** tamanho do bruto em px (padrão: as constantes 1920×1080; o modelo passa o tamanho real do bruto) */
  brutoLargura?: number;
  brutoAltura?: number;
  muted?: boolean;
  volume?: number;
  /** filtro CSS extra no vídeo (ex. o P&B borrado de teste) */
  filtroCss?: string;
};

export const Rosto: React.FC<RostoProps> = ({
  src,
  startFrom,
  centroX,
  centroY = CENTRO_Y_PADRAO,
  escala = 'aberto',
  zoomLento,
  Filtro,
  largura = LARGURA,
  altura = ALTURA,
  escalaBase,
  cabecaY,
  bordaTopoMax = 0,
  brutoLargura = BRUTO_LARGURA,
  brutoAltura = BRUTO_ALTURA,
  muted = true,
  volume,
  filtroCss,
}) => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();

  const cover = Math.max(largura / brutoLargura, altura / brutoAltura);
  const base = escalaBase ?? cover;
  const zoomTotal =
    zoomLento === true ? ZOOM_LENTO_PADRAO : typeof zoomLento === 'number' ? zoomLento : 0;
  const progresso = durationInFrames > 1 ? Math.min(1, frame / (durationInFrames - 1)) : 0;
  const s =
    base * (escala === 'fechado' ? FATOR_FECHADO : 1) * (1 + zoomTotal * CURVA_ZOOM(progresso));

  // A cabeça fica parada na tela enquanto o zoom cresce em volta dela.
  const alvoX = largura / 2;
  const alvoY = cabecaY !== undefined ? cabecaY * altura : centroY * base;
  const larguraVideo = brutoLargura * s;
  const alturaVideo = brutoAltura * s;
  // Nunca deixar borda vazia.
  const left = clamp(alvoX - centroX * s, largura - larguraVideo, 0);
  const top = clamp(alvoY - centroY * s, altura - alturaVideo, bordaTopoMax);

  const video = (
    <AbsoluteFill style={{overflow: 'hidden'}}>
      <OffthreadVideo
        src={src}
        trimBefore={startFrom > 0 ? startFrom : undefined}
        delayRenderTimeoutInMilliseconds={ESPERA_QUADRO_MS}
        muted={muted}
        volume={volume}
        style={{
          position: 'absolute',
          left,
          top,
          width: larguraVideo,
          height: alturaVideo,
          maxWidth: 'none',
          filter: filtroCss,
          ...(top > 0
            ? {
                WebkitMaskImage: `linear-gradient(to bottom, transparent 0px, black ${FUNDE_TOPO_PX}px)`,
                maskImage: `linear-gradient(to bottom, transparent 0px, black ${FUNDE_TOPO_PX}px)`,
              }
            : {}),
        }}
      />
    </AbsoluteFill>
  );

  // Extensão do fundo: o mesmo plano, maior e bem desfocado, atrás (só quando o vídeo desce e sobra faixa em cima).
  const se = s * FUNDO_EXT_ZOOM;
  const extensao =
    top > 0 ? (
      <AbsoluteFill style={{overflow: 'hidden'}}>
        <OffthreadVideo
          src={src}
          trimBefore={startFrom > 0 ? startFrom : undefined}
        delayRenderTimeoutInMilliseconds={ESPERA_QUADRO_MS}
          muted
          style={{
            position: 'absolute',
            left: clamp(alvoX - centroX * se, largura - brutoLargura * se, 0),
            top: -brutoAltura * se * 0.04,
            width: brutoLargura * se,
            height: brutoAltura * se,
            maxWidth: 'none',
            filter: `blur(${FUNDO_EXT_BLUR}px) brightness(0.85)`,
          }}
        />
      </AbsoluteFill>
    ) : null;

  return (
    <AbsoluteFill style={{overflow: 'hidden', width: largura, height: altura}}>
      {Filtro ? (
        <Filtro>
          {extensao}
          {video}
        </Filtro>
      ) : (
        <>
          {extensao}
          {video}
        </>
      )}
    </AbsoluteFill>
  );
};

const clamp = (v: number, min: number, max: number) => Math.min(max, Math.max(min, v));
