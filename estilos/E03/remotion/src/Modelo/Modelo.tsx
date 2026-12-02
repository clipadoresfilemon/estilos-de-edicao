// MODELO do E03 — o código do último vídeo aprovado, sem os arquivos dele. Não registrar este modelo no Root.tsx:
// o ferramentas/preparar.py copia esta pasta para src/VideoN/, troca os nomes e registra o VideoN.
// Tudo o que muda de um vídeo para o outro vem dos JSON da pasta: desenho.json (linha do tempo, bruto, volumes,
// headline), transcricao.json (texto corrigido) e enquadramento.json (onde está a cabeça, a cada 0,5 s).
// Vale de 30 s a 30 min: tudo o que depende da linha do tempo é calculado uma vez (no carregamento) e, por quadro, só
// buscas binárias; no render, só os planos perto do quadro atual entram na árvore (ver PLANOS_NO_QUADRO).
import React from 'react';
import {AbsoluteFill, Audio, Easing, Sequence, cancelRender, continueRender, delayRender, getRemotionEnvironment, getStaticFiles, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {EMENDA_Y} from '../componentes/constantes';
import {MovimentoBroll} from '../componentes/MovimentoBroll';
import {BrollCheio} from '../componentes/BrollCheio';
import {ALTURA, FPS, LARGURA} from '../componentes/constantes';
import {JanelaTV} from '../componentes/JanelaTV';
import {LEGENDA_CENTRO_Y, LEGENDA_CENTRO_Y_PEITO, Legenda} from '../componentes/Legenda';
import {Manchete} from '../componentes/Manchete';
import {MidiaCover} from '../componentes/MidiaCover';
import {Rosto} from '../componentes/Rosto';
import {ALTURA_BAIXO, TelaDividida} from '../componentes/TelaDividida';
import {TransicaoBorrao} from '../componentes/TransicaoBorrao';
import {FiltroBroll} from '../filtro/FiltroBroll';
import dadosEnq from './enquadramento.json';
import transcricao from './transcricao.json';
import desenhoJson from './desenho.json';

/** pasta do vídeo em public/ (o preparar.py troca 'Modelo' pelo nome do vídeo) */
const PASTA = 'Modelo';

type Plano = {broll: string; de: number; ini?: number};
type Seg = {
  de: number;
  ate: number;
  /** A rosto aberto · B fechado · C dividida · D B-roll cheio · E janela TV · M fechado + manchete */
  tipo: 'A' | 'B' | 'C' | 'D' | 'E' | 'M';
  zoomLento?: boolean;
  /** B-roll (C/D): nome do arquivo em public/<VideoN>/brolls (sem .mp4); ini = segundo do clipe */
  broll?: string;
  ini?: number;
  /** janela TV: planos internos com o segundo (absoluto, do vídeo) em que cada um entra */
  planos?: Plano[];
  pushIn?: number;
  /** onde centrar o recorte do B-roll (object-position), ex. '75% 50%' */
  foco?: string;
  velocidade?: number;
  rotacao?: number;
  saltos?: boolean;
  borrao?: boolean;
  flash?: boolean;
  somSaida?: 'camera-filme';
  /** M: texto da faixa, usado só se public/<VideoN>/prints/<print>_faixa.png não existir */
  manchete?: string;
  /** M: qual print (p1, p2…; vídeo longo pode ter mais de uma manchete). Padrão p1 */
  print?: string;
};
type Desenho = {
  dur: number;
  bruto: [number, number];
  voz_volume: number;
  efeitos_fator: number;
  /** headline do hook (uma linha); vazia = sem headline */
  headline?: string;
  /** topo do cabelo no bruto = centro do rosto − fator × largura do rosto (1,05 cabelo curto; 1,2 com boné ou cabelo alto) */
  topo_cabelo_fator?: number;
  segs: Seg[];
};
const desenho = desenhoJson as unknown as Desenho;

export const MODELO_DURACAO_S = desenho.dur;
export const MODELO_DURACAO = Math.round(MODELO_DURACAO_S * FPS);

// ---- bruto ----
const BRUTO_W = desenho.bruto[0];
const BRUTO_H = desenho.bruto[1];

// ---- arquivos que chegam das outras etapas: enquanto não existem, cai no bruto (o Studio não quebra) ----
const ARQUIVOS = new Set(getStaticFiles().map((a) => a.name));
const existe = (nome: string) => ARQUIVOS.has(nome);
const BRUTO = staticFile(`${PASTA}/bruto.mp4`);
/**
 * Regra do estilo: o rosto é o próprio bruto, sem filtro. Se a etapa opcional de cor por recorte gerar
 * public/<VideoN>/rosto_cor.mp4 (mesmo tamanho, fps e número de quadros do bruto, sem áudio), ele entra no lugar.
 * A voz sai sempre do voz.wav.
 */
const ROSTO_SRC = existe(`${PASTA}/rosto_cor.mp4`) ? staticFile(`${PASTA}/rosto_cor.mp4`) : BRUTO;
/** Só no Studio: sem o bruto, o rosto vira um quadro cinza para ver o resto. No render não vale. */
const SEM_BRUTO = getRemotionEnvironment().isStudio && !existe(`${PASTA}/bruto.mp4`);
const RostoAusente: React.FC = () => (
  <AbsoluteFill style={{backgroundColor: '#2a2a2a', color: '#888', fontSize: 34, fontFamily: 'Arial', justifyContent: 'center', alignItems: 'center'}}>
    rosto (falta o bruto.mp4)
  </AbsoluteFill>
);
/** B-roll: brolls/<nome>.mp4; ou uma imagem (brolls/<nome>.png/.jpg, ex.: a imagem de apoio gerada); senão, o bruto */
const B = (n: string) => {
  for (const ext of ['mp4', 'png', 'jpg']) if (existe(`${PASTA}/brolls/${n}.${ext}`)) return staticFile(`${PASTA}/brolls/${n}.${ext}`);
  return BRUTO;
};
const faixa = (p = 'p1') => (existe(`${PASTA}/prints/${p}_faixa.png`) ? staticFile(`${PASTA}/prints/${p}_faixa.png`) : null);

// ---- sons (só os de public/sons/) ----
// Volumes medidos com ebur128 contra a voz: cada som ~9–10 dB abaixo dela. Os valores valem para a voz no alvo
// (−22,7 LUFS); o rascunho.py calcula voz_volume e efeitos_fator para qualquer voz.
const VOZ_VOLUME = desenho.voz_volume;
const EF = desenho.efeitos_fator;
const RISER = staticFile('sons/riser.wav');
const RISER_VOLUME = 0.11 * EF;
const RISER_FADE_S = 0.4;
const RISER_DUR_S = 6.0;
const CLICK = staticFile('sons/click.wav');
const CLICK_VOLUME = 0.45 * EF;
const CLICK_ATAQUE_S = 0.025;
const CLICK_DUR_S = 0.52;
const CAMERA = staticFile('sons/camera.mp3');
const CAMERA_VOLUME = 0.27 * EF;
const CAMERA_ATAQUE_S = 0.346;
const CAMERA_DUR_S = 1.62;
const RISER_SAIDA = staticFile('sons/riser-saida.mp3');
const RISER_SAIDA_VOLUME = 0.49 * EF;
const RISER_SAIDA_PICO_S = 1.86;
const RISER_SAIDA_DUR_S = 1.88;
const CAMERA_FILME = staticFile('sons/camera-filme.mp3');
/** estalo a 16,01 s do arquivo; usamos o trecho 15,00–16,60 s */
const CAMERA_FILME_ESTALO_S = 16.01;
const CAMERA_FILME_INICIO_Q = 450;
const CAMERA_FILME_FIM_S = 16.6;
const CAMERA_FILME_FADE_IN_S = 0.35;
const CAMERA_FILME_FADE_OUT_S = 0.3;
const CAMERA_FILME_VOLUME = 0.23 * EF;
/** trilha: do começo ao fim, 18 dB abaixo da voz, já nivelada e com volume linear (ferramentas/trilha.py). Sem música = sem trilha */
const TRILHA = existe(`${PASTA}/trilha.wav`) ? staticFile(`${PASTA}/trilha.wav`) : null;
const VOZ = staticFile(`${PASTA}/voz.wav`);

// ---- enquadramento (enquadramento.json: ferramentas/enquadramento.py, 2 amostras/s, mediana de 2,5 s sem atravessar emenda) ----
type Amostra = {t: number; cabeca: {cx: number; cy: number; rosto_larg: number}};
const ENQ = dadosEnq as unknown as {amostras: Amostra[]; emendas: number[]};
const AMOSTRAS = ENQ.amostras;
const EMENDAS = [...ENQ.emendas].sort((a, b) => a - b);
/** quantos itens de uma lista em ordem são ≤ t (busca binária) */
const contarAte = (lista: number[], t: number) => {
  let lo = 0;
  let hi = lista.length;
  while (lo < hi) {
    const m = (lo + hi) >> 1;
    if (lista[m] <= t) lo = m + 1;
    else hi = m;
  }
  return lo;
};
const trecho = (t: number) => contarAte(EMENDAS, t);
const PASSO_ENQ = 0.5;
/** amostra mais perto de t do MESMO trecho do bruto (o plano começa logo depois de uma emenda) */
const amostra = (t: number) => {
  let i = Math.min(Math.max(Math.round(t / PASSO_ENQ), 0), AMOSTRAS.length - 1);
  if (trecho(AMOSTRAS[i].t) !== trecho(t)) i = Math.min(Math.max(i + (AMOSTRAS[i].t < t ? 1 : -1), 0), AMOSTRAS.length - 1);
  return AMOSTRAS[i].cabeca;
};
const cabeca = (t: number) => {
  const a = amostra(t);
  return {x: a.cx, y: a.cy};
};
/** amostras do plano pelo índice (uma a cada 0,5 s), sem varrer a lista inteira; guardadas por plano */
const cacheAmostras = new Map<string, Amostra['cabeca'][]>();
const amostrasDoPlano = (de: number, ate: number) => {
  const chave = `${de}|${ate}`;
  const guardada = cacheAmostras.get(chave);
  if (guardada) return guardada;
  const i0 = Math.max(0, Math.floor((de - 0.01) / PASSO_ENQ) - 1);
  const i1 = Math.min(AMOSTRAS.length - 1, Math.ceil(ate / PASSO_ENQ) + 1);
  const l: Amostra['cabeca'][] = [];
  for (let i = i0; i <= i1; i++) if (AMOSTRAS[i].t >= de - 0.01 && AMOSTRAS[i].t <= ate) l.push(AMOSTRAS[i].cabeca);
  const r = l.length ? l : [amostra(de)];
  cacheAmostras.set(chave, r);
  return r;
};
const mediana = (v: number[]) => {
  const o = [...v].sort((a, b) => a - b);
  return o.length % 2 ? o[(o.length - 1) / 2] : (o[o.length / 2 - 1] + o[o.length / 2]) / 2;
};

// ---- rosto na tela dividida: a cabeça inteira abaixo da emenda ----
const TOPO_CABELO_FATOR = desenho.topo_cabelo_fator ?? 1.05;
/** folga (px de saída) entre a emenda e o ponto mais alto do cabelo no plano */
const FOLGA_CABELO = 70;
/** se faltar imagem em cima, o Rosto preenche com a extensão de fundo desfocada (nunca preto) */
const BORDA_TOPO_MAX = 100;
/** a cabeça do tamanho da referência (~416 px de largura de rosto na tela) */
const ROSTO_DIVIDIDA_PX = 416;
const QUEIXO_FATOR = 0.62;

// Linha do tempo do desenho (segundos do bruto = segundos do vídeo).
const SEGS_DESENHO: Seg[] = desenho.segs;

/**
 * Tempos arredondados para o quadro de 30 fps SEGUINTE (o 1º quadro da composição que já mostra o quadro do bruto
 * depois da emenda): assim nenhum corte deixa 1 quadro do outro lado da emenda.
 */
const proxQuadro = (s: number) => Math.ceil(s * FPS - 1e-6) / FPS;
const SEGS: Seg[] = SEGS_DESENHO.map((s) => ({
  ...s,
  de: proxQuadro(s.de),
  ate: Math.min(proxQuadro(s.ate), MODELO_DURACAO / FPS),
  planos: s.planos?.map((p) => ({...p, de: proxQuadro(p.de)})),
}));

const f = (s: number) => Math.round(s * FPS);

const SEGS_C = SEGS.filter((s) => s.tipo === 'C');
const LARGURAS_C = SEGS_C.flatMap((s) => amostrasDoPlano(s.de, s.ate).map((a) => a.rosto_larg)).filter((x) => x > 0);
const ESCALA_DIVIDIDA = Math.max(LARGURA / BRUTO_W, LARGURAS_C.length ? ROSTO_DIVIDIDA_PX / mediana(LARGURAS_C) : 0);
const cachePos = new Map<string, ReturnType<typeof calcPosRostoDividida>>();
const posRostoDividida = (de: number, ate: number) => {
  const chave = `${de}|${ate}`;
  if (!cachePos.has(chave)) cachePos.set(chave, calcPosRostoDividida(de, ate));
  return cachePos.get(chave)!;
};
function calcPosRostoDividida(de: number, ate: number) {
  const lista = amostrasDoPlano(de, ate);
  const topoCabelo = Math.min(...lista.map((a) => a.cy - TOPO_CABELO_FATOR * a.rosto_larg));
  const c = cabeca(de);
  const escala = Math.max(ESCALA_DIVIDIDA, (FOLGA_CABELO - BORDA_TOPO_MAX) / Math.max(1, topoCabelo));
  const topoVideo = FOLGA_CABELO - topoCabelo * escala;
  const cabecaY = (topoVideo + c.y * escala) / ALTURA_BAIXO;
  return {
    centroX: c.x,
    centroY: c.y,
    escalaBase: escala,
    cabecaY,
    bordaTopoMax: BORDA_TOPO_MAX,
    brutoLargura: BRUTO_W,
    brutoAltura: BRUTO_H,
  };
}
/** para conferência: o queixo mais baixo (px dentro do painel de 970) de cada plano C */
const QUEIXO_DIVIDIDA = SEGS_C.map((s) => {
  const lista = amostrasDoPlano(s.de, s.ate);
  const topo = Math.min(...lista.map((a) => a.cy - TOPO_CABELO_FATOR * a.rosto_larg));
  const queixo = Math.max(...lista.map((a) => a.cy + QUEIXO_FATOR * a.rosto_larg));
  return Math.round(FOLGA_CABELO + (queixo - topo) * ESCALA_DIVIDIDA);
});

/**
 * Sons das janelas, gerados da linha do tempo: rosto (A/B/M) → B-roll (C/D/E) leva click/câmera (revezando) com o
 * ataque no corte; B-roll → rosto leva o riser de saída com o pico no corte, um sim, outro não. B-roll → B-roll: nada.
 */
const ROSTO_TIPOS: Seg['tipo'][] = ['A', 'B', 'M'];
type SomJanela = {tipo: 'click' | 'camera' | 'riser-saida'; corte: number; de: number; dur: number};
let nRiserSaida = 0; // riser de saída: um sim, outro não
const SONS_JANELA: SomJanela[] = SEGS.slice(1)
  .flatMap((seg, k): SomJanela[] => {
    const antes = ROSTO_TIPOS.includes(SEGS[k].tipo);
    const depois = ROSTO_TIPOS.includes(seg.tipo);
    const corte = f(seg.de);
    if (antes && !depois)
      return [{tipo: 'click', corte, de: corte - Math.round(CLICK_ATAQUE_S * FPS), dur: Math.ceil(CLICK_DUR_S * FPS)}];
    if (!antes && depois) {
      if (seg.somSaida) return [];
      const de = corte - Math.round(RISER_SAIDA_PICO_S * FPS);
      return de >= 0 ? [{tipo: 'riser-saida', corte, de, dur: Math.ceil(RISER_SAIDA_DUR_S * FPS)}] : [];
    }
    return [];
  })
  .filter((som) => som.tipo !== 'riser-saida' || nRiserSaida++ % 2 === 0);
let nEntrada = 0;
for (const som of SONS_JANELA) {
  if (som.tipo !== 'click') continue;
  if (nEntrada++ % 2 === 1) {
    som.tipo = 'camera';
    som.de = som.corte - Math.round(CAMERA_ATAQUE_S * FPS);
    som.dur = Math.ceil(CAMERA_DUR_S * FPS);
  }
}

// ---- altura da legenda ----
/**
 * Rosto cheio (A/B/M): no peito, com o topo das letras ≥ 110 px abaixo do queixo. Queixo no bruto ≈ cy + 0,62 × largura
 * do rosto; na tela = cy(início do plano)·cover + (queixo − cy(início))·escala, com escala = cover × 1,15 no
 * fechado × 1,12 com zoom lento (no máximo), o pior ponto de todas as amostras do plano. Topo das letras ≈ centro − 30.
 * Um valor fixo para A e outro para B/M (sem pular dentro do layout): max(1200, queixo máx. + 110 + 30).
 */
const COVER = Math.max(LARGURA / BRUTO_W, ALTURA / BRUTO_H);
const QUEIXO_FOLGA = 110 + 30;
const queixoMax = (tipos: Seg['tipo'][]) =>
  Math.max(
    0,
    ...SEGS.filter((s) => tipos.includes(s.tipo)).map((s) => {
      const c0 = amostra(s.de);
      const esc = COVER * (s.tipo === 'A' ? 1 : 1.15) * (s.zoomLento ? 1.12 : 1);
      return Math.max(
        ...amostrasDoPlano(s.de, s.ate).map((a) => c0.cy * COVER + (a.cy + QUEIXO_FATOR * a.rosto_larg - c0.cy) * esc),
      );
    }),
  );
const LEGENDA_Y_A = Math.max(LEGENDA_CENTRO_Y_PEITO, Math.ceil(queixoMax(['A']) + QUEIXO_FOLGA));
const LEGENDA_Y_BM = Math.max(LEGENDA_CENTRO_Y_PEITO, Math.ceil(queixoMax(['B', 'M']) + QUEIXO_FOLGA));
/** manchete: topo logo abaixo da legenda do fechado */
const MANCHETE_TOPO = LEGENDA_Y_BM + 62;
/** quadro de início de cada plano, em ordem (busca binária do plano de um quadro) */
const INICIOS_Q = SEGS.map((s) => f(s.de));
const indicePlano = (q: number) => Math.max(0, contarAte(INICIOS_Q, q) - 1);
const centroLegenda = (t: number) => {
  const q = Math.round(t * FPS);
  const seg = SEGS[Math.min(indicePlano(q), SEGS.length - 1)];
  if (seg.tipo === 'A') return LEGENDA_Y_A;
  if (seg.tipo === 'B' || seg.tipo === 'M') return LEGENDA_Y_BM;
  return LEGENDA_CENTRO_Y;
};

/** look "material encontrado" no B-roll da metade de cima */
const LOOK_BROLL_CSS = 'saturate(0.6) brightness(1.06) contrast(0.88)';

// ---- headline do hook: do 1º quadro até o fim do hook (a saída com borrão) ----
// Forma: caixa vermelha arredondada, letra branca (ArialRoundedBold.ttf, sem negrito sintético) com contorno escuro
// por fora da letra, centralizada na emenda das duas metades, no lugar da legenda (que some enquanto ela está na
// tela). UMA linha só: 64 px, e diminui só se não couber.
const HEADLINE_TEXTO = (desenho.headline ?? '').trim();
const HEADLINE_FIM_S = HEADLINE_TEXTO ? (desenho.segs.find((s) => s.borrao)?.de ?? desenho.segs[0].ate) : 0;
const HEADLINE_CAIXA_MAX = LARGURA - 2 * 40; // a caixa nunca passa de 1000 px (40 px de margem de cada lado)
const HEADLINE_PAD_X = 22; // padding '4px 22px 8px'
const HEADLINE_TRACO = 5; // WebkitTextStroke (com paintOrder, metade fica por fora da letra)
const HEADLINE_TAMANHO_MAX = 64;
const HEADLINE_FAMILIA = 'E03 Headline Arial Rounded Bold';
let fonteHeadline: Promise<void> | null = null;
const carregarFonteHeadline = () => {
  if (!fonteHeadline) {
    fonteHeadline = new FontFace(HEADLINE_FAMILIA, `url(${staticFile('fontes/ArialRoundedBold.ttf')})`).load().then((ff) => {
      document.fonts.add(ff);
    });
  }
  return fonteHeadline;
};
const Headline: React.FC<{texto: string}> = ({texto}) => {
  const [handle] = React.useState(() => delayRender('Fonte da headline'));
  const [tam, setTam] = React.useState<number | null>(null);
  React.useEffect(() => {
    carregarFonteHeadline()
      .then(() => {
        const ctx = document.createElement('canvas').getContext('2d')!;
        ctx.font = `100px '${HEADLINE_FAMILIA}'`;
        const w100 = ctx.measureText(texto).width;
        const folga = 2 * HEADLINE_PAD_X + HEADLINE_TRACO;
        setTam(Math.min(HEADLINE_TAMANHO_MAX, Math.floor(((HEADLINE_CAIXA_MAX - folga) * 100) / w100)));
        continueRender(handle);
      })
      .catch((err) => cancelRender(err));
  }, [handle, texto]);
  if (tam === null) return null;
  return (
    <AbsoluteFill style={{pointerEvents: 'none', alignItems: 'center'}}>
      <div
        style={{
          position: 'absolute',
          top: EMENDA_Y,
          transform: 'translateY(-50%)',
          backgroundColor: '#D7261E',
          borderRadius: 16,
          padding: '4px 22px 8px',
          fontFamily: HEADLINE_FAMILIA,
          fontSize: tam,
          lineHeight: 1.08,
          color: '#FFFFFF',
          whiteSpace: 'nowrap',
          WebkitTextStroke: '5px rgba(60,0,0,0.75)',
          paintOrder: 'stroke fill',
          textShadow: '0 2px 3px rgba(0,0,0,0.45)',
        }}
      >
        {texto}
      </div>
    </AbsoluteFill>
  );
};
/** enquanto a headline está na tela, a legenda não aparece */
const PALAVRAS_LEGENDA = transcricao.palavras.filter((p) => p.s >= HEADLINE_FIM_S - 0.01);

const RostoCheio: React.FC<{seg: Seg}> = ({seg}) => {
  const c = cabeca(seg.de);
  return (
    <Rosto
      src={ROSTO_SRC}
      startFrom={f(seg.de)}
      centroX={c.x}
      centroY={c.y}
      escala={seg.tipo === 'A' ? 'aberto' : 'fechado'}
      zoomLento={seg.zoomLento}
      brutoLargura={BRUTO_W}
      brutoAltura={BRUTO_H}
    />
  );
};

const ConteudoSeg: React.FC<{seg: Seg}> = ({seg}) => {
  if (seg.tipo === 'A' || seg.tipo === 'B') return SEM_BRUTO ? <RostoAusente /> : <RostoCheio seg={seg} />;
  if (seg.tipo === 'M')
    return (
      <AbsoluteFill>
        {SEM_BRUTO ? <RostoAusente /> : <RostoCheio seg={{...seg, tipo: 'B'}} />}
        {faixa(seg.print) ? (
          <Manchete imagem={faixa(seg.print)!} topo={MANCHETE_TOPO} />
        ) : seg.manchete ? (
          <Manchete texto={seg.manchete} topo={MANCHETE_TOPO} />
        ) : null}
      </AbsoluteFill>
    );
  const mov = {
    pushIn: seg.pushIn ?? 0.15,
    rotacao: seg.rotacao,
    saltos: seg.saltos ? {cada: 18} : undefined,
  };
  if (seg.tipo === 'C' && SEM_BRUTO)
    return (
      <AbsoluteFill style={{backgroundColor: 'black'}}>
        <div style={{position: 'absolute', left: 0, top: 0, width: LARGURA, height: EMENDA_Y, overflow: 'hidden'}}>
          <MovimentoBroll {...mov} largura={LARGURA} altura={EMENDA_Y}>
            <MidiaCover src={B(seg.broll!)} startFrom={f(seg.ini ?? 0)} velocidade={seg.velocidade} filtroCss={LOOK_BROLL_CSS} />
          </MovimentoBroll>
        </div>
        <div style={{position: 'absolute', left: 0, top: EMENDA_Y, width: LARGURA, height: ALTURA - EMENDA_Y}}>
          <RostoAusente />
        </div>
      </AbsoluteFill>
    );
  if (seg.tipo === 'C') {
    return (
      <TelaDividida
        broll={{
          src: B(seg.broll!),
          startFrom: f(seg.ini ?? 0),
          velocidade: seg.velocidade,
          filtroCss: LOOK_BROLL_CSS,
        }}
        movimento={mov}
        flash={seg.flash}
        rosto={{src: ROSTO_SRC, startFrom: f(seg.de), ...posRostoDividida(seg.de, seg.ate)}}
      />
    );
  }
  if (seg.tipo === 'D')
    return (
      <FiltroBroll>
        <BrollCheio src={B(seg.broll!)} startFrom={f(seg.ini ?? 0)} foco={seg.foco} movimento={mov} />
      </FiltroBroll>
    );
  // E — janela TV com planos internos em corte seco, nos tempos do desenho
  const planos = seg.planos ?? [];
  return (
    <JanelaTV>
      {planos.map((p, i) => {
        const ini = f(p.de) - f(seg.de);
        const fim = (i + 1 < planos.length ? f(planos[i + 1].de) : f(seg.ate)) - f(seg.de);
        return (
          <Sequence key={i} from={ini} durationInFrames={Math.max(1, fim - ini)} name={p.broll}>
            <FiltroBroll>
              <MidiaCover src={B(p.broll)} startFrom={f(p.ini ?? 0)} />
            </FiltroBroll>
          </Sequence>
        );
      })}
    </JanelaTV>
  );
};

/**
 * No render, só os planos do quadro atual (± 1) entram na árvore: num vídeo de 30 min são ~800 planos, e cada quadro
 * reconciliaria todos. No Studio ficam todos (a linha do tempo mostra cada plano). A imagem é a mesma.
 */
const RENDERIZANDO = getRemotionEnvironment().isRendering;
const PLANOS_NO_QUADRO = (q: number) => {
  if (!RENDERIZANDO) return SEGS.map((_, i) => i);
  const i = indicePlano(q);
  return [i - 1, i, i + 1].filter((k) => k >= 0 && k < SEGS.length);
};

export const Modelo: React.FC = () => {
  const quadro = useCurrentFrame();
  return (
    <AbsoluteFill style={{backgroundColor: 'black'}}>
      {PLANOS_NO_QUADRO(quadro).map((i) => {
        const seg = SEGS[i];
        const proximo = SEGS[i + 1];
        let conteudo = <ConteudoSeg seg={seg} />;
        if (seg.borrao) conteudo = <TransicaoBorrao>{conteudo}</TransicaoBorrao>;
        if (proximo?.borrao) conteudo = <TransicaoBorrao entrada={false} saida>{conteudo}</TransicaoBorrao>;
        return (
          <Sequence key={i} from={f(seg.de)} durationInFrames={f(seg.ate) - f(seg.de)} name={`${i + 1} ${seg.tipo}`}>
            {conteudo}
          </Sequence>
        );
      })}
      {/* voz.wav = o áudio do bruto em mono (toca nos dois lados), nivelado pelo voz_volume */}
      <Audio src={VOZ} volume={VOZ_VOLUME} />
      {TRILHA ? <Audio src={TRILHA} volume={1} /> : null}
      <Sequence from={0} durationInFrames={f(RISER_DUR_S)} name="riser">
        <Audio
          src={RISER}
          volume={(fr) =>
            RISER_VOLUME *
            interpolate(fr, [f(RISER_DUR_S - RISER_FADE_S), f(RISER_DUR_S) - 1], [1, 0], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            })
          }
        />
      </Sequence>
      {SONS_JANELA.map((som, i) => (
        <Sequence key={`som${i}`} from={som.de} durationInFrames={som.dur} name={`${som.tipo} ${(som.corte / FPS).toFixed(2)}s`}>
          <Audio
            src={som.tipo === 'click' ? CLICK : som.tipo === 'camera' ? CAMERA : RISER_SAIDA}
            volume={som.tipo === 'click' ? CLICK_VOLUME : som.tipo === 'camera' ? CAMERA_VOLUME : RISER_SAIDA_VOLUME}
          />
        </Sequence>
      ))}
      {SEGS.filter((seg) => seg.somSaida === 'camera-filme').map((seg) => {
        const leadQ = Math.floor((CAMERA_FILME_ESTALO_S - CAMERA_FILME_INICIO_Q / FPS) * FPS);
        const durS = CAMERA_FILME_FIM_S - CAMERA_FILME_INICIO_Q / FPS;
        const durQ = Math.round(durS * FPS);
        const suave = {easing: Easing.inOut(Easing.sin), extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
        return (
          <Sequence key={`camfilme${seg.de}`} from={f(seg.de) - leadQ} durationInFrames={durQ} name={`camera-filme ${seg.de.toFixed(2)}s`}>
            <Audio
              src={CAMERA_FILME}
              trimBefore={CAMERA_FILME_INICIO_Q}
              volume={(fr) =>
                CAMERA_FILME_VOLUME *
                interpolate(fr, [0, CAMERA_FILME_FADE_IN_S * FPS], [0, 1], suave) *
                interpolate(fr, [(durS - CAMERA_FILME_FADE_OUT_S) * FPS, durS * FPS], [1, 0], suave)
              }
            />
          </Sequence>
        );
      })}
      {HEADLINE_TEXTO ? (
        <Sequence from={0} durationInFrames={Math.max(1, f(HEADLINE_FIM_S))} name="headline">
          <Headline texto={HEADLINE_TEXTO} />
        </Sequence>
      ) : null}
      <Legenda palavras={PALAVRAS_LEGENDA} centroYEm={centroLegenda} />
    </AbsoluteFill>
  );
};

/** para conferência (tsc/console): valores calculados */
export const MODELO_INFO = {
  ESCALA_DIVIDIDA,
  QUEIXO_DIVIDIDA,
  LEGENDA_Y_A,
  LEGENDA_Y_BM,
  MANCHETE_TOPO,
  SONS_JANELA,
  SEGS: SEGS.map((s) => ({de: f(s.de), ate: f(s.ate), tipo: s.tipo})),
};
