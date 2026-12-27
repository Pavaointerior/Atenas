"use strict";

// Ajustes > Mascotes: liga e desliga cada mascote. O estado vive em
// localStorage ('atenas-mascotes') e é lido pelo motor de cada um.
const CHAVE_MASCOTES = "atenas-mascotes";
const LISTA_MASCOTES = [
  { id: "socrates", nome: "Sócrates", desc: "O filósofo de óculos, cachimbo e boina. Fala por parábolas." },
  { id: "escolhido", nome: "O Escolhido", desc: "Stickman preto no quadro branco: fogo, laser, gelo, voo e teleporte." }
];

function lerMascotes() {
  try { return JSON.parse(localStorage.getItem(CHAVE_MASCOTES) || "{}") || {}; }
  catch (e) { return {}; }
}
function gravarMascotes(dados) {
  try { localStorage.setItem(CHAVE_MASCOTES, JSON.stringify(dados)); } catch (e) { /* sem armazenamento */ }
  // avisa o chat (a tela de ajustes roda dentro do chat, num iframe)
  try { window.parent.dispatchEvent(new Event("atenas:mascotes")); } catch (e) {}
  window.dispatchEvent(new Event("atenas:mascotes"));
}
function desenharMascotes() {
  const caixa = document.getElementById("listaMascotes");
  if (!caixa) { return; }
  const dados = lerMascotes();
  caixa.textContent = "";
  for (const m of LISTA_MASCOTES) {
    const linha = document.createElement("label");
    linha.className = "cfg-lin mascote-linha";
    const ativo = dados[m.id] !== false && dados[m.id] !== 0;
    const marca = document.createElement("input");
    marca.type = "checkbox";
    marca.checked = ativo;
    marca.addEventListener("change", () => {
      const d = lerMascotes();
      d[m.id] = marca.checked;
      gravarMascotes(d);
    });
    const texto = document.createElement("span");
    texto.className = "mascote-nome";
    texto.textContent = m.nome;
    const dica = document.createElement("span");
    dica.className = "cfg-dica";
    dica.textContent = m.desc;
    linha.append(marca, texto, dica);
    caixa.appendChild(linha);
  }
}
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", desenharMascotes);
} else {
  desenharMascotes();
}
