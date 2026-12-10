"use strict";

const elCmd = document.getElementById("cmd");
const elSaida = document.getElementById("saida");
const elStatus = document.getElementById("status");
const historico = [];
let posicao = 0;
let ocupado = false;

function escrever(texto) {
  elSaida.textContent += texto;
  elSaida.scrollTop = elSaida.scrollHeight;
}

async function executar() {
  const cmd = elCmd.value.trim();
  if (!cmd || ocupado) { return; }
  ocupado = true;
  document.getElementById("executar").disabled = true;
  historico.push(cmd);
  posicao = historico.length;
  escrever("\n$ " + cmd + "\n");
  elCmd.value = "";
  try {
    const dados = await Atenas.enviar("/api/exec", { cmd, prazo: 30 });
    escrever(dados.saida || "");
    if (dados.estourou) {
      escrever("[estourou o prazo]\n");
      Atenas.status(elStatus, "prazo esgotado", "erro");
    } else {
      Atenas.status(elStatus, "código " + dados.codigo + " · " + dados.segundos + "s",
        dados.codigo === 0 ? "ok" : "erro");
    }
  } catch (erro) {
    escrever("[erro] " + erro.message + "\n");
    Atenas.status(elStatus, "erro", "erro");
  } finally {
    ocupado = false;
    document.getElementById("executar").disabled = false;
    elCmd.focus();
  }
}

document.getElementById("executar").addEventListener("click", executar);
document.getElementById("limpar").addEventListener("click", () => { elSaida.textContent = ""; });
elCmd.addEventListener("keydown", (evento) => {
  if (evento.key === "Enter") { executar(); return; }
  if (evento.key === "ArrowUp" && posicao > 0) {
    evento.preventDefault();
    posicao -= 1;
    elCmd.value = historico[posicao];
  }
  if (evento.key === "ArrowDown") {
    evento.preventDefault();
    posicao = Math.min(historico.length, posicao + 1);
    elCmd.value = historico[posicao] || "";
  }
});
elCmd.focus();
