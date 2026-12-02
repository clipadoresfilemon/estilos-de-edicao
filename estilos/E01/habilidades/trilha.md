# E01 — trilha

Escolher o tema pela transcrição (variando entre vídeos), achar o melhor trecho da música (a subida cair num momento forte),
abaixar e deixar o volume linear. Etapa 8 do `../PROCESSO.md`. Ferramenta: `remotion/ferramentas/trilha.py`.

1. **Tema** pela transcrição: `descolada` (leve, rápido, humor), `drama` (tensão, perda, virada), `emocional` (história
   pessoal, superação), `motivacional` (persistência, trabalho, resultado), `pensativa` (reflexão, conselho calmo).
   **Variar:** não repetir a faixa do vídeo anterior (`../trilhas-usadas.md`; o `trilha.py` já põe a última por último).
2. **Faixa, nesta ordem:** 1) `videos/VideoN-musica.*` (enviada pelo painel); 2) uma faixa de `musicas/<tema>/` na raiz do
   pacote; 3) nenhuma → o `trilha.py` grava "sem trilha", o vídeo sai sem música e o editor avisa no fim.
3. **Do começo ao fim:** a música toca desde o 1º quadro até o fim do vídeo, sempre `--de 0` (nunca começa no meio deixando o
   início sem música). **Melhor trecho:** só pelo `--corte` (o ponto da faixa que toca no 1º quadro). Sem `--corte`, o
   `trilha.py` mede a energia da faixa (RMS a cada 1 s), acha onde ela cresce e escolhe o corte que faz a subida cair na
   entrada do 2º bloco branco (sem ele, a do 1º) e que deixa a trilha reta. Uma parada seca da faixa no meio do vídeo não
   fica reta e a trava recusa: outro corte ou outra faixa. Ver a energia: `--energia <faixa>`.
   **Faixa mais curta que o vídeo** (o normal num anúncio longo ou numa VSL): o `trilha.py` **emenda** — quando a faixa
   acaba, volta ao começo útil dela (sem o silêncio do começo nem a queda do fim) com uma fusão de 2 s, quantas vezes
   precisar, e avisa quantas emendas fez (`emendas` no `trilha.json`). A trilha continua do começo ao fim e reta (a trava
   confere o nível a cada 4 s no vídeo inteiro). Preferir faixas longas e sem parada seca; num vídeo de 10 a 30 min, uma
   faixa de 2–3 min emendada várias vezes cansa menos se for de clima constante.
4. **Abaixar e deixar linear (regra do estilo):**
   ```
   ../../../py ferramentas/trilha.py VideoN --tema <tema>                  # automático
   ../../../py ferramentas/trilha.py VideoN --musica <faixa> --corte <s>   # à mão
   ```
   Grava `public/VideoN/trilha.wav` pronta: 18 dB abaixo da voz (a voz já no padrão −19,5 LUFS), reta (abaixa onde a música
   cresce e sobe onde ela é baixa, até +12 dB), entrada de 0,4 s e saída de 1,2 s. A composição toca esse arquivo com
   `volume = trilhaVolume` (1). Conferir `nivelA4s` em `src/VideoN/trilha.json`. A faixa usada é anotada em `trilhas-usadas.md`.
5. **Marcar:** `../../../py ferramentas/etapas.py marcar VideoN trilha` — a trava confere que a trilha está reta (±3 dB do
   alvo) e a voz no padrão (ou aceita "sem trilha", com aviso).
