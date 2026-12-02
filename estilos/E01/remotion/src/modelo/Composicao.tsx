// MODELO do E01 (o código do último vídeo aprovado, sem os arquivos dele). Não registrar este arquivo no Root.tsx:
// para um vídeo novo, ferramentas/novo_video.py copia esta pasta para src/VideoN/, preenche as constantes abaixo e
// registra a cópia. Os dados de cada vídeo ficam nos JSON ao lado (texto, trilha, enquadramento, cor) e no Desenho.tsx.
import React, { useMemo } from "react";
import { AbsoluteFill, Audio, Composition, Easing, interpolate, OffthreadVideo, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { E01, cssFontesE01 } from "../estilo-e01";
import { Curvas, FiltroCor } from "../Cor";
import { Elemento, Legenda } from "../Legenda";
import { BlocosBrancos, ClikDoTexto, janelasBrancas, PiscadaCorpo, SAIDA_S, SonsDoInicio, SonsDosBlocos } from "../Hook";
import { Folha, alturaFolha, paginasFolha } from "../Folha";
import { propsSchema, PropsVideo } from "../props";
import { DESENHOS, Desenho } from "./Desenho";
import texto from "./texto.json";
import trilha from "./trilha.json";
import enquadramento from "./enquadramento.json";
import cor from "./cor.json";

// ---- constantes do vídeo (novo_video.py preenche pelo ffprobe) ----
const VIDEO = "VideoN";
const FPS = 30;
const QUADROS = 300;
const LARGURA_ORIGINAL = 1920; // já em pé quando o arquivo tem marca de rotação
const ALTURA_ORIGINAL = 1080;
// ---- fim das constantes ----

const ID_COR = `cor-${VIDEO.toLowerCase()}`;
const CURVAS = cor as Curvas;
// subida do vídeo quando o rosto está baixo, e o passo para o lado quando o zoom maior cortaria a cabeça (enquadramento.py)
const SUBIDA = enquadramento.subida;
const LADO = enquadramento.lado;
const ELEMENTOS = texto as Elemento[];
const JANELAS = janelasBrancas(ELEMENTOS);
type Movimento = { de: number; ate: number; c0: number; c1: number; lin?: boolean };
const MOVIMENTOS = enquadramento.movimentos as Movimento[];

export const Composicao = () => (
  <>
    <Composition
      id={`E01-${VIDEO}`}
      component={VideoE01}
      schema={propsSchema}
      defaultProps={{
        video: `${VIDEO}/video.mp4`,
        cor: true,
        saturacao: 1.3,
        desfoqueBordas: 5,
        areaNitida: 0.7,
        vinheta: 0.2,
        texto: true,
        textoY: 1150,
        textoAteS: Math.ceil(QUADROS / FPS) + 1, // o vídeo inteiro (curto ou longo)
        zoomEntrada: enquadramento.zoom, // 1,18; maior só quando a subida do rosto pede
        zoomDuracaoS: 2,
        vozNivelada: true,
        trilhaVolume: 1,
      }}
      durationInFrames={QUADROS}
      fps={FPS}
      width={E01.largura}
      height={E01.altura}
    />
    {/* uma página por quadro (vídeo longo tem muitas combinações): --frame=0, 1, 2… */}
    <Composition id={`Folha-${VIDEO}`} component={FolhaDoVideo} durationInFrames={paginasFolha(ELEMENTOS)} fps={30} width={E01.largura} height={alturaFolha(ELEMENTOS)} />
  </>
);

const FolhaDoVideo: React.FC = () => <Folha elementos={ELEMENTOS} />;

export const VideoE01: React.FC<PropsVideo> = ({
  video,
  cor: comCor,
  saturacao,
  desfoqueBordas,
  areaNitida,
  vinheta,
  texto: comTexto,
  textoY,
  textoAteS,
  zoomEntrada,
  zoomDuracaoS,
  vozNivelada,
  trilhaVolume,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const elementosVisiveis = useMemo(() => ELEMENTOS.filter((el) => (el.tipo === "palavra" ? el.p : el.bloco.linhas[0].palavras[0]).s < textoAteS), [textoAteS]);
  // zoom de entrada: 1 → zoomEntrada em 2 s, rápido no começo e freando
  const tZoom = interpolate(frame, [0, zoomDuracaoS * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });
  // volta de cada bloco branco: o vídeo volta em 1,40× e faz zoom out até 1,18×, mesma curva, borrão 8→0
  const ZOOM_VOLTA = 0.22;
  const t = frame / fps;
  let extraVolta = 0;
  let borraoVolta = 0;
  for (const j of JANELAS) {
    const ini = j.ateS - SAIDA_S;
    if (t >= ini && t < ini + zoomDuracaoS) {
      const p = interpolate(t, [ini, ini + zoomDuracaoS], [0, 1], { easing: Easing.bezier(0.16, 1, 0.3, 1) });
      extraVolta = ZOOM_VOLTA * (1 - p);
      borraoVolta = interpolate(t, [ini, ini + 0.35], [8, 0], { extrapolateRight: "clamp" });
    }
  }
  const escalaZoom = 1 + (zoomEntrada - 1) * tZoom + extraVolta;
  const borraoZoom = Math.max(interpolate(frame, [0, 0.35 * fps], [5, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }), borraoVolta);

  // vídeo preenchendo a altura do quadro em pé; o recorte acompanha a cabeça (ferramentas/enquadramento.py)
  const escala = E01.altura / ALTURA_ORIGINAL;
  const larguraEscalada = LARGURA_ORIGINAL * escala;
  const maxDesloc = Math.max(0, larguraEscalada - E01.largura);
  const centroRecorte = (() => {
    let v = enquadramento.centroInicial;
    for (const m of MOVIMENTOS) {
      if (t >= m.ate) v = m.c1;
      else if (t > m.de) {
        const p = (t - m.de) / (m.ate - m.de);
        return m.c0 + (m.c1 - m.c0) * (m.lin ? p : p * p * (3 - 2 * p));
      }
    }
    return v;
  })();
  const left = LADO - Math.min(maxDesloc, Math.max(0, larguraEscalada * centroRecorte - E01.largura / 2));
  const estiloVideo: React.CSSProperties = { position: "absolute", top: 0, left, width: larguraEscalada, height: E01.altura };
  const filtroCor = comCor ? `url(#${ID_COR})` : "none";
  // Cada camada filtrada corta o que passa do quadro (overflow: hidden): o vídeo deitado fica com ~3400 px de largura e,
  // sem o corte, a cor e o desfoque seriam calculados na largura inteira, 3× mais trabalho em todo quadro (pesa num
  // vídeo de 30 min). A camada desfocada tem scale(1.04), então a borda do corte fica fora da tela.
  // centro nítido: elipse opaca no meio que some até as bordas desfocadas
  const fim = Math.min(100, areaNitida * 100 + 30);
  const mascara = `radial-gradient(ellipse 62% 80% at 56% 58%, black ${areaNitida * 100}%, transparent ${fim}%)`;

  return (
    <AbsoluteFill style={{ backgroundColor: "black" }}>
      <style>{cssFontesE01}</style>
      <FiltroCor saturacao={saturacao} curvas={CURVAS} id={ID_COR} />

      <AbsoluteFill style={{ translate: `0px ${-SUBIDA * tZoom}px` }}>
        <AbsoluteFill style={{ scale: String(escalaZoom), transformOrigin: "50% 32%", filter: borraoZoom > 0.05 ? `blur(${borraoZoom}px)` : undefined }}>
          {desfoqueBordas > 0 ? (
            <>
              <AbsoluteFill style={{ filter: `${filtroCor} blur(${desfoqueBordas}px)`, transform: "scale(1.04)", overflow: "hidden" }}>
                <OffthreadVideo src={staticFile(video)} style={estiloVideo} muted={vozNivelada} />
              </AbsoluteFill>
              <AbsoluteFill style={{ filter: filtroCor, WebkitMaskImage: mascara, maskImage: mascara, overflow: "hidden" }}>
                <OffthreadVideo src={staticFile(video)} style={estiloVideo} muted />
              </AbsoluteFill>
            </>
          ) : (
            <AbsoluteFill style={{ filter: filtroCor, overflow: "hidden" }}>
              <OffthreadVideo src={staticFile(video)} style={estiloVideo} muted={vozNivelada} />
            </AbsoluteFill>
          )}
          {/* duas piscadas brancas só no corpo (máscaras em public/VideoN/mascaras) */}
          <PiscadaCorpo pasta={`${VIDEO}/mascaras`} />
        </AbsoluteFill>
      </AbsoluteFill>

      {vinheta > 0 ? (
        <AbsoluteFill style={{ background: `radial-gradient(ellipse 75% 65% at 50% 45%, transparent 55%, rgba(0,0,0,${vinheta}) 100%)` }} />
      ) : null}

      {/* animações em desenho (1 a 2 no vídeo curto, ~1 a cada 2–3 min no longo; dados em Desenho.tsx) */}
      {DESENHOS.map((d, i) => (
        <Sequence key={i} from={Math.floor(d.deS * FPS)} durationInFrames={Math.max(1, Math.ceil((d.ateS - d.deS) * FPS))} name={`desenho: ${d.nome}`} layout="none">
          <Desenho desenho={d} />
        </Sequence>
      ))}

      <BlocosBrancos elementos={ELEMENTOS} />
      <SonsDosBlocos elementos={ELEMENTOS} />
      {vozNivelada ? <Audio src={staticFile(`${VIDEO}/voz.wav`)} name="voz" /> : null}
      {/* trilha do começo ao fim; o arquivo já vem cortado, abaixado e linear (ferramentas/trilha.py) */}
      {trilhaVolume > 0 && trilha.arquivo ? (
        <Sequence from={Math.round(trilha.deS * FPS)} name="trilha" layout="none">
          <Audio src={staticFile(trilha.arquivo)} volume={Math.min(1, trilhaVolume)} />
        </Sequence>
      ) : null}
      <SonsDoInicio riserParaS={JANELAS[0]?.deS} />
      <ClikDoTexto elementos={ELEMENTOS} />

      {comTexto ? (
        <Legenda elementos={elementosVisiveis} centroY={textoY} />
      ) : null}
    </AbsoluteFill>
  );
};
