// Painel dos estilos de edição — servidor local (só Node, sem dependências).
//   node painel/servidor.mjs            → http://localhost:3060
// Recebe o vídeo, guarda em estilos/E0N/videos/VideoN.mp4 e chama o agente (Claude Code ou Codex) para editar.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { spawn, execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const RAIZ = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const PORTA = Number(process.env.PORTA || 3060);
const ESTILOS = {
  E01: { nome: "Destaque", tempo: "1 min de vídeo ≈ 30 min · VSL de 30 min ≈ 15 h (deixe rodando à noite)", resumo: "Zoom de entrada, palavras em destaque com duas fontes, blocos brancos nas trocas de assunto e cor de cinema." },
  E02: { nome: "Manchete", tempo: "1 min de vídeo ≈ 3 min · VSL de 30 min ≈ 1 h", resumo: "Imagem em cima, manchete na tarja vermelha, a pessoa embaixo e legenda amarela palavra por palavra." },
  E03: { nome: "Tela dividida", tempo: "1 min de vídeo ≈ 20 min · VSL de 30 min ≈ 4 a 5 h", resumo: "B-roll real em cima, a pessoa embaixo, legenda amarela, janela de TV e manchete de matéria." },
};
const MIME = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".mp4": "video/mp4", ".mov": "video/quicktime",
  ".jpg": "image/jpeg", ".png": "image/png", ".svg": "image/svg+xml", ".json": "application/json", ".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4" };
const PATH_EXTRA = ["/opt/homebrew/bin", "/usr/local/bin", path.join(process.env.HOME || "", ".local/bin"), path.join(process.env.HOME || "", ".claude/local")];
const ENV = { ...process.env, PATH: [...PATH_EXTRA, process.env.PATH || ""].join(":") };
const trabalhos = new Map();

function qual(cmd) {
  try { return execFileSync("/bin/sh", ["-lc", `command -v ${cmd}`], { env: ENV }).toString().trim() || null; } catch { return null; }
}
const AGENTES = () => ({ claude: qual("claude"), codex: qual("codex") });

// A conta está conectada? (o comando do Claude/Codex tem um login próprio, separado do app)
function conectado(agente, caminho) {
  if (!caminho) return false;
  try {
    if (agente === "claude") return JSON.parse(execFileSync(caminho, ["auth", "status"], { env: ENV, timeout: 15000 }).toString()).loggedIn === true;
    execFileSync(caminho, ["login", "status"], { env: ENV, timeout: 15000, stdio: "pipe" });
    return true;
  } catch { return false; }
}
function contas() {
  const a = AGENTES();
  return { claude: conectado("claude", a.claude), codex: conectado("codex", a.codex) };
}
// as opções do Codex mudam de versão para versão: lê a ajuda dele e usa o que existir
function opcoesCodex(caminho) {
  let ajuda = "";
  try { ajuda = execFileSync(caminho, ["exec", "--help"], { env: ENV, timeout: 15000 }).toString(); } catch {}
  if (ajuda.includes("--approve-for-me")) return ["--approve-for-me"];   // versões novas (já usa o sandbox de escrita na pasta)
  if (ajuda.includes("--full-auto")) return ["--full-auto"];             // versões antigas
  return ["-s", "workspace-write"];
}
let conectando = null;
function conectar(agente) {
  const a = AGENTES();
  if (!a[agente]) throw new Error(`não achei o ${agente} neste Mac`);
  if (conectando && conectando.exitCode === null) return;
  // abre a página de login no navegador; a pessoa só clica em Autorizar
  conectando = spawn(a[agente], agente === "claude" ? ["auth", "login"] : ["login"], { env: ENV, stdio: ["ignore", "pipe", "pipe"] });
  const log = fs.createWriteStream(path.join(RAIZ, ".login.log"), { flags: "a" });
  conectando.stdout.pipe(log); conectando.stderr.pipe(log);
  setTimeout(() => { if (conectando && conectando.exitCode === null) conectando.kill("SIGTERM"); }, 10 * 60 * 1000);
}

function json(res, cod, obj) { res.writeHead(cod, { "Content-Type": "application/json" }); res.end(JSON.stringify(obj)); }
function dentro(rel) {
  const p = path.resolve(RAIZ, rel || "");
  if (!p.startsWith(RAIZ + path.sep)) throw new Error("fora da pasta");
  return p;
}
function corpo(req) {
  return new Promise((ok, erro) => { let s = ""; req.on("data", (c) => (s += c)); req.on("end", () => { try { ok(s ? JSON.parse(s) : {}); } catch (e) { erro(e); } }); });
}
function proximoVideo(estilo) {
  const pasta = path.join(RAIZ, "estilos", estilo, "videos");
  fs.mkdirSync(pasta, { recursive: true });
  let n = 1;
  for (const f of fs.readdirSync(pasta)) { const m = f.match(/^Video(\d+)/); if (m) n = Math.max(n, Number(m[1]) + 1); }
  return `Video${n}`;
}
function renders() {
  const lista = [];
  for (const e of Object.keys(ESTILOS)) {
    const pasta = path.join(RAIZ, "estilos", e, "renders");
    if (!fs.existsSync(pasta)) continue;
    for (const f of fs.readdirSync(pasta)) {
      if (!/\.mp4$/i.test(f) || f.startsWith(".")) continue;
      const st = fs.statSync(path.join(pasta, f));
      lista.push({ estilo: e, arquivo: `estilos/${e}/renders/${f}`, nome: f, quando: st.mtimeMs, mb: +(st.size / 1e6).toFixed(1) });
    }
  }
  return lista.sort((a, b) => b.quando - a.quando);
}
function servirArquivo(req, res, arq) {
  if (!fs.existsSync(arq) || !fs.statSync(arq).isFile()) { res.writeHead(404); return res.end("não achei"); }
  const tam = fs.statSync(arq).size, tipo = MIME[path.extname(arq).toLowerCase()] || "application/octet-stream";
  const r = req.headers.range && /bytes=(\d*)-(\d*)/.exec(req.headers.range);
  if (r) {
    const ini = r[1] ? Number(r[1]) : 0, fim = r[2] ? Math.min(Number(r[2]), tam - 1) : tam - 1;
    res.writeHead(206, { "Content-Type": tipo, "Content-Range": `bytes ${ini}-${fim}/${tam}`, "Accept-Ranges": "bytes", "Content-Length": fim - ini + 1 });
    return fs.createReadStream(arq, { start: ini, end: fim }).pipe(res);
  }
  res.writeHead(200, { "Content-Type": tipo, "Content-Length": tam, "Accept-Ranges": "bytes" });
  fs.createReadStream(arq).pipe(res);
}

// Transforma a saída do agente (stream-json do Claude ou --json do Codex) em linhas legíveis.
function legivel(linha) {
  let j;
  try { j = JSON.parse(linha); } catch { return linha.trim() ? [linha.trim()] : []; }
  const out = [];
  const msg = j.message || j.item || j.msg || {};
  const conteudo = Array.isArray(msg.content) ? msg.content : [];
  for (const c of conteudo) {
    if (c.type === "text" && c.text) out.push(c.text.trim());
    if (c.type === "tool_use") {
      const i = c.input || {};
      out.push("→ " + (i.description || (i.command ? `$ ${String(i.command).slice(0, 140)}` : "") || i.file_path || c.name));
    }
  }
  if (msg.type === "agent_message" && msg.text) out.push(msg.text.trim());
  if (msg.type === "command_execution" && msg.command && j.type === "item.started") out.push(`→ $ ${String(msg.command).slice(0, 140)}`);
  if (j.type === "result" && j.result) out.push(String(j.result).trim());
  return out.filter(Boolean);
}

function editar({ estilo, video, agente, cortar }) {
  const ags = AGENTES();
  if (!ags[agente]) throw new Error(`não achei o ${agente} neste Mac`);
  if (!conectado(agente, ags[agente])) throw new Error("conta-desconectada");
  const corte = cortar
    ? `Antes de tudo, corte os silêncios: ./py ferramentas/cortar_silencios.py estilos/${estilo}/videos/${video}.mp4 (o original fica como ${video}-bruto.mp4). `
    : "O vídeo já está cortado: não corte silêncios. ";
  const prompt = `Edite o vídeo estilos/${estilo}/videos/${video}.mp4 no estilo ${estilo}. ${corte}Siga o AGENTS.md da raiz e a porta estilos/${estilo}/CLAUDE.md, ` +
    `do começo ao render, sem parar para pedir aprovação. No fim, escreva a linha "PRONTO: <caminho do render>".`;
  const args = agente === "claude"
    ? ["-p", prompt, "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits",
       "--allowedTools", "Bash", "Read", "Write", "Edit", "Glob", "Grep", "Task", "TodoWrite", "WebFetch", "WebSearch"]
    : ["exec", "--json", "--skip-git-repo-check", ...opcoesCodex(ags.codex), "-c", "sandbox_workspace_write.network_access=true", prompt];
  const id = `${estilo}-${video}-${Date.now()}`;
  const log = path.join(RAIZ, "estilos", estilo, "videos", `${video}.log`);
  const t = { id, estilo, video, agente, inicio: Date.now(), linhas: [], estado: "editando", render: null, prompt };
  const cache = path.join(RAIZ, ".cache");
  const env = { ...ENV, HF_HOME: path.join(cache, "huggingface"), XDG_CACHE_HOME: cache, npm_config_cache: path.join(cache, "npm") };
  const p = spawn(ags[agente], args, { cwd: RAIZ, env, stdio: ["ignore", "pipe", "pipe"] });
  const fluxo = fs.createWriteStream(log, { flags: "a" });
  let resto = "";
  const ler = (buf) => {
    fluxo.write(buf);
    resto += buf.toString();
    const partes = resto.split("\n");
    resto = partes.pop();
    for (const l of partes) for (const s of legivel(l)) {
      t.linhas.push(s);
      const m = s.match(/PRONTO:\s*(estilos\/\S+?\.mp4)/);
      if (m) t.render = m[1];
    }
    if (t.linhas.length > 400) t.linhas = t.linhas.slice(-400);
  };
  p.stdout.on("data", ler);
  p.stderr.on("data", ler);
  p.on("close", (cod) => {
    fluxo.end();
    if (!t.render) { const r = renders().find((x) => x.estilo === estilo && x.nome.startsWith(video + "-") && x.quando > t.inicio); if (r) t.render = r.arquivo; }
    t.estado = t.render ? "pronto" : cod === 0 ? "terminou" : "erro";
    t.fim = Date.now();
  });
  t.parar = () => p.kill("SIGTERM");
  trabalhos.set(id, t);
  return t;
}

const servidor = http.createServer(async (req, res) => {
  const u = new URL(req.url, `http://localhost:${PORTA}`);
  try {
    if (req.method === "GET" && (u.pathname === "/" || u.pathname === "/index.html")) return servirArquivo(req, res, path.join(RAIZ, "painel", "index.html"));
    if (req.method === "GET" && u.pathname === "/api/estado") {
      return json(res, 200, { estilos: ESTILOS, agentes: AGENTES(), contas: contas(), renders: renders(),
        trabalhos: [...trabalhos.values()].map(({ parar, linhas, ...t }) => ({ ...t, ultima: linhas.at(-1) || "" })) });
    }
    if (req.method === "GET" && u.pathname === "/arquivo") return servirArquivo(req, res, dentro(u.searchParams.get("caminho")));
    if (req.method === "GET" && u.pathname.startsWith("/exemplos/")) return servirArquivo(req, res, dentro(u.pathname.slice(1)));
    if (req.method === "POST" && u.pathname === "/api/enviar") {
      const estilo = u.searchParams.get("estilo"), tipo = u.searchParams.get("tipo") || "video";
      if (!ESTILOS[estilo]) return json(res, 400, { erro: "estilo inválido" });
      const ext = (path.extname(u.searchParams.get("nome") || "").toLowerCase() || (tipo === "video" ? ".mp4" : ".mp3")).replace(/[^.a-z0-9]/g, "");
      const video = tipo === "video" ? proximoVideo(estilo) : u.searchParams.get("video");
      if (!/^Video\d+$/.test(video || "")) return json(res, 400, { erro: "vídeo inválido" });
      const destino = path.join(RAIZ, "estilos", estilo, "videos", tipo === "video" ? `${video}.mp4` : `${video}-musica${ext}`);
      const tmp = destino + ".parcial";
      const w = fs.createWriteStream(tmp);
      req.pipe(w);
      w.on("finish", () => {
        if (tipo === "video" && ext !== ".mp4") {
          // .mov e outros: converte o contêiner para .mp4 sem recodificar (rápido)
          try { execFileSync("ffmpeg", ["-v", "error", "-y", "-i", tmp, "-c", "copy", "-movflags", "+faststart", "-f", "mp4", destino], { env: ENV }); fs.unlinkSync(tmp); }
          catch { fs.renameSync(tmp, destino); }
        } else fs.renameSync(tmp, destino);
        json(res, 200, { video, arquivo: path.relative(RAIZ, destino) });
      });
      w.on("error", (e) => json(res, 500, { erro: String(e) }));
      return;
    }
    if (req.method === "POST" && u.pathname === "/api/conectar") {
      const b = await corpo(req);
      conectar(b.agente === "codex" ? "codex" : "claude");
      return json(res, 200, { ok: true });
    }
    if (req.method === "GET" && u.pathname === "/api/contas") return json(res, 200, contas());
    if (req.method === "POST" && u.pathname === "/api/editar") {
      const b = await corpo(req);
      if (!ESTILOS[b.estilo] || !/^Video\d+$/.test(b.video || "")) return json(res, 400, { erro: "pedido inválido" });
      const t = editar(b);
      return json(res, 200, { id: t.id });
    }
    if (req.method === "GET" && u.pathname.startsWith("/api/trabalho/")) {
      const t = trabalhos.get(decodeURIComponent(u.pathname.split("/").pop()));
      if (!t) return json(res, 404, { erro: "não achei" });
      const { parar, ...resto } = t;
      return json(res, 200, { ...resto, linhas: t.linhas.slice(-80), agora: Date.now() });
    }
    if (req.method === "POST" && u.pathname.startsWith("/api/parar/")) {
      const t = trabalhos.get(decodeURIComponent(u.pathname.split("/").pop()));
      if (t && t.estado === "editando") { t.parar(); t.estado = "parado"; }
      return json(res, 200, { ok: true });
    }
    if (req.method === "POST" && u.pathname === "/api/finder") {
      const b = await corpo(req);
      spawn("open", ["-R", dentro(b.caminho)]);
      return json(res, 200, { ok: true });
    }
    res.writeHead(404); res.end("não achei");
  } catch (e) {
    json(res, 500, { erro: String(e.message || e) });
  }
});

servidor.on("error", (e) => {
  if (e.code === "EADDRINUSE") { console.log(`O painel já está aberto: http://localhost:${PORTA}`); process.exit(0); }
  throw e;
});
servidor.listen(PORTA, "127.0.0.1", () => console.log(`Painel pronto: http://localhost:${PORTA}`));
