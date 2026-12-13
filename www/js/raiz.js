"use strict";

// Tela Raiz: a árvore completa do app (www/, atenaspy/, tests/…) no mesmo
// painel de edição, com o log e os controles do servidor no pé.

const CHAVE_LOG = "atenas.raiz.log.minimizado";

const el = {
  status: document.getElementById("status"),
  abrir: document.getElementById("abrir"),
  nomeNovo: document.getElementById("novoNome"),
  base64: document.getElementById("base64"),
  entrada: document.getElementById("arquivo"),
  log: document.getElementById("log"),
  blocoLog: document.getElementById("blocoLog"),
  alternarLog: document.getElementById("alternarLog"),
};

const painel = AtenasPainel.criar({
  dirInicial: "",
  aoAbrir: (dados) => { el.abrir.disabled = !ehPagina(dados.caminho); },
});

/* ---------------- arquivos ---------------- */

// Só página servida direto de www/ pode ser aberta nesta tela.
function ehPagina(caminho) {
  return /^www\/[\w.-]+\.html$/.test(caminho || "");
}

function caminhoPedido() {
  const nome = el.nomeNovo.value.trim();
  if (!nome) {
    Atenas.status(el.status, "informe um nome", "erro");
    return "";
  }
  return (painel.estado.dir ? painel.estado.dir + "/" : "") + nome;
}

function avisar(texto, tipo) {
  Atenas.status(el.status, texto, tipo);
}

async function criarArquivo() {
  const caminho = caminhoPedido();
  if (!caminho) { return; }
  try {
    await Atenas.enviar("/api/arquivo", { caminho, conteudo: "" });
    el.nomeNovo.value = "";
    avisar("criado: " + caminho, "ok");
    painel.abrir(caminho);
  } catch (erro) { avisar("erro: " + erro.message, "erro"); }
}

async function criarPasta() {
  const caminho = caminhoPedido();
  if (!caminho) { return; }
  try {
    await Atenas.enviar("/api/pasta", { caminho });
    el.nomeNovo.value = "";
    avisar("pasta criada: " + caminho, "ok");
    painel.carregarPasta(painel.estado.dir);
  } catch (erro) { avisar("erro: " + erro.message, "erro"); }
}

async function renomear() {
  const nome = el.nomeNovo.value.trim();
  if (!nome) { avisar("informe um nome", "erro"); return; }
  if (!painel.estado.caminho) { return; }
  const base = painel.estado.caminho.split("/").slice(0, -1).join("/");
  const destino = (base ? base + "/" : "") + nome;
  try {
    await Atenas.enviar("/api/renomear", { de: painel.estado.caminho, para: destino });
    el.nomeNovo.value = "";
    avisar("renomeado para: " + destino, "ok");
    painel.carregarPasta(painel.estado.dir);
  } catch (erro) { avisar("erro: " + erro.message, "erro"); }
}

async function apagar() {
  if (!painel.estado.caminho) { return; }
  try {
    await Atenas.enviar("/api/apagar", { caminho: painel.estado.caminho, recursivo: false });
    avisar("apagado: " + painel.estado.caminho, "ok");
    painel.estado.caminho = null;
    painel.elementos.nome.textContent = "nenhum arquivo";
    painel.elementos.texto.value = "";
    painel.elementos.salvar.disabled = true;
    el.abrir.disabled = true;
    painel.carregarPasta(painel.estado.dir);
  } catch (erro) { avisar("erro: " + erro.message, "erro"); }
}

async function baixar() {
  if (!painel.estado.caminho) { return; }
  try {
    const resposta = await Atenas.pedir("/api/baixar?caminho=" + encodeURIComponent(painel.estado.caminho));
    const blob = await resposta.blob();
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = painel.estado.caminho.split("/").pop();
    link.click();
    URL.revokeObjectURL(link.href);
  } catch (erro) { avisar("erro: " + erro.message, "erro"); }
}

function enviarBase64(base64) {
  const nome = el.nomeNovo.value.trim();
  if (!nome) { avisar("informe um nome", "erro"); return Promise.resolve(); }
  const caminho = (painel.estado.dir ? painel.estado.dir + "/" : "") + nome;
  return Atenas.enviar("/api/enviar", { caminho, conteudo_base64: base64 })
    .then((dados) => {
      avisar("enviado: " + dados.caminho + " (" + Atenas.bytes(dados.tamanho) + ")", "ok");
      painel.carregarPasta(painel.estado.dir);
    })
    .catch((erro) => avisar("erro: " + erro.message, "erro"));
}

async function enviarArquivo(arquivo) {
  if (!arquivo) { return; }
  const leitor = new FileReader();
  leitor.onload = () => {
    const base64 = String(leitor.result).split(",", 2)[1] || "";
    enviarBase64(base64);
  };
  leitor.readAsDataURL(arquivo);
}

async function enviarBase64DoCampo() {
  const dados = el.base64.value.trim();
  if (!dados) { avisar("informe nome e base64", "erro"); return; }
  await enviarBase64(dados);
  el.base64.value = "";
}

/* ---------------- log: minimizar/maximizar ---------------- */

// Só o bloco do log recolhe: a lista e o editor continuam do tamanho que têm.
// O estado fica no localStorage, então a tela volta como o usuário deixou.
function logMinimizado() {
  try { return localStorage.getItem(CHAVE_LOG) === "1"; }
  catch (erro) { return false; }
}

function aplicarLog(minimizado) {
  el.blocoLog.classList.toggle("minimizado", minimizado);
  el.alternarLog.textContent = minimizado ? "+" : "-";
  el.alternarLog.title = minimizado ? "maximizar o log" : "minimizar o log";
  el.alternarLog.setAttribute("aria-expanded", minimizado ? "false" : "true");
  try { localStorage.setItem(CHAVE_LOG, minimizado ? "1" : "0"); }
  catch (erro) { /* sem storage: só não persiste */ }
}

function alternarLog() {
  aplicarLog(!el.blocoLog.classList.contains("minimizado"));
}

/* ---------------- servidor ---------------- */

async function carregarLog() {
  if (el.blocoLog.classList.contains("minimizado")) { return; }
  try {
    const dados = await Atenas.pedir("/api/log");
    el.log.textContent = dados.linhas.length ? dados.linhas.join("\n") : "(log vazio)";
  } catch (erro) { avisar("erro no log: " + erro.message, "erro"); }
}

async function limparPyc() {
  try {
    const dados = await Atenas.enviar("/api/limpar-pyc", {});
    avisar("removidos " + dados.removidos + " .pyc", "ok");
  } catch (erro) { avisar("erro: " + erro.message, "erro"); }
}

// Recria a tela (rápido, mas pode manter o interpretador antigo).
async function reiniciar() {
  try {
    const dados = await Atenas.enviar("/api/reiniciar", { modo: "recreate" });
    avisar("recriando a tela (removidos " + (dados.removidos || 0) + " .pyc)…", "ok");
  } catch (erro) { avisar("erro: " + erro.message, "erro"); }
}

// Garantido: o processo morre e, ao abrir de novo, o Python carrega o código novo.
async function reiniciarProcesso() {
  try {
    const dados = await Atenas.enviar("/api/reiniciar", { modo: "processo" });
    avisar("removidos " + (dados.removidos || 0) + " .pyc — o app vai fechar, abra de novo", "ok");
  } catch (erro) { avisar("erro: " + erro.message, "erro"); }
}

/* ---------------- início ---------------- */

document.getElementById("criarArquivo").addEventListener("click", criarArquivo);
document.getElementById("criarPasta").addEventListener("click", criarPasta);
document.getElementById("renomear").addEventListener("click", renomear);
document.getElementById("apagar").addEventListener("click", apagar);
document.getElementById("baixar").addEventListener("click", baixar);
document.getElementById("enviarBase64").addEventListener("click", enviarBase64DoCampo);
el.entrada.addEventListener("change", (evento) => enviarArquivo(evento.target.files[0]));

el.abrir.addEventListener("click", () => {
  if (!painel.estado.caminho) { return; }
  location.href = "/" + painel.estado.caminho.replace(/^www\//, "");
});
document.getElementById("recarregar").addEventListener("click", () => location.reload());

document.getElementById("atualizarLog").addEventListener("click", carregarLog);
document.getElementById("limparPyc").addEventListener("click", limparPyc);
document.getElementById("reiniciar").addEventListener("click", reiniciar);
document.getElementById("reiniciarProcesso").addEventListener("click", reiniciarProcesso);
el.alternarLog.addEventListener("click", alternarLog);

aplicarLog(logMinimizado());
carregarLog();
// O log se atualiza sozinho; o botão continua para forçar. Recolhido, não busca.
setInterval(() => { if (!document.hidden) { carregarLog(); } }, 5000);
