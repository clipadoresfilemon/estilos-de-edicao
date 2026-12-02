# PROCESSO do E02 "manchete": um vídeo em 4 passos

"Edite esse vídeo" = do `videos/VideoN.mp4` ao render conferido, **sem parar para pedir aprovação**.
Serve para anúncio de 30 s e para VSL de até 30 min (vídeo acima de ~2 min: ler também "Vídeo longo", no fim).
Tudo roda de dentro de `estilos/E02/ferramentas/`, com o Python do pacote (`../../../py`). N = número do vídeo (1, 2, 3…).

## 1. Preparar (~1 min + transcrição; vídeo longo: ver a tabela no fim)
```bash
../../../py e02.py preparar N
```
Lê `videos/VideoN.mp4`, acha a posição (em pé/deitado/girado) e o rosto, faz a voz (−19,5 LUFS, dois canais, volume
reto) e já transcreve no Mac (`videos/VideoN/transcricao.json` e `videos/VideoN/texto.txt`, a fala em frases com o
tempo `[m:ss]` no começo). Imprime o começo da fala e o tempo de cada etapa. Na primeira vez a transcrição baixa o
modelo (~1,6 GB).

## 2. Criativo (o único passo do agente)
Ler o começo da fala (em vídeo longo, o `texto.txt`, não o `transcricao.json` inteiro) e escrever
`videos/VideoN/criativo.json`:
```json
{"manchete": ["LINHA DE CIMA", "LINHA DE BAIXO"], "trilha": "motivacional", "imagem": "imagens/VideoN.png"}
```
- `manchete`: duas linhas, pelos `PRINCIPIOS-DO-E02.md` (chamada de capa, até ~20 letras por linha, nada inventado).
- `trilha`: um tema de `musicas/` (`drama`, `descolada`, `emocional`, `motivacional`, `pensativa`), pelo clima da fala.
  Se o painel subiu `videos/VideoN-musica.*`, ela vale por cima do tema.
- imagem de cima:
  ```bash
  ../../../py e02.py imagem N "descrição da cena em português" --busca "scene keywords in english"
  ```
  Com o `codex` instalado, gera pela descrição (1–3 min). Sem ele (ou se falhar), baixa um B-roll pela `--busca`
  e guarda o melhor quadro (~40 s). Sem internet, usa um quadro do próprio vídeo desfocado. `--sem-codex` força o
  B-roll; `--quadro` força o quadro do vídeo.

## 3. Finalizar (render no Mac com prioridade baixa)
```bash
../../../py e02.py finalizar N
```
Monta a tela (imagem + tarja + vídeo), a legenda palavra por palavra e a trilha; renderiza
`renders/VideoN-E02.mp4` (se já existir: `-v2`, `-v3`…, nunca sobrescreve), confere e faz a folha de quadros
`renders/VideoN-E02-folha.jpg`. A última linha é `PRONTO: estilos/E02/renders/…mp4`.
A conferência para o script se faltar algo: 1080×1920, imagem e som com a mesma duração da voz, som nos dois canais,
voz perto de −19,5 LUFS por canal. Os PNGs da legenda e da tarja ficam numa pasta temporária e somem no fim.
Sem música subida e com o tema vazio em `musicas/`, o vídeo sai sem trilha e o script avisa: repetir o aviso no fim.

## 4. Conferir a folha (abrir o .jpg e olhar)
A folha tem 8 quadros espalhados pelo vídeo (16, em 2 linhas, acima de 2 min), cada um com o tempo escrito.
- Rosto inteiro, abaixo da tarja e fora da legenda, em todos os quadros (no vídeo longo a pessoa pode se mexer).
- Imagem de cima sem texto, logo grande nem marca d'água, e combinando com a manchete.
- Manchete sem erro de português, nas duas linhas (e cada manchete no trecho certo, se trocar por trecho).
Se algo falhar: corrigir (outra `--busca`, outra manchete) e rodar `finalizar` de novo (sai `-v2`).

No fim, escrever como última linha a linha `PRONTO:` que o `finalizar` imprimiu.

## Vídeo longo (anúncio ou VSL acima de ~2 min)
O processo é o mesmo; o script já se ajusta. O que muda para o agente:
- **Disco antes de tudo.** `df -h .`: além do bruto, ~2,5 GB livres a cada 30 min de vídeo (voz ~350 MB, render
  ~1,9 GB a 8 Mb/s, PNGs temporários ~30 MB). O `preparar` e o `finalizar` param com aviso se não couber; nunca apagar
  nada da pessoa para abrir espaço sem perguntar.
- **Ler o `texto.txt`**, não o `transcricao.json` (que em 30 min tem dezenas de milhares de linhas). A manchete sai do
  gancho, os primeiros 30–60 s.
- **Uma manchete o vídeo inteiro é o padrão.** Trocar por trecho só quando a fala muda claramente de assunto e cada
  trecho dura vários minutos (VSL: gancho → história → método → oferta). Aí, no `criativo.json`, além da `manchete`:
  ```json
  "manchetes": [{"de": 0, "manchete": ["…", "…"]}, {"de": "6:40", "manchete": ["…", "…"]}, {"de": "19:05", "manchete": ["…", "…"]}]
  ```
  `de` em segundos ou `"m:ss"`, tirado do `texto.txt` (no começo da frase que abre o trecho). O primeiro começa em 0.
  No máximo uma troca a cada ~3 min; troca seca, a imagem de cima é a mesma.
- **Trilha:** a faixa mais curta que o vídeo é emendada sozinha com ela mesma (3 s de cruzamento), no mesmo volume reto
  18 dB abaixo da voz. Faixa com menos de ~25 s num vídeo de 30 min (mais de 80 emendas) o script recusa: escolher
  outra mais longa.
- **Voz:** sempre volume reto. Fala baixa com algum pico alto (comum em gravação longa) recebe o mesmo ganho reto e
  um limitador só nos picos; o `preparar` escreve qual foi (`voz: … (linear)` ou `… picos limitados`). Nada a fazer.
- **Render:** imprime o andamento a cada 10%; não interromper. Acima de 3 min sai a 8 Mb/s (abaixo, 14 Mb/s).
- **Conferir a folha de 16 quadros inteira**: rosto e legenda em cada um, e a manchete certa em cada trecho.
- **Outros renders pesados no Mac ao mesmo tempo** (`uptime` com carga acima de ~12): esperar antes do `finalizar`;
  ele roda em prioridade baixa e fica bem mais lento com o Mac ocupado.

### Tempo no Mac (medido num bruto de 8 min em 1080p, Apple M4, com outros dois renders pesados rodando, carga 20–50)
| Etapa | 8 min (medido) | estimativa 1 min | 10 min | 30 min |
|---|---|---|---|---|
| preparar: enquadrar + voz | 20–43 s | ~10 s | ~40 s | ~2 min |
| preparar: transcrição (Whisper, prioridade baixa) | 14,5 min com o Mac ocupado | ~1 min | 5–18 min | 15–55 min |
| finalizar: PNGs da legenda | ~35 ms por palavra diferente (~1 mil palavras em 30 min: ~40 s) | segundos | ~20 s | ~40 s |
| finalizar: render + conferência | não medido | ~1 min | não medido | não medido |
A transcrição é o passo mais lento e o que mais sofre com o Mac ocupado (roda em prioridade baixa, de propósito): com
o Mac livre ela é bem mais rápida que a coluna medida. O render de vídeo longo ainda não foi cronometrado; até lá,
contar com o tempo real do vídeo ou mais com o Mac ocupado, e esperar o andamento que o script imprime.
