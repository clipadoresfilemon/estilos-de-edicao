# Instalar (para o agente: Claude Code ou Codex)

A pessoa colou o link deste repositório e pediu para instalar. **Ela não é programadora e nunca abre o Terminal.** Faça
tudo você mesmo. Ela só clica em janelas normais do Mac (Instalar, Autorizar) e digita a senha do Mac quando uma janela
pedir. Fale com ela em frases curtas e simples, sem termo técnico, sem comando para ela copiar.

## Antes de tudo: o computador é um Mac?
Este pacote **só funciona no Mac (macOS)**. Se o computador da pessoa for **Windows** (ou Linux), **não baixe nem instale
nada** e responda só isto, com estas palavras:

> Os Estilos de Edição, por enquanto, funcionam **só no Mac**. No Windows ainda não dá para instalar: algumas ferramentas
> (a que acha o rosto e recorta a pessoa) existem só no Mac. Não instalei nada no seu computador. Assim que sair a versão
> para Windows, é só colar o mesmo link aqui de novo.

## 1. Baixar para `~/estilos-de-edicao`
Use a pasta pessoal (não a Mesa nem Documentos, que podem sincronizar com o iCloud).
- Já existe `~/estilos-de-edicao`? Atualize: `git -C ~/estilos-de-edicao pull --ff-only` (sem git, baixe o zip de novo,
  como abaixo, e copie por cima).
- Senão, baixe o zip (funciona em qualquer Mac, sem nada instalado):
  `curl -L -o /tmp/estilos.zip https://github.com/clipadoresfilemon/estilos-de-edicao/archive/refs/heads/main.zip`,
  `unzip -q -o /tmp/estilos.zip -d /tmp/estilos && mv /tmp/estilos/estilos-de-edicao-main ~/estilos-de-edicao`.

## 2. Rodar o instalador
`bash ~/estilos-de-edicao/instalar.sh` — de 10 a 30 minutos na primeira vez. Rode **em segundo plano** e acompanhe a saída
(ele espera a pessoa clicar nas janelas). Pode rodar de novo quantas vezes precisar: só faz o que falta.

- **Linha que começa com `AGUARDANDO:`** — repita para a pessoa, com as suas palavras, o que está escrito (é sempre clicar
  numa janela que acabou de abrir: Instalar, Concordo, Continuar, digitar a senha do Mac na janela, ou Autorizar no
  navegador). Diga também que é normal demorar. Continue acompanhando: o instalador segue sozinho quando ela termina.
- **Saiu com código 2:** passou o tempo de espera. Pergunte se a janela já terminou e rode o instalador de novo.
- **Outro erro:** leia a mensagem, resolva você mesmo (ex.: `brew update`, rodar de novo) e continue.
- Nunca peça para ela abrir o Terminal nem colar comando.

## 3. Conferir e abrir o painel
- `ls ~/estilos-de-edicao/ferramentas/bin` deve ter `rostos`, `recortar_corpo`, `recortar_objeto`, `mascara_video`, `rostos_e02`.
- O instalador abre o painel no navegador (http://localhost:3060). Se não abriu: `bash ~/estilos-de-edicao/ABRIR-PAINEL.command`.
- O botão "Editar vídeo" usa a conta da pessoa conectada no passo 8 do instalador. Se ela não conectou, o próprio painel
  mostra o botão **"Conectar minha conta"** (abre o navegador, ela clica em Autorizar).

## 4. Dizer para a pessoa (curto)
> Pronto! O painel abriu no navegador. Escolha um dos 3 estilos, arraste o seu vídeo e aperte **Editar vídeo**.
> Da próxima vez, abra a pasta `estilos-de-edicao` (na sua pasta pessoal, no Finder) e dê dois cliques em `ABRIR-PAINEL.command`.
> Se aparecer "Falta conectar a sua conta", clique em **Conectar minha conta** e depois em **Autorizar** no navegador.
> Se preferir, me mande aqui: "edite este vídeo no estilo E01" e arraste o vídeo.

## Se ela pedir para conectar a conta pela conversa
("conecte minha conta", "o painel pediu para conectar")
- Claude: rode `claude auth login` em segundo plano e diga: "Abri uma página no navegador: entre na sua conta e clique em
  Autorizar". Confira com `claude auth status` (`"loggedIn": true`). Se o comando `claude` não existir, instale com
  `curl -fsSL https://claude.ai/install.sh | bash` antes.
- Codex: rode `codex login` em segundo plano, com a mesma frase; confira com `codex login status`.
