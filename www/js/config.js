"use strict";

const status = document.getElementById("status");
const elLista = document.getElementById("listaProvedores");

function linhaProvedor(provedor, ativo) {
  const caixa = document.createElement("div");
  caixa.className = "barra";

  const nome = document.createElement("span");
  nome.className = "nome";
  nome.textContent = provedor.nome + (ativo ? "  ★ ativo" : "");
  caixa.appendChild(nome);

  const detalhe = document.createElement("span");
  detalhe.className = "status";
  detalhe.textContent = provedor.base_url + " · " + (provedor.modelo || "sem modelo") +
    " · " + (provedor.tem_chave ? "chave " + provedor.chave : "sem chave");
  caixa.appendChild(detalhe);

  const testar = document.createElement("button");
  testar.textContent = "Testar";
  testar.addEventListener("click", async () => {
    Atenas.status(status, "testando " + provedor.id + "...");
    try {
      const dados = await Atenas.enviar("/api/config/testar", { id: provedor.id });
      if (dados.ok) {
        Atenas.status(status, "ok · " + dados.modelos.length + " modelos", "ok");
      } else {
        Atenas.status(status, dados.mensagem, "erro");
      }
    } catch (erro) { Atenas.status(status, erro.message, "erro"); }
  });
  caixa.appendChild(testar);

  if (!ativo) {
    const ativar = document.createElement("button");
    ativar.textContent = "Ativar";
    ativar.addEventListener("click", async () => {
      try { await Atenas.enviar("/api/config/ativo", { id: provedor.id }); carregar(); }
      catch (erro) { Atenas.status(status, erro.message, "erro"); }
    });
    caixa.appendChild(ativar);
  }

  const remover = document.createElement("button");
  remover.textContent = "Remover";
  remover.addEventListener("click", async () => {
    try { await Atenas.enviar("/api/config/remover", { id: provedor.id }); carregar(); }
    catch (erro) { Atenas.status(status, erro.message, "erro"); }
  });
  caixa.appendChild(remover);

  return caixa;
}

async function carregar() {
  try {
    const cfg = await Atenas.pedir("/api/config");
    elLista.textContent = "";
    if (!cfg.provedores.length) {
      elLista.textContent = "(nenhum provedor cadastrado)";
      return;
    }
    for (const provedor of cfg.provedores) {
      elLista.appendChild(linhaProvedor(provedor, provedor.id === cfg.ativo));
    }
  } catch (erro) {
    elLista.textContent = "erro: " + erro.message;
  }
}

document.getElementById("salvarProvedor").addEventListener("click", async () => {
  const corpo = {
    nome: document.getElementById("nome").value.trim(),
    base_url: document.getElementById("base_url").value.trim(),
    modelo: document.getElementById("modelo").value.trim(),
    chave: document.getElementById("chave").value,
  };
  if (!corpo.nome || !corpo.base_url) {
    Atenas.status(status, "nome e base_url são obrigatórios", "erro");
    return;
  }
  try {
    const dados = await Atenas.enviar("/api/config", corpo);
    document.getElementById("chave").value = "";
    Atenas.status(status, "salvo: " + dados.salvo, "ok");
    carregar();
  } catch (erro) {
    Atenas.status(status, erro.message, "erro");
  }
});

carregar();
