// Folha de conferência: todas as combinações e blocos brancos de um vídeo já montados, lado a lado, com a linha do
// centro em vermelho (só para conferir; não vai para o vídeo). Cada vídeo registra a sua (Folha-VideoN).
// Vídeo longo tem centenas de combinações: a folha vira páginas de 24 (uma por quadro da composição: --frame=0, 1, 2…),
// para a imagem não passar do tamanho que o navegador consegue tirar.
import React from "react";
import { AbsoluteFill, Sequence, useCurrentFrame } from "remotion";
import { E01, cssFontesE01 } from "./estilo-e01";
import { BlocoTexto, Elemento } from "./Legenda";

const COLUNAS = 3;
const ESCALA = 1 / COLUNAS;
const ALTURA_CELULA = 1100;
const POR_PAGINA = COLUNAS * 8;

const contarBlocos = (elementos: Elemento[]) => elementos.filter((e) => e.tipo === "bloco").length;
export const paginasFolha = (elementos: Elemento[]) => Math.max(1, Math.ceil(contarBlocos(elementos) / POR_PAGINA));

export const alturaFolha = (elementos: Elemento[]) => {
  const n = Math.min(POR_PAGINA, contarBlocos(elementos));
  return Math.max(2, Math.ceil((Math.max(1, Math.ceil(n / COLUNAS)) * ALTURA_CELULA * ESCALA) / 2) * 2);
};

export const Folha: React.FC<{ elementos: Elemento[] }> = ({ elementos }) => {
  const pagina = useCurrentFrame();
  const blocos = elementos.filter((e) => e.tipo === "bloco").slice(pagina * POR_PAGINA, (pagina + 1) * POR_PAGINA);
  return (
    <AbsoluteFill style={{ backgroundColor: "#111" }}>
      <style>{cssFontesE01}</style>
      {blocos.map((el, i) => (
        <div
          key={i}
          style={{
            position: "absolute",
            left: (i % COLUNAS) * E01.largura * ESCALA,
            top: Math.floor(i / COLUNAS) * ALTURA_CELULA * ESCALA,
            width: E01.largura,
            height: ALTURA_CELULA,
            transform: `scale(${ESCALA})`,
            transformOrigin: "top left",
            overflow: "hidden",
            backgroundColor: "#1d1d1d",
            outline: "4px solid #444",
            backgroundImage: "linear-gradient(to right, transparent 538px, rgba(255,80,80,0.5) 538px, rgba(255,80,80,0.5) 542px, transparent 542px)",
          }}
        >
          {/* empurra o tempo para depois de todas as entradas */}
          <Sequence from={-600} layout="none">
            {el.tipo === "bloco" ? (
              <div style={{ position: "absolute", inset: 0, backgroundColor: el.bloco.branco ? E01.cores.cartela : undefined }}>
                <BlocoTexto bloco={{ ...el.bloco, centroY: 550 }} tempoBloco={el.bloco.linhas[0].palavras[0].s} centroY={550} cor={el.bloco.branco ? E01.cores.escuro : undefined} />
              </div>
            ) : null}
          </Sequence>
        </div>
      ))}
    </AbsoluteFill>
  );
};
