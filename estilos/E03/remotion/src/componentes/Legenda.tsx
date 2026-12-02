import React, {useEffect, useMemo, useState} from 'react';
import {AbsoluteFill, cancelRender, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

// ---- medidas (regras do estilo; ver PRINCIPIOS-DO-E03.md) ----
// Fonte Arial Rounded MT Bold, amarela, espaçamento −1 px (regra do estilo).
// O arquivo fica em public/fontes/ (o instalador copia a fonte do macOS), para o render não depender do sistema.
// Fonte grossa: contorno escuro mais fino que o da Belgiano (sombras sem desfoque nas 8 direções) + sombra suave.
const FONTE_ARQUIVO = 'fontes/ArialRoundedBold.ttf';
const FONTE_FAMILIA = 'Arial Rounded E03';
const PESO = 700;
const TAMANHO = 74;
const ESPACAMENTO = -1;
const COR = '#FFD60A';
/** contorno de 2,4 px (8 direções) + sombra curta + sombra larga: leitura forte também em roupa branca */
const CONTORNO = 2.4;
const SOMBRA = [
  ...[
    [1, 0], [-1, 0], [0, 1], [0, -1],
    [0.7, 0.7], [-0.7, 0.7], [0.7, -0.7], [-0.7, -0.7],
  ].map(([x, y]) => `${(x * CONTORNO).toFixed(2)}px ${(y * CONTORNO).toFixed(2)}px 0 rgba(0,0,0,0.92)`),
  '0 3px 6px rgba(0,0,0,0.85)',
  '0 4px 22px rgba(0,0,0,0.75)',
].join(', ');
/** meio do texto em ~931 px (texto ocupando ~48,2–50,3 % da altura, como na referência): dividida, B-roll cheio, janela TV */
const CENTRO_Y = 931;
/**
 * planos com o rosto em tela cheia (A, B, M): no peito. O queixo chega no máximo a ~1056 px
 * (enquadramento.json, centro do rosto + 0,62 × largura do rosto, na escala do Rosto, com o zoom lento);
 * em 1200 o topo das letras (~1170) fica ≥ 110 px abaixo do queixo.
 */
export const LEGENDA_CENTRO_Y_PEITO = 1200;
/** grupos de 1 a 3 palavras, quase sempre 2 */
const MAX_PALAVRAS = 3;
/** quebra quando a pausa entre palavras passa de 0,25 s */
const PAUSA_QUEBRA = 0.25;
/** duração alvo do grupo: 0,4–1,0 s */
const DUR_MIN = 0.4;
const DUR_MAX = 1.0;
const PONTUACAO_FINAL = /[,.;:!?…]["'”»)]?$/;

export type Palavra = {w: string; s: number; e: number};
export type Grupo = {texto: string; s: number; e: number};

/**
 * Agrupa as palavras em grupos de 1–3 (quase sempre 2).
 * Quebra em pontuação e em pausa > 0,25 s. O grupo fica até o começo do próximo
 * se a pausa for curta; numa pausa longa a legenda some.
 */
export const agruparPalavras = (palavras: Palavra[]): Grupo[] => {
  const grupos: Palavra[][] = [];
  let atual: Palavra[] = [];
  for (let i = 0; i < palavras.length; i++) {
    const p = palavras[i];
    if (atual.length === 0) {
      atual.push(p);
      continue;
    }
    const ultima = atual[atual.length - 1];
    const quebra = PONTUACAO_FINAL.test(ultima.w) || p.s - ultima.e > PAUSA_QUEBRA;
    const durAtual = ultima.e - atual[0].s;
    const durNova = p.e - atual[0].s;
    let junta = false;
    if (!quebra && atual.length < MAX_PALAVRAS) {
      if (atual.length === 1) junta = durNova <= DUR_MAX || durAtual < DUR_MIN;
      // 3ª palavra só quando o grupo de 2 ainda está curto demais
      else junta = durAtual < DUR_MIN && durNova <= DUR_MAX;
    }
    if (junta) atual.push(p);
    else {
      grupos.push(atual);
      atual = [p];
    }
  }
  if (atual.length) grupos.push(atual);

  return grupos.map((g, i) => {
    const s = g[0].s;
    let e = g[g.length - 1].e;
    const proximo = grupos[i + 1]?.[0]?.s;
    if (proximo !== undefined) {
      if (proximo - e <= PAUSA_QUEBRA) e = proximo; // sem piscar entre grupos
      else e = Math.min(Math.max(e, s + DUR_MIN), proximo); // pausa: some
    }
    return {texto: g.map((p) => p.w).join(' '), s, e};
  });
};

// ---- carregamento da fonte (uma vez por página; o render espera) ----
let promessaFonte: Promise<void> | null = null;
const carregarFonte = () => {
  if (!promessaFonte) {
    const face = new FontFace(FONTE_FAMILIA, `url('${staticFile(FONTE_ARQUIVO)}') format('truetype')`, {
      weight: String(PESO),
    });
    promessaFonte = face.load().then((f) => {
      document.fonts.add(f);
    });
  }
  return promessaFonte;
};

export const useFonteLegenda = () => {
  const [handle] = useState(() => delayRender('Carregando Arial Rounded'));
  useEffect(() => {
    carregarFonte()
      .then(() => continueRender(handle))
      .catch((err) => cancelRender(err));
  }, [handle]);
};

export type LegendaProps = {
  palavras: Palavra[];
  /** segundo da transcrição que corresponde ao frame 0 desta Sequence (padrão 0) */
  inicioSeg?: number;
  /** muda a altura do meio do texto (px), se precisar */
  centroY?: number;
  /** altura do meio do texto (px) em função do segundo do vídeo (troca no corte do plano); vence centroY */
  centroYEm?: (t: number) => number;
};

export const Legenda: React.FC<LegendaProps> = ({palavras, inicioSeg = 0, centroY = CENTRO_Y, centroYEm}) => {
  useFonteLegenda();
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  // agrupados uma vez (num vídeo de 30 min são milhares de grupos); por quadro, só a busca binária
  const grupos = useMemo(
    () => agruparPalavras(palavras).map((g) => ({...g, qs: Math.round(g.s * fps), qe: Math.round(g.e * fps)})),
    [palavras, fps],
  );

  // Troca seca, alinhada ao frame: entra no frame arredondado de s, sai no de e.
  const f = frame + Math.round(inicioSeg * fps);
  let lo = 0;
  let hi = grupos.length;
  while (lo < hi) {
    const m = (lo + hi) >> 1;
    if (grupos[m].qs <= f) lo = m + 1;
    else hi = m;
  }
  const cand = grupos[lo - 1];
  const ativo = cand && f >= cand.qs && f < cand.qe ? cand : undefined;
  if (!ativo) return null;
  const y = centroYEm ? centroYEm(frame / fps) : centroY;

  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: y,
          transform: 'translateY(-50%)',
          textAlign: 'center',
          whiteSpace: 'nowrap',
          fontFamily: `'${FONTE_FAMILIA}', 'Arial Rounded MT Bold', Arial, sans-serif`,
          fontWeight: PESO,
          fontSynthesis: 'none',
          fontSize: TAMANHO,
          letterSpacing: ESPACAMENTO,
          lineHeight: 1,
          color: COR,
          textShadow: SOMBRA,
        }}
      >
        {ativo.texto}
      </div>
    </AbsoluteFill>
  );
};

export const LEGENDA_CENTRO_Y = CENTRO_Y;
