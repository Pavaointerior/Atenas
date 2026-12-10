"use strict";

const painel = AtenasPainel.criar({ dirInicial: "" });
const status = document.getElementById("status");
const elNovo = document.getElementById("novoNome");

function nomeValido() {
  const nome = (elNovo.value || "").trim();
  if (!nome) { Atenas.status(status, "informe um nome", "erro"); return ""; }
  return nome;
}

async function criarArquivo() {
  const nome = nomeValido();
  if (!nome) { return; }
  const caminho = (painel.estado.dir ? painel.estado.dir + "/" : "") + nome;
  try {
    await Atenas.enviar("/api/arquivo", { caminho, conteudo: "" });
    elNovo.value = "";
    Atenas.status(status, "criado: " + caminho, "ok");
    painel.abrir(caminho);
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
}

async function criarPasta() {
  const nome = nomeValido();
  if (!nome) { return; }
  const caminho = (painel.estado.dir ? painel.estado.dir + "/" : "") + nome;
  try {
    await Atenas.enviar("/api/pasta", { caminho });
    elNovo.value = "";
    Atenas.status(status, "pasta criada: " + caminho, "ok");
    painel.carregarPasta(painel.estado.dir);
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
}

async function renomear() {
  const nome = nomeValido();
  if (!nome || !painel.estado.caminho) { return; }
  const base = painel.estado.caminho.split("/").slice(0, -1).join("/");
  const destino = (base ? base + "/" : "") + nome;
  try {
    await Atenas.enviar("/api/renomear", { de: painel.estado.caminho, para: destino });
    elNovo.value = "";
    Atenas.status(status, "renomeado para: " + destino, "ok");
    painel.carregarPasta(painel.estado.dir);
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
}

async function apagar() {
  if (!painel.estado.caminho) { return; }
  try {
    await Atenas.enviar("/api/apagar", { caminho: painel.estado.caminho, recursivo: false });
    Atenas.status(status, "apagado: " + painel.estado.caminho, "ok");
    painel.estado.caminho = null;
    document.getElementById("nome").textContent = "nenhum arquivo";
    document.getElementById("texto").value = "";
    document.getElementById("salvar").disabled = true;
    painel.carregarPasta(painel.estado.dir);
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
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
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
}

async function enviarArquivo(arquivo) {
  if (!arquivo) { return; }
  const leitor = new FileReader();
  leitor.onload = async () => {
    const base64 = String(leitor.result).split(",", 2)[1] || "";
    const caminho = (painel.estado.dir ? painel.estado.dir + "/" : "") + arquivo.name;
    try {
      const dados = await Atenas.enviar("/api/enviar", { caminho, conteudo_base64: base64 });
      Atenas.status(status, "enviado: " + dados.caminho + " (" + Atenas.bytes(dados.tamanho) + ")", "ok");
      painel.carregarPasta(painel.estado.dir);
    } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
  };
  leitor.readAsDataURL(arquivo);
}

document.getElementById("criarArquivo").addEventListener("click", criarArquivo);
document.getElementById("criarPasta").addEventListener("click", criarPasta);
document.getElementById("renomear").addEventListener("click", renomear);
document.getElementById("apagar").addEventListener("click", apagar);
document.getElementById("baixar").addEventListener("click", baixar);
document.getElementById("arquivo").addEventListener("change", (evento) => enviarArquivo(evento.target.files[0]));


// F2: envio por base64 — independe do seletor de arquivos da WebView,
// que o bootstrap `webview` do p4a pode não implementar.
async function enviarBase64() {
  const nome = (document.getElementById("novoNome").value || "").trim();
  const dados = (document.getElementById("base64").value || "").trim();
  if (!nome || !dados) { Atenas.status(status, "informe nome e base64", "erro"); return; }
  const caminho = (painel.estado.dir ? painel.estado.dir + "/" : "") + nome;
  try {
    const resposta = await Atenas.enviar("/api/enviar", { caminho, conteudo_base64: dados });
    document.getElementById("base64").value = "";
    Atenas.status(status, "enviado: " + resposta.caminho + " (" + Atenas.bytes(resposta.tamanho) + ")", "ok");
    painel.carregarPasta(painel.estado.dir);
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
}

document.getElementById("enviarBase64").addEventListener("click", enviarBase64);
