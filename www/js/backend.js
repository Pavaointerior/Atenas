"use strict";

const painel = AtenasPainel.criar({ dirInicial: "atenaspy" });
const status = document.getElementById("status");

async function carregarLog() {
  try {
    const dados = await Atenas.pedir("/api/log");
    document.getElementById("log").textContent =
      dados.linhas.length ? dados.linhas.join("\n") : "(log vazio)";
  } catch (erro) { Atenas.status(status, "erro no log: " + erro.message, "erro"); }
}

async function limparPyc() {
  try {
    const dados = await Atenas.enviar("/api/limpar-pyc", {});
    Atenas.status(status, "removidos " + dados.removidos + " .pyc", "ok");
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
}

async function reiniciar() {
  try {
    await Atenas.enviar("/api/reiniciar", {});
    Atenas.status(status, "reiniciando o app...", "ok");
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
}

document.getElementById("limparPyc").addEventListener("click", limparPyc);
document.getElementById("reiniciar").addEventListener("click", reiniciar);
document.getElementById("atualizarLog").addEventListener("click", carregarLog);
carregarLog();
// F2: o log se atualiza sozinho; o botão continua para forçar.
setInterval(() => { if (!document.hidden) { carregarLog(); } }, 5000);
