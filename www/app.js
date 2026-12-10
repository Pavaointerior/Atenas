"use strict";

// Editor mínimo do próprio app: listar uma pasta, abrir e salvar um arquivo.
// O token vive no cookie HttpOnly, colocado pelo servidor quando a WebView
// abriu /?t=... — por isso nenhuma requisição aqui precisa carregá-lo.

const estado = { dir: "", arquivo: null };

const elDir = document.getElementById("dir");
const elLista = document.getElementById("lista");
const elArquivo = document.getElementById("arquivo");
const elConteudo = document.getElementById("conteudo");
const elStatus = document.getElementById("status");
const btSalvar = document.getElementById("salvar");
const btSubir = document.getElementById("subir");
const btRecarregar = document.getElementById("recarregar");

function status(texto) {
  elStatus.textContent = texto;
  if (texto) {
    clearTimeout(status.timer);
    status.timer = setTimeout(() => { elStatus.textContent = ""; }, 4000);
  }
}

async function pedir(url, opcoes) {
  const resposta = await fetch(url, Object.assign({ credentials: "same-origin" }, opcoes));
  let dados = null;
  try { dados = await resposta.json(); } catch (erro) { dados = null; }
  if (!resposta.ok) {
    throw new Error((dados && dados.erro) || ("HTTP " + resposta.status));
  }
  return dados;
}

function itemDaLista(entrada) {
  const botao = document.createElement("button");
  botao.className = "item" + (entrada.pasta ? " pasta" : "");
  botao.textContent = entrada.pasta ? entrada.nome + "/" : entrada.nome;
  botao.addEventListener("click", () => {
    if (entrada.pasta) { carregarPasta(entrada.caminho); } else { abrirArquivo(entrada.caminho); }
  });
  return botao;
}

async function carregarPasta(dir) {
  try {
    const dados = await pedir("/api/arquivos?dir=" + encodeURIComponent(dir));
    estado.dir = dados.dir;
    elDir.textContent = "/" + dados.dir;
    elLista.textContent = "";
    for (const entrada of dados.itens) { elLista.appendChild(itemDaLista(entrada)); }
    btSubir.disabled = !dados.dir;
  } catch (erro) {
    status("erro: " + erro.message);
  }
}

async function abrirArquivo(caminho) {
  try {
    const dados = await pedir("/api/arquivo?caminho=" + encodeURIComponent(caminho));
    estado.arquivo = dados.caminho;
    elArquivo.textContent = dados.caminho;
    elConteudo.value = dados.conteudo;
    elConteudo.disabled = false;
    btSalvar.disabled = false;
    status("");
  } catch (erro) {
    status("erro: " + erro.message);
  }
}

async function salvar() {
  if (!estado.arquivo) { return; }
  try {
    await pedir("/api/arquivo", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ caminho: estado.arquivo, conteudo: elConteudo.value }),
    });
    status("salvo: " + estado.arquivo);
  } catch (erro) {
    status("erro ao salvar: " + erro.message);
  }
}

function pastaAcima() {
  const partes = estado.dir.split("/").filter(Boolean);
  partes.pop();
  carregarPasta(partes.join("/"));
}

btSalvar.addEventListener("click", salvar);
btSubir.addEventListener("click", pastaAcima);
btRecarregar.addEventListener("click", () => location.reload());
elConteudo.addEventListener("keydown", (evento) => {
  if ((evento.ctrlKey || evento.metaKey) && evento.key === "s") {
    evento.preventDefault();
    salvar();
  }
});

carregarPasta("");
