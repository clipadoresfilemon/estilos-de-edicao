// Filtro do B-ROLL no E03 ("material encontrado", ficha seção 5): mais claro, lavado (pretos levantados), menos
// saturado e mais neutro que o rosto. Filtro SVG em sRGB (renderiza igual no Chrome headless do Remotion).
// Na referência: saturação média 0,23–0,30 (rosto 0,51) e meio-tom 61–77/255 (rosto 21).
import React, { useId } from "react";
import { AbsoluteFill } from "remotion";
import { matrizSaturacao } from "./FiltroRosto";

export const BROLL = {
  saturacao: 0.55, // com intensidade 1: 55 % da saturação original
  levantarPretos: 0.1, // o preto vira ~26/255 (lavado)
  teto: 0.86, // amplitude: o branco fica em ~0,96 (não estoura nem fica chapado)
  gama: 0.8, // <1 clareia os meios-tons
  calor: 0.015, // um quase nada de quente nos pretos, para não ficar azul ao lado do rosto
};

export type FiltroBrollProps = {
  children: React.ReactNode;
  /** 0..1 (padrão 1). 0 = B-roll original; 1 = o tratamento da ficha. Pode passar de 1 para lavar mais (até ~1,5). */
  intensidade?: number;
  style?: React.CSSProperties;
};

export const FiltroBroll: React.FC<FiltroBrollProps> = ({ children, intensidade = 1, style }) => {
  const id = "filtro-broll-" + useId().replace(/[^a-zA-Z0-9_-]/g, "");
  const k = Math.max(0, intensidade);
  const sat = Math.max(0, 1 - (1 - BROLL.saturacao) * k);
  const amp = 1 - (1 - BROLL.teto) * k;
  const exp = 1 - (1 - BROLL.gama) * k;
  const off = BROLL.levantarPretos * k;
  const c = BROLL.calor * k;
  return (
    <AbsoluteFill style={{ overflow: "hidden", ...style }}>
      <svg width={0} height={0} style={{ position: "absolute" }} aria-hidden>
        <defs>
          <filter id={id} colorInterpolationFilters="sRGB" x="0" y="0" width="100%" height="100%">
            <feColorMatrix type="matrix" values={matrizSaturacao(sat)} />
            <feComponentTransfer>
              <feFuncR type="gamma" amplitude={amp} exponent={exp} offset={off + c} />
              <feFuncG type="gamma" amplitude={amp} exponent={exp} offset={off} />
              <feFuncB type="gamma" amplitude={amp} exponent={exp} offset={Math.max(0, off - c)} />
            </feComponentTransfer>
          </filter>
        </defs>
      </svg>
      <AbsoluteFill style={{ filter: `url(#${id})` }}>{children}</AbsoluteFill>
    </AbsoluteFill>
  );
};
