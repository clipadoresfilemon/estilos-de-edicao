// Fundo do layout F (prints sobre o rosto, ficha seção 2): o próprio rosto em preto e branco, muito borrado e escurecido.
// CSS filter (grayscale/blur/brightness/contrast) — renderiza no Chrome headless do Remotion.
// O borrão puxa transparência da borda; por isso o conteúdo é ampliado (escala) dentro de um quadro com overflow hidden.
import React from "react";
import { AbsoluteFill } from "remotion";

export const PRINTS_FUNDO = {
  borrao: 38, // px na saída 1080x1920
  brilho: 0.38, // 1 = original
  contraste: 1.1,
  escala: 1.18, // esconde a borda escura que o blur cria
  veu: 0.25, // camada preta extra por cima (0..1)
};

export type FiltroPrintsFundoProps = {
  children: React.ReactNode;
  /** borrão em px da saída (padrão 38). */
  borrao?: number;
  /** brilho 0..1 (padrão 0,38; menor = mais escuro). */
  brilho?: number;
  /** véu preto por cima, 0..1 (padrão 0,25). */
  veu?: number;
  style?: React.CSSProperties;
};

export const FiltroPrintsFundo: React.FC<FiltroPrintsFundoProps> = ({
  children,
  borrao = PRINTS_FUNDO.borrao,
  brilho = PRINTS_FUNDO.brilho,
  veu = PRINTS_FUNDO.veu,
  style,
}) => (
  <AbsoluteFill style={{ overflow: "hidden", backgroundColor: "#000", ...style }}>
    <AbsoluteFill
      style={{
        filter: `grayscale(1) blur(${borrao}px) brightness(${brilho}) contrast(${PRINTS_FUNDO.contraste})`,
        transform: `scale(${PRINTS_FUNDO.escala})`,
      }}
    >
      {children}
    </AbsoluteFill>
    {veu > 0 ? <AbsoluteFill style={{ backgroundColor: `rgba(0,0,0,${veu})` }} /> : null}
  </AbsoluteFill>
);
