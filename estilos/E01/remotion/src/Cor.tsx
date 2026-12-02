// Cor do vídeo: curvas por canal (17 pontos de 0 a 1), casadas com a imagem de referência por ferramentas/casar_cor.py
// (gravadas em src/VideoN/cor.json), e a saturação depois das curvas.
import React from "react";

export type Curvas = { r: number[]; g: number[]; b: number[] };

// Filtro SVG invisível; o vídeo usa com style={{ filter: `url(#${id})` }}.
export const FiltroCor: React.FC<{ saturacao: number; curvas: Curvas; id: string }> = ({ saturacao, curvas, id }) => (
  <svg width={0} height={0} style={{ position: "absolute" }}>
    <filter id={id} colorInterpolationFilters="sRGB">
      <feComponentTransfer>
        <feFuncR type="table" tableValues={curvas.r.join(" ")} />
        <feFuncG type="table" tableValues={curvas.g.join(" ")} />
        <feFuncB type="table" tableValues={curvas.b.join(" ")} />
      </feComponentTransfer>
      <feColorMatrix type="saturate" values={String(saturacao)} />
    </filter>
  </svg>
);
