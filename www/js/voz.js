"use strict";

// Tela de Voz: lê o catálogo de tipos e o cartão, e salva.
// A validação de verdade fica no backend; aqui só se mostra o erro dele.

const q = (id) => document.getElementById(id);
let tipos = [];
let guardado = {};

function aviso(texto, erro) {
  const caixa = q("vStatus");
  caixa.textContent = texto || "";
  caixa.className = "status" + (texto ? (erro ? " erro" : " ok") : "");
}

function tipoAtual() {
  const nome = q("vTipo").value;
  return tipos.find((t) => t.nome === nome) || null;
}

function preencherSelect(elemento, valores, escolhido) {
  elemento.textContent = "";
  for (const valor of valores) {
    const opcao = document.createElement("option");
    opcao.value = valor;
    opcao.textContent = valor;
    elemento.appendChild(opcao);
  }
  if (escolhido && valores.includes(escolhido)) { elemento.value = escolhido; }
}

function ajustarTipo(escolhido) {
  const tipo = tipoAtual();
  if (!tipo) { return; }
  preencherSelect(q("vModelo"), tipo.modelos, escolhido ? guardado.modelo : "");
  preencherSelect(q("vVoz"), tipo.vozes, escolhido ? guardado.voz : "");
  if (!q("vIdioma").value) { q("vIdioma").value = tipo.idioma || ""; }
}

async function carregar() {
  try {
    const dados = await Atenas.pedir("/api/voz");
    tipos = dados.tipos || [];
    guardado = dados.voz || {};
    if (!tipos.length) {
      q("vozVazio").textContent = "Nenhum tipo de voz instalado.";
      return;
    }
    preencherSelect(q("vTipo"), tipos.map((t) => t.nome), guardado.tipo);
    q("vTipo").addEventListener("change", () => {
      ajustarTipo(true);
      document.dispatchEvent(new CustomEvent("atenas:voz-carregada"));
    });
    q("vIdioma").value = guardado.idioma || "";
    ajustarTipo(true);
    document.dispatchEvent(new CustomEvent("atenas:voz-carregada", { detail: guardado }));
    q("vozVazio").hidden = true;
    q("vozCampos").hidden = false;
    if (!guardado.tem_chave) {
      aviso("Sem chave guardada ainda.", false);
    }
  } catch (erro) {
    q("vozVazio").textContent = "Não consegui carregar: " + erro.message;
  }
}

async function salvar() {
  aviso("Salvando…", false);
  try {
    const dados = await Atenas.enviar("/api/voz", {
      tipo: q("vTipo").value,
      modelo: q("vModelo").value,
      voz: q("vVoz").value,
      idioma: q("vIdioma").value.trim(),
      chave: q("vChave").value,
      jeito: q("vJeito").value.trim(),
    });
    guardado = dados.voz || {};
    q("vChave").value = "";
    document.dispatchEvent(new CustomEvent("atenas:voz-salva", { detail: guardado }));
    aviso("Salvo.", false);
  } catch (erro) {
    aviso(erro.message, true);
  }
}

q("vSalvar").addEventListener("click", salvar);
carregar();

async function testar() {
  aviso("Testando…", false);
  const caixa = q("vTeste");
  const corpo = q("vTesteCorpo");
  caixa.hidden = false;
  caixa.classList.remove("erro");
  corpo.textContent = "";
  try {
    const dados = await Atenas.enviar("/api/voz/testar", {});
    for (const etapa of dados.etapas || []) {
      const linha = document.createElement("div");
      linha.textContent = (etapa.ok ? "✔ " : "✘ ") + etapa.nome + " — " + etapa.detalhe;
      corpo.appendChild(linha);
    }
    if (!dados.ok) { caixa.classList.add("erro"); }
    aviso(dados.ok ? "Ligação confirmada." : "Falhou: veja o resultado.", !dados.ok);
  } catch (erro) {
    caixa.classList.add("erro");
    aviso(erro.message, true);
  }
}

q("vTestar").addEventListener("click", testar);
