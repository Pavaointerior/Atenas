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
    const dados = await Atenas.enviar("/api/reiniciar", { modo: "recreate" });
    Atenas.status(status, "recriando a tela (removidos " + (dados.removidos || 0) + " .pyc)...", "ok");
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
}

// Garantido: o processo morre e, ao abrir de novo, o Python carrega o código
// novo. O recreate acima é rápido, mas pode manter o interpretador antigo.
async function reiniciarProcesso() {
  try {
    const dados = await Atenas.enviar("/api/reiniciar", { modo: "processo" });
    Atenas.status(status, "removidos " + (dados.removidos || 0) + " .pyc — o app vai fechar, abra de novo", "ok");
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
}

document.getElementById("limparPyc").addEventListener("click", limparPyc);
document.getElementById("reiniciar").addEventListener("click", reiniciar);
document.getElementById("reiniciarProcesso").addEventListener("click", reiniciarProcesso);
document.getElementById("atualizarLog").addEventListener("click", carregarLog);
carregarLog();
// F2: o log se atualiza sozinho; o botão continua para forçar.
setInterval(() => { if (!document.hidden) { carregarLog(); } }, 5000);
