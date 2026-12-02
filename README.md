# ✂ Estilos de Edição

**App de edição de vídeo para anúncios e VSLs, de 30 segundos a 30 minutos.** Você escolhe o estilo, sobe o vídeo e aperta
editar: a IA corta os silêncios e edita tudo no seu Mac. Funciona com o **Claude** (Claude Code) e com o **ChatGPT**
(Codex). Só para **macOS**.

| E01 · Destaque | E02 · Manchete | E03 · Tela dividida |
|:---:|:---:|:---:|
| <img src="exemplos/E01.svg" width="200"> | <img src="exemplos/E02.svg" width="200"> | <img src="exemplos/E03.svg" width="200"> |
| zoom de entrada, palavras em destaque com duas fontes, blocos brancos nas trocas de assunto | imagem em cima, manchete na tarja vermelha, legenda amarela palavra por palavra | B-roll real em cima, a pessoa embaixo, legenda amarela, janela de TV |

Saída vertical (1080×1920). O vídeo de entrada é alguém falando para a câmera, deitado ou em pé.

---

## Instalar em 1 passo (Mac)

Abra o **Claude Code** (app do Claude, aba **Code**) ou o **Codex** (app do ChatGPT) e cole:

```
Instale os Estilos de Edição para mim: https://github.com/clipadoresfilemon/estilos-de-edicao
Baixe para a pasta ~/estilos-de-edicao e siga o INSTALAR.md de lá até o painel abrir no navegador.
Eu não sei programar: não me peça para abrir o Terminal nem colar comando. Se precisar de mim, me diga só em qual botão clicar.
```

> **No Codex:** antes de colar, mude o modo para **Acesso total** (Full access), para ele poder instalar os programas.

Quando terminar, o **painel** abre sozinho no navegador:

1. escolha um dos 3 estilos;
2. arraste o seu vídeo e diga se ele **já está cortado** ou se é para **cortar os silêncios** (tira o máximo de pausa,
   sem cortar nenhuma palavra);
3. se quiser, escolha uma música;
4. aperte **Editar vídeo**. O vídeo pronto aparece ali mesmo.

Se aparecer uma janela do Mac pedindo para instalar algo, clique em **Instalar** e digite a senha do Mac na janela (só na
primeira vez). Se o painel disser **"Falta conectar a sua conta"**, clique em **Conectar minha conta** e depois em **Autorizar**
no navegador:

<img src="docs/conectar-conta.png" width="480">

Da próxima vez: dois cliques em **`ABRIR-PAINEL.command`**, na pasta `estilos-de-edicao` (na sua pasta pessoal).

### Prefere pelo chat?
Na conversa do Claude Code ou do Codex: **"Edite este vídeo no estilo E01"** e arraste o vídeo. Só cortar os silêncios:
**"Corta os silêncios deste vídeo"**.

---

## O que vem junto
- os 3 estilos, com o processo completo de cada um, para vídeo curto e para vídeo longo (`estilos/E01`, `E02`, `E03`);
- a skill **cortar silêncios** (`habilidades/cortar-silencios/`), que também funciona sozinha;
- o **Remotion** (o editor por código) e todas as ferramentas: transcrição no próprio Mac (Whisper), enquadramento que
  segue o rosto, busca e download de B-roll, trilha nivelada embaixo da voz;
- o painel (`painel/`), que abre no navegador.

**Música:** você escolhe no painel (ou deixa as suas em `musicas/<clima>/`). Sem música, o vídeo sai só com o áudio dele.

**Efeitos sonoros:** não vêm junto (licença dos bancos de som). O vídeo sai certo sem eles; para usar os seus, troque os
arquivos em `estilos/E01/remotion/public/sons/` e `estilos/E03/remotion/public/sons/` pelo mesmo nome (veja o `LEIA.md` de lá).

## Perguntas
- **Precisa pagar alguma coisa?** Não: tudo roda no seu Mac. Só precisa do plano do Claude (Pro ou acima) ou do ChatGPT
  (Plus ou acima).
- **Instalar demora?** De 10 a 30 minutos, só na primeira vez. Deixe uns 6 GB livres.
- **Quanto demora cada vídeo?** Depende do estilo e da duração (medido num Mac M4 ocupado; com o
  Mac livre tende a ser menos): **E02** ≈ 3 min por minuto de vídeo; **E03** ≈ 20 min para 1 min e 4 a 5 h para 30 min
  (inclui buscar os B-rolls); **E01** ≈ 30 min por minuto de vídeo (VSL longa: deixe rodando à noite). Cortar os silêncios
  leva poucos minutos. Dá para usar o Mac enquanto isso.
- **Windows?** Não. A detecção de rosto usa o Vision, que só existe no macOS.
- **Onde ficam os vídeos?** `~/estilos-de-edicao/estilos/E0N/renders/`.
- **Atualizar:** peça ao Claude/Codex "atualize os Estilos de Edição" (ele roda `git pull` e o instalador de novo).
