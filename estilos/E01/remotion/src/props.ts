// Controles de cada composição de vídeo (aparecem no painel do Studio).
import { z } from "zod";

export const propsSchema = z.object({
  video: z.string(),
  // Cor casada com a referência (curvas em src/VideoN/cor.json)
  cor: z.boolean(),
  saturacao: z.number().min(0).max(2).step(0.05),
  // Bordas desfocadas com o centro nítido
  desfoqueBordas: z.number().min(0).max(40).step(1),
  areaNitida: z.number().min(0.2).max(1).step(0.05),
  // Cantos mais escuros
  vinheta: z.number().min(0).max(1).step(0.05),
  // Texto (combinações, palavras soltas e blocos brancos)
  texto: z.boolean(),
  textoY: z.number().min(600).max(1700).step(1),
  // Até que segundo o texto aparece (o padrão é o vídeo inteiro; vale para vídeo de até 2 h)
  textoAteS: z.number().min(0).max(7200).step(0.1),
  // Zoom de entrada: aproxima, começa rápido e vai freando
  zoomEntrada: z.number().min(1).max(1.6).step(0.01),
  zoomDuracaoS: z.number().min(0.3).max(4).step(0.1),
  // Voz: o áudio do vídeo nivelado a −19,5 LUFS (ferramentas/voz.py); desligado = som original do vídeo
  vozNivelada: z.boolean(),
  // Trilha já abaixada e com o volume reto (ferramentas/trilha.py); este controle sobe ou desce ela inteira
  trilhaVolume: z.number().min(0).max(3).step(0.05),
});

export type PropsVideo = z.infer<typeof propsSchema>;
