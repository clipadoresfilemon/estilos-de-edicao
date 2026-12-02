// Peças do início (piscadas no corpo), dos blocos brancos e os efeitos sonoros do estilo.
import React, { useMemo } from "react";
import { AbsoluteFill, Audio, Img, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { BlocoTexto, Elemento, ENTRADA, FREIO } from "./Legenda";
import { E01 } from "./estilo-e01";

// Onde cada som "bate" dentro do próprio arquivo (medido a cada 10 ms): o som entra antes, para a batida cair no quadro certo.
//   clik.mp3 (click curto): dois picos, aos 0,028 s e 0,112 s; vale o meio entre eles (0,07 s)
//   clik.wav (click longo): um pico, aos 0,42 s
//   ui-click.wav: 0,07 s · riser-stop.wav: para seco aos 1,97 s · riser.wav: sobe e corta aos 3,15 s
//   whoosh.wav: 0,2 s (não usado: sem whoosh nas saídas dos blocos) · flash-camera.wav: dispara aos 0,1 s
// Só os sons de public/sons entram no vídeo.
const BATIDA_S = { clik: 0.07, lg: 0.42, uiClick: 0.07, riserPara: 1.97, riser: 3.15, whoosh: 0.2, flash: 0.1 };
const VOLUME_RISER = 0.1; // risers bem baixos, por baixo de tudo
const VOLUME_EFEITO = 0.55; // UI Click e flash
const VOLUME_CLIK = 0.25;
const PALAVRAS_FRASE_MAIOR = 5; // combinação com 5 palavras ou mais usa o click longo (clik.wav), para variar
const VELOCIDADE_UI_CLICK = 1.2;
// metade do UI Click: o arquivo tem 1,74 s; tocado a 1,2× dura 1,45 s; fica só a 1ª metade
const DURACAO_UI_CLICK_S = 1.737 / VELOCIDADE_UI_CLICK / 2;
// Cada efeito fica montado no máximo 6 s (todos os do estilo acabam antes). Sem esse teto, cada som ficaria montado até o
// fim do vídeo: num vídeo de 30 min seriam centenas de <Audio> em todo quadro do fim.
const DURACAO_MAX_SOM_S = 6;
const MUITOS_SONS = 400; // acima disso (vídeo longo), só os clicks em volta do quadro entram na árvore
const VIDEO_LONGO_S = 120; // acima de 2 min, os sons dos blocos brancos seguem todos os blocos (ver SonsDosBlocos)

// Toca um som com a batida exatamente no quadro `quadro` (corta o começo do arquivo se precisar).
// `quadro` pode ser fracionário: arredonda para o quadro mais perto da batida. duracaoS: corta o som depois desse tempo.
const SomNoQuadro: React.FC<{ arquivo: string; batidaS: number; quadro: number; volume: number; nome: string; velocidade?: number; duracaoS?: number }> = ({
  arquivo,
  batidaS,
  quadro,
  volume,
  nome,
  velocidade = 1,
  duracaoS,
}) => {
  const { fps } = useVideoConfig();
  const de = Math.round(quadro - (batidaS / velocidade) * fps);
  return (
    <Sequence from={Math.max(0, de)} durationInFrames={Math.max(1, Math.round((duracaoS ?? DURACAO_MAX_SOM_S) * fps))} name={nome} layout="none">
      <Audio src={staticFile(arquivo)} trimBefore={Math.max(0, -de)} volume={volume} playbackRate={velocidade} />
    </Sequence>
  );
};

// fração do tempo da entrada em que a palavra já fez 70 % do movimento (a curva freia: chega cedo, ~17 %)
const FRACAO_70 = (() => {
  let a = 0,
    b = 1;
  for (let i = 0; i < 40; i++) {
    const m = (a + b) / 2;
    if (FREIO(m) < 0.7) a = m;
    else b = m;
  }
  return (a + b) / 2;
})();

// Duas piscadas brancas só no corpo (sem o fundo), muito rápidas, no começo: quadros 1–2 e 5–6.
// Máscaras do corpo dos quadros 0 a 8 (ferramentas/mascaras.py, recorte de pessoa do macOS) em public/VideoN/mascaras.
export const PISCADAS = [
  { de: 1, ate: 3 },
  { de: 5, ate: 7 },
];
export const PiscadaCorpo: React.FC<{ pasta: string }> = ({ pasta }) => {
  const frame = useCurrentFrame();
  const piscando = PISCADAS.some((p) => frame >= p.de && frame < p.ate);
  if (!piscando || frame > 8) return null;
  const n = String(frame).padStart(2, "0");
  return (
    <AbsoluteFill style={{ filter: "drop-shadow(0 0 12px rgba(255,255,255,0.8))" }}>
      <Img src={staticFile(`${pasta}/corpo-${n}.png`)} style={{ width: E01.largura, height: E01.altura }} />
    </AbsoluteFill>
  );
};

export const CARTELA = { fundo: E01.cores.cartela, texto: E01.cores.escuro };

// UI Click em cada piscada; riser-stop parando seco na entrada do 1º bloco branco (riserParaS).
export const SonsDoInicio: React.FC<{ riserParaS?: number }> = ({ riserParaS }) => {
  const { fps } = useVideoConfig();
  return (
    <>
      {PISCADAS.map((p, i) => (
        <SomNoQuadro key={i} nome={`UI Click ${i + 1}`} arquivo="sons/ui-click.wav" batidaS={BATIDA_S.uiClick} quadro={p.de} volume={VOLUME_EFEITO} velocidade={VELOCIDADE_UI_CLICK} duracaoS={DURACAO_UI_CLICK_S} />
      ))}
      {riserParaS !== undefined ? (
        <SomNoQuadro nome="riser (para na entrada do bloco 1)" arquivo="sons/riser-stop.wav" batidaS={BATIDA_S.riserPara} quadro={Math.floor(riserParaS * fps)} volume={VOLUME_RISER} />
      ) : null}
    </>
  );
};

// Um click em CADA palavra de cada combinação e bloco, com a batida caindo quando a palavra está com 70 % da entrada feita.
// Frase maior (5+ palavras) usa o click longo; as outras, o click curto.
// Vídeo longo: só os clicks em volta do quadro atual entram na árvore (os outros não tocariam ali de qualquer jeito).
export const ClikDoTexto: React.FC<{ elementos: Elemento[] }> = ({ elementos }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sons = useMemo(() => {
    const lista: { key: string; nome: string; lg: boolean; quadro: number }[] = [];
    elementos.forEach((el, i) => {
      if (el.tipo !== "bloco") return;
      const total = el.bloco.linhas.reduce((n, l) => n + l.palavras.length, 0);
      const lg = total >= PALAVRAS_FRASE_MAIOR;
      el.bloco.linhas.forEach((linha, k) => {
        linha.palavras.forEach((p, j) => {
          const e = linha.destaque && !p.pequena ? ENTRADA.destaque : ENTRADA.normal;
          lista.push({ key: `${i}-${k}-${j}`, nome: `${lg ? "click longo" : "click"} "${p.t}"`, lg, quadro: Math.floor(p.s * fps) + FRACAO_70 * e.duracaoS * fps });
        });
      });
    });
    return lista;
  }, [elementos, fps]);
  const perto = sons.length > MUITOS_SONS ? sons.filter((s) => s.quadro > frame - (DURACAO_MAX_SOM_S + 1) * fps && s.quadro < frame + 3 * fps) : sons;
  return (
    <>
      {perto.map((s) => (
        <SomNoQuadro
          key={s.key}
          nome={s.nome}
          arquivo={s.lg ? "sons/clik.wav" : "sons/clik.mp3"}
          batidaS={s.lg ? BATIDA_S.lg : BATIDA_S.clik}
          quadro={s.quadro}
          volume={VOLUME_CLIK}
        />
      ))}
    </>
  );
};

// ---------------- blocos brancos ----------------
// A frase inteira do bloco fica na tela num conjunto só (texto escuro sobre branco). No fim, sai com uma transição
// rápida de desfoque com movimento, e o vídeo volta dando zoom out (na composição).
export type JanelaBranca = { deS: number; ateS: number; bloco: Elemento & { tipo: "bloco" } };
export const SAIDA_S = 0.14; // metade da transição: a saída começa 0,14 s antes do fim e termina 0,14 s depois

export const janelasBrancas = (elementos: Elemento[]): JanelaBranca[] =>
  elementos.flatMap((el, i) => {
    if (el.tipo !== "bloco" || !el.bloco.branco) return [];
    const prox = elementos[i + 1];
    const ini = el.bloco.linhas[0].palavras[0].s;
    const fim = prox ? (prox.tipo === "palavra" ? prox.p.s : prox.bloco.linhas[0].palavras[0].s) : ini + 3;
    return [{ deS: ini, ateS: fim, bloco: el as Elemento & { tipo: "bloco" } }];
  });

const BlocoBrancoConteudo: React.FC<{ j: JanelaBranca }> = ({ j }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps + Math.floor(j.deS * fps) / fps;
  // saída (0,28 s): sobe 260 px, cresce 12 %, borra até 46 px e some
  const p = interpolate(t, [j.ateS - SAIDA_S, j.ateS + SAIDA_S], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: FREIO,
  });
  return (
    <AbsoluteFill
      style={{
        translate: `0px ${-p * 260}px`,
        scale: String(1 + p * 0.12),
        filter: p > 0.001 ? `blur(${p * 46}px)` : undefined,
        opacity: 1 - interpolate(p, [0.4, 1], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
      }}
    >
      <AbsoluteFill style={{ backgroundColor: CARTELA.fundo }} />
      <BlocoTexto bloco={j.bloco.bloco} tempoBloco={Math.floor(j.deS * fps) / fps} centroY={960} cor={CARTELA.texto} />
    </AbsoluteFill>
  );
};

export const BlocosBrancos: React.FC<{ elementos: Elemento[] }> = ({ elementos }) => {
  const { fps } = useVideoConfig();
  return (
    <>
      {janelasBrancas(elementos).map((j, i) => {
        const de = Math.floor(j.deS * fps);
        const ate = Math.ceil((j.ateS + SAIDA_S) * fps);
        return (
          <Sequence key={i} from={de} durationInFrames={ate - de} name={`bloco branco ${i + 1}`} layout="none">
            <BlocoBrancoConteudo j={j} />
          </Sequence>
        );
      })}
    </>
  );
};

// Sons dos blocos brancos (sem whoosh nas saídas; nunca o mesmo riser perto do outro):
//   bloco 1: riser que sobe até a saída
//   bloco 2 (longe do 1º): riser-stop que para na entrada + flash de câmera na entrada
// Vídeo curto: só os dois primeiros blocos têm som. Vídeo longo (acima de 2 min, blocos a 45–60 s um do outro): a mesma
// regra segue alternando — ímpares (1, 3, 5…) com o riser até a saída, pares (2, 4, 6…) com riser-stop + flash na entrada.
export const SonsDosBlocos: React.FC<{ elementos: Elemento[] }> = ({ elementos }) => {
  const { fps, durationInFrames } = useVideoConfig();
  const js = janelasBrancas(elementos);
  const comSom = durationInFrames / fps > VIDEO_LONGO_S ? js : js.slice(0, 2);
  return (
    <>
      {comSom.map((j, i) =>
        i % 2 === 0 ? (
          <SomNoQuadro key={i} nome={`riser (fim do bloco ${i + 1})`} arquivo="sons/riser.wav" batidaS={BATIDA_S.riser} quadro={j.ateS * fps} volume={VOLUME_RISER} />
        ) : (
          <React.Fragment key={i}>
            <SomNoQuadro nome={`riser stop (entrada do bloco ${i + 1})`} arquivo="sons/riser-stop.wav" batidaS={BATIDA_S.riserPara} quadro={j.deS * fps} volume={VOLUME_RISER} />
            <SomNoQuadro nome={`flash de câmera (bloco ${i + 1})`} arquivo="sons/flash-camera.wav" batidaS={BATIDA_S.flash} quadro={j.deS * fps} volume={VOLUME_EFEITO} />
          </React.Fragment>
        ),
      )}
    </>
  );
};
