"use strict";

async function carregar() {
  const alvo = document.getElementById("provedor");
  try {
    const cfg = await Atenas.pedir("/api/config");
    const ativo = cfg.provedores.find((p) => p.id === cfg.ativo);
    alvo.textContent = ativo
      ? ativo.nome + " · " + (ativo.modelo || "sem modelo") + " · chave " + (ativo.chave || "ausente")
      : "(nenhum)";
  } catch (erro) {
    alvo.textContent = "erro: " + erro.message;
  }
}
carregar();
