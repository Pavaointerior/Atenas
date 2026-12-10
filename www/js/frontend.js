"use strict";

const painel = AtenasPainel.criar({
  dirInicial: "www",
  aoAbrir: (dados) => { document.getElementById("abrir").disabled = !dados.caminho; },
});
const status = document.getElementById("status");

document.getElementById("abrir").addEventListener("click", () => {
  if (!painel.estado.caminho) { return; }
  location.href = "/" + painel.estado.caminho.replace(/^www\//, "");
});
document.getElementById("recarregar").addEventListener("click", () => location.reload());
