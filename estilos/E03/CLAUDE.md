# E03 — tela dividida (porta do estilo)

Vídeos falados verticais (anúncios e VSLs, de 30 s a 30 min, sempre 1080×1920): a pessoa fala de frente para a câmera; o vídeo começa em **tela dividida** (B-roll real em cima, a pessoa embaixo, headline vermelha na emenda), alterna rosto aberto e fechado em jump cuts, põe B-roll real quando a fala cita algo que dá para mostrar (tela dividida, B-roll cheio, uma janela de TV antiga, uma manchete de matéria) e tem **legenda amarela** de 1 a 3 palavras no peito. Tudo roda no Mac: transcrição local, Remotion local, render local.

**Vídeo longo** (acima de ~2 min): as mesmas regras, com os eventos por duração e os B-rolls em lotes — seção "Vídeo longo" do `PROCESSO.md`.

**"Edite esse vídeo"** = o vídeo inteiro pelo `PROCESSO.md`, do começo ao render conferido, **sem parar para pedir aprovação**. A última linha da resposta é `PRONTO: estilos/E03/renders/VideoN-E03.mp4`.

## Ler, nesta ordem
1. `PROCESSO.md` — o que fazer, em que ordem, com os comandos, os valores decididos e os briefs dos subagentes. **Começar por aqui.**
2. `PRINCIPIOS-DO-E03.md` — as regras do estilo.
3. Consulta: `referencias/FICHA-DO-ESTILO.md` — a referência medida (os princípios valem por cima dela).

## O que tem aqui
| Pasta / arquivo | O que é |
|---|---|
| `videos/` | o painel grava `VideoN.mp4` (e `VideoN-musica.*`, se houver). O trabalho de cada vídeo fica em `videos/VideoN_trabalho/` (texto, desenho em tabela, B-rolls candidatos, folha) e `videos/VideoN_analise/` (folhas de quadros) |
| `renders/` | a saída: `VideoN-E03.mp4` (versão nova = `-v2`, `-v3`…; nunca sobrescrever) |
| `remotion/` | projeto Remotion 4.0.535: `src/componentes/` (layouts, legenda, efeitos), `src/filtro/` (look do B-roll), `src/Modelo/` (o **modelo**: o código do último vídeo aprovado), `ferramentas/` (preparar, enquadramento, rascunho, B-rolls, prints, trilha, cor opcional, etapas, render), `etapas/` (a trava do render), `public/sons/` (os 5 sons do estilo) e `public/fontes/` (a Arial Rounded que o instalador copia do macOS) |

Comandos: rodar de `estilos/E03/remotion`, com o Python do pacote (`../../../py`). Studio, se precisar ver: `npx remotion studio src/index.ts` (de `estilos/E03/remotion`).
