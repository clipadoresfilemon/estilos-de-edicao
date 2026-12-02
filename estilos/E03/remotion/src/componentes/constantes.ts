// Medidas comuns do E03 (saída vertical e bruto horizontal).
import {Easing} from 'remotion';

export const LARGURA = 1080;
export const ALTURA = 1920;
export const FPS = 30;

// Bruto horizontal (câmera parada de frente; o modelo usa o tamanho real do bruto, do desenho.json).
export const BRUTO_LARGURA = 1920;
export const BRUTO_ALTURA = 1080;

// Emenda da tela dividida: 49,5 % da altura (950 px em 1920).
export const EMENDA_Y = Math.round(ALTURA * 0.495);

export type Filtro = React.ComponentType<{children: React.ReactNode}>;

/**
 * Curva de TODO zoom contínuo do projeto (zoom lento do rosto, push-in dos B-rolls na dividida, cheio e no livro).
 * Regra do estilo: o zoom nunca é linear — começa rápido e vai terminando devagar, quase parando no fim do plano.
 * Ease-out forte (bezier 0.16, 1, 0.3, 1): recebe o progresso linear do plano (0–1) e devolve o progresso do zoom (0–1).
 * Não se aplica aos saltos de zoom (troca seca) nem à TransicaoBorrao.
 */
export const CURVA_ZOOM = Easing.bezier(0.16, 1, 0.3, 1);
