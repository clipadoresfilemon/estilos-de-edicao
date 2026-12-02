// Estilo E01: tamanho do quadro, fontes e cores.
import { staticFile } from "remotion";

export const E01 = {
  largura: 1080,
  altura: 1920,
  fontes: {
    sans: "E01 Inter Tight", // Bold (700), arquivo variável InterTight-wght.ttf
    serifa: "E01 Instrument Serif", // Italic
  },
  cores: { branco: "#FFFFFF", escuro: "#1A1A1A", cartela: "#FEFEFE" },
  estilos: {
    destaque: { fonte: "serifa", tamanho: 190 },
  },
} as const;

// Carrega as duas fontes do estilo (public/fontes, licença OFL).
export const cssFontesE01 = `
@font-face {
  font-family: "${E01.fontes.sans}";
  src: url("${staticFile("fontes/InterTight-wght.ttf")}") format("truetype");
  font-weight: 100 900;
}
@font-face {
  font-family: "${E01.fontes.serifa}";
  src: url("${staticFile("fontes/InstrumentSerif-Italic.ttf")}") format("truetype");
  font-style: italic;
}
`;
