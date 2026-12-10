"use strict";

const elStatus = document.getElementById("status");
const elItens = document.getElementById("itens");
const elResultado = document.getElementById("resultado");
const campos = {
  nome: document.getElementById("nome"),
  base_url: document.getElementById("base_url"),
  chave: document.getElementById("chave"),
  modelo: document.getElementById("modelo"),
};
let selecionado = "";

function info(texto, erro) {
  elResultado.textContent = texto || "";
  elResultado.className = "cfg-dica" + (erro ? " erro" : "");
  elResultado.style.color = erro ? "var(--erro)" : "";
}

function preencher(provedor) {
  selecionado = provedor ? provedor.id : "";
  campos.nome.value = provedor ? provedor.nome : "";
  campos.base_url.value = provedor ? provedor.base_url : "";
  campos.modelo.value = provedor ? provedor.modelo || "" : "";
  campos.chave.value = "";
  campos.chave.placeholder = provedor && provedor.tem_chave
    ? "mantida: " + provedor.chave
    : "sk-...";
  document.getElementById("ativar").disabled = !provedor;
  document.getElementById("remover").disabled = !provedor;
  document.getElementById("testar").disabled = !provedor;
  document.getElementById("descobrir").disabled = !provedor;
  for (const botao of elItens.querySelectorAll(".cfg-prov")) {
    botao.classList.toggle("ativo", botao.dataset.id === selecionado);
  }
  info("");
}

function montarLista(cfg) {
  elItens.textContent = "";
  if (!cfg.provedores.length) {
    const vazio = document.createElement("div");
    vazio.className = "cfg-vazio";
    vazio.textContent = "nenhum provedor. Use + para cadastrar.";
    elItens.appendChild(vazio);
    preencher(null);
    return;
  }
  for (const provedor of cfg.provedores) {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "cfg-prov";
    botao.dataset.id = provedor.id;
    const nome = document.createElement("span");
    nome.className = "cfg-prov-nome";
    nome.textContent = provedor.nome + (provedor.id === cfg.ativo ? "  ★" : "");
    const detalhe = document.createElement("span");
    detalhe.className = "cfg-prov-info";
    detalhe.textContent = (provedor.modelo || "sem modelo") + " · " +
      (provedor.tem_chave ? provedor.chave : "sem chave");
    botao.append(nome, detalhe);
    botao.addEventListener("click", () => preencher(provedor));
    elItens.appendChild(botao);
  }
  const ativo = cfg.provedores.find((p) => p.id === cfg.ativo) || cfg.provedores[0];
  preencher(ativo);
}

async function carregar() {
  try {
    const cfg = await Atenas.pedir("/api/config");
    montarLista(cfg);
    document.getElementById("instrucoes").value = (cfg.agente && cfg.agente.instrucoes) || "";
    document.getElementById("max_rodadas").value = (cfg.agente && cfg.agente.max_rodadas) || 6;
  } catch (erro) {
    Atenas.status(elStatus, erro.message, "erro");
  }
}

async function salvar() {
  const corpo = {
    id: selecionado,
    nome: campos.nome.value.trim(),
    base_url: campos.base_url.value.trim(),
    modelo: campos.modelo.value.trim(),
    chave: campos.chave.value,
  };
  if (!corpo.nome || !corpo.base_url) { info("nome e base_url são obrigatórios", true); return; }
  try {
    const dados = await Atenas.enviar("/api/config", corpo);
    Atenas.status(elStatus, "salvo", "ok");
    info("salvo. Provedor ativo: " + (dados.ativo || "nenhum"));
    await carregar();
  } catch (erro) { info(erro.message, true); }
}

async function testar(rotulo) {
  if (!selecionado) { return; }
  info("consultando o provedor...");
  try {
    const dados = await Atenas.enviar("/api/config/testar", { id: selecionado });
    const lista = document.getElementById("modelos");
    lista.textContent = "";
    for (const modelo of dados.modelos) {
      const opcao = document.createElement("option");
      opcao.value = modelo;
      lista.appendChild(opcao);
    }
    if (dados.ok) {
      info(rotulo + ": ok, " + dados.modelos.length + " modelos. " +
        "Clique no campo Modelo para escolher um.");
    } else {
      info(rotulo + ": " + dados.mensagem, true);
    }
  } catch (erro) { info(erro.message, true); }
}

document.querySelectorAll(".cfg-aba").forEach((botao) => {
  botao.addEventListener("click", () => {
    for (const outro of document.querySelectorAll(".cfg-aba")) {
      outro.classList.toggle("ativo", outro === botao);
    }
    const alvo = botao.dataset.aba;
    document.getElementById("painel-provedores").hidden = alvo !== "provedores";
    document.getElementById("painel-agente").hidden = alvo !== "agente";
  });
});

document.getElementById("novo").addEventListener("click", () => {
  preencher(null);
  campos.nome.focus();
});
document.getElementById("salvar").addEventListener("click", salvar);
document.getElementById("descobrir").addEventListener("click", () => testar("descoberta"));
document.getElementById("testar").addEventListener("click", () => testar("teste"));
document.getElementById("ativar").addEventListener("click", async () => {
  if (!selecionado) { return; }
  try { await Atenas.enviar("/api/config/ativo", { id: selecionado }); await carregar(); Atenas.status(elStatus, "ativado", "ok"); }
  catch (erro) { info(erro.message, true); }
});
document.getElementById("remover").addEventListener("click", async () => {
  if (!selecionado) { return; }
  try {
    await Atenas.enviar("/api/config/remover", { id: selecionado });
    selecionado = "";
    await carregar();
    Atenas.status(elStatus, "removido", "ok");
  } catch (erro) { info(erro.message, true); }
});
document.getElementById("salvarAgente").addEventListener("click", async () => {
  const alvo = document.getElementById("resultadoAgente");
  try {
    await Atenas.enviar("/api/config/agente", {
      instrucoes: document.getElementById("instrucoes").value,
      max_rodadas: Number(document.getElementById("max_rodadas").value),
    });
    alvo.textContent = "salvo";
    alvo.style.color = "var(--ok)";
  } catch (erro) {
    alvo.textContent = erro.message;
    alvo.style.color = "var(--erro)";
  }
});

carregar();
