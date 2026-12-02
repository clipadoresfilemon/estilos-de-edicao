# Instalar (para o agente: Claude Code ou Codex)

A pessoa colou o link deste repositório e pediu para instalar. Faça tudo sozinho; ela só age se o Mac pedir senha.
Fale com ela em frases curtas e simples (ela pode não ser técnica).

## 1. Baixar para `~/estilos-de-edicao`
Use a pasta pessoal (não a Mesa nem Documentos, que podem sincronizar com o iCloud).
- Já existe `~/estilos-de-edicao/.git`? Atualize: `git -C ~/estilos-de-edicao pull --ff-only`.
- Senão: `git clone https://github.com/clipadoresfilemon/estilos-de-edicao.git ~/estilos-de-edicao`
- Sem git (o Mac pede as "Ferramentas de Linha de Comando"): baixe o zip
  `curl -L -o /tmp/estilos.zip https://github.com/clipadoresfilemon/estilos-de-edicao/archive/refs/heads/main.zip`,
  `unzip -q /tmp/estilos.zip -d /tmp/estilos && mv /tmp/estilos/estilos-de-edicao-main ~/estilos-de-edicao`.

## 2. Rodar o instalador
`bash ~/estilos-de-edicao/instalar.sh` — demora de 10 a 30 minutos na primeira vez (programas, Remotion e o modelo de
transcrição de ~1,6 GB). Rode em segundo plano ou com o tempo limite máximo, e acompanhe a saída. Ele pode rodar de novo
quantas vezes precisar: só faz o que falta.

- **Saiu com `PRECISA_HOMEBREW` (código 2):** o Mac não tem o Homebrew, que precisa da senha do Mac. Mostre para a pessoa,
  num bloco para copiar, a linha que o instalador imprimiu, e diga: "Abra o app Terminal (Cmd + Espaço, digite Terminal),
  cole esta linha, aperte Enter e digite a senha do Mac quando pedir (as letras não aparecem, é normal). Quando terminar,
  me avise." Depois que ela avisar, rode o instalador de novo.
- **Janela "Ferramentas de Linha de Comando" da Apple:** peça para ela clicar em Instalar e avisar quando acabar; rode de novo.
- **Outro erro:** leia a mensagem, resolva (ex.: `brew update`, rodar de novo) e continue. Não peça para ela mexer no Terminal
  se você mesmo consegue resolver.

## 3. Conferir e abrir o painel
- `ls ~/estilos-de-edicao/ferramentas/bin` deve ter `rostos`, `recortar_corpo`, `recortar_objeto`, `mascara_video`, `rostos_e02`.
- O instalador abre o painel no navegador (http://localhost:3060). Se não abriu: `bash ~/estilos-de-edicao/ABRIR-PAINEL.command`.
- No Claude Code do app (aba Code), você também pode abrir o painel no navegador do próprio app.

## 4. Dizer para a pessoa (curto)
> Pronto! O painel abriu no navegador. Escolha um dos 3 estilos, arraste o seu vídeo e aperte **Editar vídeo**.
> Da próxima vez, é só dar dois cliques em `ABRIR-PAINEL.command`, na pasta `estilos-de-edicao` (na sua pasta pessoal).
> Se preferir, me mande aqui: "edite este vídeo no estilo E01" e arraste o vídeo.

Se ela tiver músicas, explique em uma linha que elas vão em `~/estilos-de-edicao/musicas/<clima>/` (ou sobem pelo painel).
