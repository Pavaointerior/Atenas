"use strict";

const $ = (id) => document.getElementById(id);
const el = {
  fechar: $("fechar"), voltar: $("voltar"), avancar: $("avancar"), recarregar: $("recarregar"),
  limpar: $("limpar"),
  endereco: $("endereco"), modo: $("modo"), rotuloModo: $("rotuloModo"), faixa: $("faixa"),
  progresso: $("progresso"), palco: $("palco"), dica: $("dica"),
};

const PREFIXO = "https://";
const INTERVALO = 1000;
const ROTULOS = { usuario: "Você", agente: "Agente" };

// nativo: há WebView do Android (APK). Sem ela, o site abre num quadro.
const tela = { nativo: false, modo: "usuario", editando: false, url: "", ultimaCaixa: "", quadro: null };
let temporizadorAviso = 0;

/* ---------------- faixa de aviso ---------------- */

function atualizarFaixa() {
  clearTimeout(temporizadorAviso);
  if (tela.modo === "agente") {
    el.faixa.textContent = "O agente está no controle. Toque em Agente para assumir.";
    el.faixa.className = "nav-faixa";
    el.faixa.hidden = false;
  } else {
    el.faixa.hidden = true;
  }
}

function aviso(texto, erro) {
  clearTimeout(temporizadorAviso);
  el.faixa.textContent = texto;
  el.faixa.className = "nav-faixa" + (erro ? " erro" : "");
  el.faixa.hidden = false;
  temporizadorAviso = setTimeout(atualizarFaixa, 5000);
}

/* ---------------- estado vindo do app ---------------- */

function aplicarModo(modo) {
  if (modo === tela.modo && el.modo.dataset.modo === modo) { return; }
  tela.modo = modo;
  el.modo.dataset.modo = modo;
  el.rotuloModo.textContent = ROTULOS[modo];
  el.modo.title = modo === "usuario"
    ? "Você está no controle. Toque para passar ao agente."
    : "O agente está no controle. Toque para assumir.";
  atualizarFaixa();
}

// Só dá para limpar com um site aberto e com você no controle.
function atualizarLimpar() {
  el.limpar.disabled = !tela.url || tela.modo === "agente";
}

function aplicar(e) {
  if (e.url) { tela.url = e.url; }
  aplicarModo(e.modo);
  atualizarLimpar();
  el.voltar.disabled = !e.pode_voltar;
  el.avancar.disabled = !e.pode_avancar;
  el.progresso.style.setProperty("--p", e.progresso + "%");
  el.progresso.classList.toggle("ativo", e.progresso < 100);
  if (!tela.editando && e.url && e.url !== el.endereco.value) { el.endereco.value = e.url; }
  el.dica.hidden = Boolean(tela.url);
  if (tela.url && !e.visivel) { posicionar(true); }
}

async function atualizar() {
  try { aplicar(await Atenas.pedir("/api/nav/estado")); }
  catch (erro) { /* app ocupado: tenta de novo no próximo ciclo */ }
}

/* ---------------- WebView nativa sob a barra ---------------- */

// Mede o quadro branco e manda o retângulo em pixels do aparelho: a WebView
// do Android fica exatamente ali, sem altura fixa no código.
async function posicionar(forcar) {
  if (!tela.nativo || !tela.url) { return; }
  const r = el.palco.getBoundingClientRect();
  const d = window.devicePixelRatio || 1;
  // aberto por cima do chat: soma a posição do quadro na tela
  const q = window.frameElement ? window.frameElement.getBoundingClientRect() : { left: 0, top: 0 };
  const caixa = {
    x: Math.round((r.left + q.left) * d), y: Math.round((r.top + q.top) * d),
    largura: Math.round(r.width * d), altura: Math.round(r.height * d),
  };
  const chave = JSON.stringify(caixa);
  if (!forcar && chave === tela.ultimaCaixa) { return; }
  tela.ultimaCaixa = chave;
  try { await Atenas.enviar("/api/nav/mostrar", caixa); }
  catch (erro) { tela.ultimaCaixa = ""; aviso(erro.message, true); }
}

function esconder() {
  return tela.nativo ? Atenas.enviar("/api/nav/esconder").catch(() => {}) : Promise.resolve();
}

/* ---------------- sem APK: site num quadro ---------------- */

function prepararQuadro() {
  tela.quadro = document.createElement("iframe");
  tela.quadro.title = "Site";
  tela.quadro.hidden = true;
  el.palco.appendChild(tela.quadro);
  aviso("Fora do APK o site abre num quadro, e alguns sites o bloqueiam.", false);
}

function abrirNoQuadro(url) {
  tela.url = url;
  tela.quadro.src = url;
  tela.quadro.hidden = false;
  el.dica.hidden = true;
  atualizarLimpar();
}

/* ---------------- ações ---------------- */

function normalizar(texto) {
  const t = (texto || "").trim();
  if (!t || t === PREFIXO || t === "http://") { return ""; }
  return /^[a-z][a-z0-9+.-]*:\/\//i.test(t) ? t : PREFIXO + t;
}

async function abrir() {
  const url = normalizar(el.endereco.value);
  if (!url) { aviso("Digite o endereço do site.", true); return; }
  el.endereco.blur();
  if (!tela.nativo) { abrirNoQuadro(url); return; }
  try {
    const e = await Atenas.enviar("/api/nav/abrir", { url });
    aplicar(e);
    await posicionar(true);
  } catch (erro) {
    aviso(erro.message, true);
  }
}

async function acao(nome) {
  if (!tela.nativo) {
    if (nome === "recarregar" && tela.quadro && tela.url) { tela.quadro.src = tela.url; }
    return;
  }
  try { aplicar(await Atenas.enviar("/api/nav/acao", { acao: nome })); }
  catch (erro) { aviso(erro.message, true); }
}

// Volta à tela em branco: descarta a página e o histórico (logins continuam).
async function limpar() {
  let e = null;
  if (tela.nativo) {
    try { e = await Atenas.enviar("/api/nav/acao", { acao: "limpar" }); }
    catch (erro) { aviso(erro.message, true); return; }
  } else if (tela.quadro) {
    tela.quadro.src = "about:blank";
    tela.quadro.hidden = true;
  }
  tela.url = "";
  tela.ultimaCaixa = "";
  el.endereco.value = PREFIXO;
  el.dica.hidden = false;
  if (e) { aplicar(e); } else { atualizarLimpar(); }
}

async function alternarModo() {
  const novo = tela.modo === "usuario" ? "agente" : "usuario";
  try { aplicar(await Atenas.enviar("/api/nav/modo", { modo: novo })); }
  catch (erro) { aviso(erro.message, true); }
}

// O X só esconde: o navegador segue vivo e o agente continua nele.
async function fechar() {
  await esconder();
  if (window.parent !== window) { window.parent.postMessage("atenas:fechar-nav", location.origin); return; }
  if (history.length > 1) { history.back(); } else { location.href = "/"; }
}

/* ---------------- eventos ---------------- */

el.fechar.addEventListener("click", fechar);
el.voltar.addEventListener("click", () => acao("voltar"));
el.avancar.addEventListener("click", () => acao("avancar"));
el.recarregar.addEventListener("click", () => acao("recarregar"));
el.limpar.addEventListener("click", limpar);
el.modo.addEventListener("click", alternarModo);

el.endereco.addEventListener("keydown", (ev) => {
  if (ev.key === "Enter") { ev.preventDefault(); abrir(); }
});
el.endereco.addEventListener("focus", () => {
  tela.editando = true;
  // Com um site aberto, seleciona tudo (como num navegador); vazio, o cursor
  // fica depois do "https://" para digitar só o nome do site.
  setTimeout(() => {
    if (el.endereco.value === PREFIXO) {
      el.endereco.setSelectionRange(PREFIXO.length, PREFIXO.length);
    } else {
      el.endereco.select();
    }
  }, 0);
});
el.endereco.addEventListener("blur", () => { tela.editando = false; });

new ResizeObserver(() => requestAnimationFrame(() => posicionar(false))).observe(el.palco);

// Saiu da tela (X, gesto de voltar, outro cartão): esconde a WebView nativa.
window.addEventListener("pagehide", () => {
  if (tela.nativo && navigator.sendBeacon) {
    navigator.sendBeacon("/api/nav/esconder", new Blob(["{}"], { type: "application/json" }));
  }
});
window.addEventListener("pageshow", (ev) => { if (ev.persisted) { iniciar(); } });

setInterval(() => { if (tela.nativo && !document.hidden) { atualizar(); } }, INTERVALO);

/* ---------------- início ---------------- */

async function iniciar() {
  let e;
  try { e = await Atenas.pedir("/api/nav/estado"); }
  catch (erro) { aviso("Não consegui falar com o app: " + erro.message, true); return; }
  tela.nativo = Boolean(e.disponivel);
  tela.ultimaCaixa = "";
  el.endereco.value = e.url || PREFIXO;
  if (!tela.nativo && !tela.quadro) { prepararQuadro(); }
  aplicar(e);
  if (tela.nativo && e.url) { await posicionar(true); }
}

iniciar();
