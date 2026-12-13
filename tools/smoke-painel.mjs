// Teste de fumaça do painel esquerdo, sem navegador.
//
//   node tools/smoke-painel.mjs
//
// Um DOM mínimo (só o que o painel usa) deixa os módulos rodarem de verdade:
// paineis.js monta o <aside>, painel-esquerdo.js desenha os cartões e o teste
// confere cada nível, o toque longo e as ações. Serve para pegar erro de
// referência, de nome de classe e de fluxo sem abrir o app.
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const WWW = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "www");

/* ---------------- DOM mínimo ---------------- */

class No {
  constructor(tag) {
    this.tagName = String(tag).toUpperCase();
    this.filhos = [];
    this.pai = null;
    this.className = "";
    this.texto = "";
    // dataset ligado nos atributos data-*, como no DOM de verdade.
    this.atributos = {};
    this.dataset = new Proxy({}, {
      get: (_alvo, chave) => this.getAttribute("data-" + kebab(chave)),
      set: (_alvo, chave, valor) => { this.setAttribute("data-" + kebab(chave), valor); return true; },
    });
    this.ouvintes = {};
    this.hidden = false;
    this.style = {
      setProperty: (nome, valor) => { this.style[nome] = valor; },
      removeProperty: (nome) => { delete this.style[nome]; },
    };
    this.classList = {
      add: (...nomes) => this._classes(nomes, true),
      remove: (...nomes) => this._classes(nomes, false),
      toggle: (nome, ligado) => this._classes([nome], ligado === undefined ? !this.temClasse(nome) : ligado),
      contains: (nome) => this.temClasse(nome),
    };
  }

  // `elemento.id = "x"` também é atributo no DOM de verdade.
  get id() { return this.getAttribute("id") || ""; }
  set id(valor) { this.setAttribute("id", valor); }

  get classList_nomes() {
    return this.className.split(/\s+/).filter(Boolean);
  }

  temClasse(nome) {
    return this.classList_nomes.includes(nome);
  }

  _classes(nomes, ligado) {
    const atual = new Set(this.classList_nomes);
    for (const nome of nomes) { if (ligado) { atual.add(nome); } else { atual.delete(nome); } }
    this.className = [...atual].join(" ");
  }

  get textContent() { return this.texto; }
  set textContent(valor) {
    this.texto = String(valor === undefined || valor === null ? "" : valor);
    this.filhos = [];
  }

  append(...nos) {
    for (const no of nos) {
      if (no instanceof No) { no.pai = this; this.filhos.push(no); }
      else { this.texto += String(no); }
    }
  }

  appendChild(no) { this.append(no); return no; }
  prepend(...nos) { for (const no of nos.reverse()) { no.pai = this; this.filhos.unshift(no); } }
  insertBefore(novo, referencia) {
    const i = referencia ? this.filhos.indexOf(referencia) : -1;
    novo.pai = this;
    if (i < 0) { this.filhos.push(novo); } else { this.filhos.splice(i, 0, novo); }
    return novo;
  }
  remove() {
    if (!this.pai) { return; }
    const i = this.pai.filhos.indexOf(this);
    if (i >= 0) { this.pai.filhos.splice(i, 1); }
    this.pai = null;
  }
  setAttribute(nome, valor) { this.atributos[nome] = String(valor); }
  getAttribute(nome) { return this.atributos[nome] === undefined ? null : this.atributos[nome]; }
  removeAttribute(nome) { delete this.atributos[nome]; }
  addEventListener(tipo, funcao) { (this.ouvintes[tipo] = this.ouvintes[tipo] || []).push(funcao); }
  removeEventListener(tipo, funcao) {
    this.ouvintes[tipo] = (this.ouvintes[tipo] || []).filter((f) => f !== funcao);
  }
  focus() {}
  select() {}
  scrollIntoView() {}

  dispatchEvent(evento) {
    for (const funcao of (this.ouvintes[evento.type] || []).slice()) { funcao.call(this, evento); }
    return true;
  }

  disparar(tipo, detalhes = {}) {
    const evento = Object.assign({
      type: tipo, target: this, preventDefault() {}, stopPropagation() {},
    }, detalhes);
    let no = this;
    while (no) {
      for (const funcao of (no.ouvintes[tipo] || []).slice()) {
        try { funcao.call(no, evento); } catch (erro) {
          if (process.env.DEBUG) { console.log("[debug] ouvinte de " + tipo + " falhou:", erro.message); }
          throw erro;
        }
      }
      no = no.pai;
    }
    return evento;
  }

  *descendentes() {
    for (const filho of this.filhos) { yield filho; yield* filho.descendentes(); }
  }

  closest(seletor) {
    let no = this;
    while (no) { if (casa(no, seletor)) { return no; } no = no.pai; }
    return null;
  }

  querySelector(seletor) { return this.querySelectorAll(seletor)[0] || null; }
  querySelectorAll(seletor) {
    return [...this.descendentes()].filter((no) => casa(no, seletor));
  }
}

function kebab(chave) {
  return String(chave).replace(/[A-Z]/g, (letra) => "-" + letra.toLowerCase());
}

function casa(no, seletor) {
  return String(seletor).split(",").some((parte) => {
    const elos = parte.trim().split(/\s+/).filter(Boolean);
    if (!elos.length || !casaElo(no, elos[elos.length - 1])) { return false; }
    let atual = no.pai;
    for (let i = elos.length - 2; i >= 0; i--) {
      while (atual && !casaElo(atual, elos[i])) { atual = atual.pai; }
      if (!atual) { return false; }
      atual = atual.pai;
    }
    return true;
  });
}

function casaElo(no, elo) {
  if (!elo) { return false; }
  const pedacos = elo.match(/^[a-zA-Z][\w-]*|\.[\w-]+|#[\w-]+|\[[^\]]+\]/g) || [];
  if (!pedacos.length) { return false; }
  for (const pedaco of pedacos) {
    if (pedaco.startsWith(".")) { if (!no.temClasse(pedaco.slice(1))) { return false; } }
    else if (pedaco.startsWith("#")) { if (no.atributos.id !== pedaco.slice(1)) { return false; } }
    else if (pedaco.startsWith("[")) {
      const dentro = pedaco.slice(1, -1);
      const igual = dentro.indexOf("=");
      const nome = igual < 0 ? dentro : dentro.slice(0, igual);
      const querido = igual < 0 ? null : dentro.slice(igual + 1).replace(/^['"]|['"]$/g, "");
      const atual = no.getAttribute(nome);
      if (atual === null || (querido !== null && atual !== querido)) { return false; }
    }
    else if (pedaco && pedaco !== "*" && no.tagName !== pedaco.toUpperCase()) { return false; }
  }
  return true;
}

const documento = new No("#document");
documento.body = new No("body");
documento.body.pai = documento;
documento.filhos.push(documento.body);
documento.documentElement = new No("html");
for (const tipo of ["atenas:abrir-sessao", "atenas:nova-sessao", "atenas:sessao-apagada",
                    "atenas:trocar-agente", "atenas:painel-recarregar", "click", "pointerdown",
                    "pointermove", "pointerup", "pointercancel", "pointerleave", "contextmenu"]) {
  documento.ouvintes[tipo] = [];
}
documento.createElement = (tag) => new No(tag);
documento.createElementNS = (ns, tag) => new No(tag);
documento.getElementById = (id) => documento.querySelector("#" + id);
documento.hidden = false;

function montar(html) {
  // html simples: <tag id="x" class="a b" data-lado="esquerda"></tag>
  const pilha = [documento.body];
  const re = /<(\/?)([\w-]+)([^>]*)>/g;
  let m;
  while ((m = re.exec(html))) {
    const [, fecha, tag, atributos] = m;
    if (fecha) { pilha.pop(); continue; }
    const no = new No(tag);
    for (const par of atributos.matchAll(/([\w-]+)="([^"]*)"/g)) {
      if (par[1] === "class") { no.className = par[2]; }
      else if (par[1] === "id") { no.setAttribute("id", par[2]); }
      else { no.setAttribute(par[1], par[2]); }
    }
    pilha[pilha.length - 1].append(no);
    pilha.push(no);
  }
}

montar(`
<div class="faixa">
<aside class="lateral" id="painel-esquerda" data-lado="esquerda"></aside>
<aside class="lateral" id="painel-direita" data-lado="direita"></aside>
<span id="status" class="status"></span>
</div>
`);

/* ---------------- contexto dos módulos ---------------- */

const chamadas = [];
const contexto = vm.createContext({
  console,
  setTimeout,
  clearTimeout,
  setInterval,
  Date,
  document: documento,
  chamadas,
});
vm.runInContext(`
  globalThis.window = globalThis;
  window.matchMedia = (consulta) => ({ matches: false, media: consulta,
    addEventListener() {}, removeEventListener() {} });
  const memoria = new Map();
  window.localStorage = {
    getItem: (chave) => (memoria.has(chave) ? memoria.get(chave) : null),
    setItem: (chave, valor) => { memoria.set(chave, String(valor)); },
    removeItem: (chave) => { memoria.delete(chave); },
  };
  globalThis.CustomEvent = class CustomEvent {
    constructor(tipo, opcoes) { this.type = tipo; this.detail = (opcoes && opcoes.detail) || {}; }
  };
  globalThis.Atenas = {
    pedir: async (url) => {
      if (url.indexOf("/api/agentes") >= 0) {
        return { agentes: [{ id: "vitor", nome: "Vitor", modo: "total", projetos: ["Atenas"] }] };
      }
      if (url.indexOf("/api/sessoes") >= 0) {
        return { sessoes: [{ id: "s_1", titulo: "uma conversa", atualizada: Date.now(),
                             agente: "vitor", projeto: "Atenas" }] };
      }
      return {};
    },
    enviar: async (url, corpo) => { chamadas.push({ url, corpo }); return {}; },
    status: () => {},
  };
`, contexto);

for (const arquivo of ["js/icones.js", "js/paineis.js", "js/dialogo.js", "js/painel-esquerdo.js"]) {
  const codigo = fs.readFileSync(path.join(WWW, arquivo), "utf8");
  vm.runInContext(codigo, contexto, { filename: arquivo });
}

const espera = () => new Promise((resolve) => setImmediate(resolve));
await espera();
await espera();

/* ---------------- conferências ---------------- */

const problemas = [];
function conferir(condicao, descricao) {
  if (!condicao) { problemas.push(descricao); }
}
function texto(no) {
  return no ? (no.textContent || "") : "";
}

const painel = documento.querySelector("#painel-esquerda");
const corpo = documento.querySelector("#painel-esquerda-corpo");

conferir(!!corpo, "o painel não ganhou corpo (paineis.js)");
conferir(!!painel.querySelector(".lateral-topo"), "o cabeçalho do painel não foi montado");
conferir(!!painel.querySelector(".pe-topo"), "o topo do painel esquerdo não foi montado");
conferir(!!corpo.querySelector(".pe-cartao.pe-grande"), "nível 0 sem o cartão grande");
conferir(painel.style["--largura-lateral"] !== undefined, "a largura do painel não foi definida");

// nível 0 → 1: agentes
corpo.querySelector(".pe-cartao.pe-grande .pe-alvo").disparar("click");
conferir(!!corpo.querySelector(".pe-cartao.pe-agente"), "sem cartão de agente no nível 1");
conferir(texto(corpo.querySelector(".pe-nome")) === "Vitor", "nome do agente não apareceu");
conferir(!!corpo.querySelector(".pe-pilulas"), "sem as pílulas de contagem");
conferir(!painel.querySelector(".lateral-nome"),
         "o cabeçalho do painel repetiu o nome do cartão");
conferir(!!corpo.querySelector(".pe-cartao.pe-agente .pe-mini[data-acao='novo-projeto']"),
         "sem o + de novo projeto no cartão do agente");

// nível 1 → 2: projetos
corpo.querySelector(".pe-agente .pe-alvo").disparar("click");
conferir(texto(corpo.querySelector(".pe-nome")) === "Atenas", "sem o cartão do projeto");
conferir(texto(painel.querySelector(".pe-trilha")) === "Vitor", "trilha vazia no nível 2");
conferir(!painel.querySelector(".lateral-nome"), "o cabeçalho voltou a repetir o nome");
conferir(!!corpo.querySelector(".pe-cartao.pe-projeto .pe-mini[data-acao='nova-sessao']"),
         "sem o + de nova sessão no cartão do projeto");

// nível 2 → 3: sessões
corpo.querySelector(".pe-projeto .pe-alvo").disparar("click");
const sessao = corpo.querySelector(".pe-sessao");
conferir(!!sessao, "sem o cartão de sessão");
conferir(texto(corpo.querySelector(".pe-t")) === "uma conversa", "título da sessão não apareceu");
conferir(texto(corpo.querySelector(".pe-d")) === "hoje", "data curta da sessão saiu errada");

// abrir a sessão avisa o chat
let aberta = null;
documento.ouvintes["atenas:abrir-sessao"].push((evento) => { aberta = evento.detail; });
sessao.querySelector(".pe-alvo").disparar("click");
conferir(!!(aberta && aberta.id === "s_1"), "o clique na sessão não avisou o chat");

// toque longo revela renomear e apagar
corpo.querySelector(".pe-sessao").disparar("pointerdown", { clientX: 10, clientY: 10 });
await new Promise((resolve) => setTimeout(resolve, 700));
conferir(!!corpo.querySelector(".pe-sessao.pe-seg"), "o toque longo não revelou as ações");
conferir(!!corpo.querySelector(".pe-sessao.pe-seg .pe-mini[data-acao='apagar-sessao']"),
         "sem o botão de apagar dentro das ações");

// voltar sobe um nível e some com as sessões
painel.querySelector(".pe-voltar").disparar("click");
conferir(!corpo.querySelector(".pe-sessao"), "o botão voltar não subiu de nível");
conferir(!!corpo.querySelector(".pe-projeto"), "o nível 2 não voltou a aparecer");

// nova sessão pelo + do projeto
let nova = null;
documento.ouvintes["atenas:nova-sessao"].push((evento) => { nova = evento.detail; });
corpo.querySelector(".pe-projeto .pe-mini[data-acao='nova-sessao']").disparar("click");
conferir(!!(nova && nova.projeto === "Atenas" && nova.agente === "vitor"),
         "o + do projeto não pediu a sessão no lugar certo");

// criar projeto passa pelo diálogo (nunca por prompt())
painel.querySelector(".pe-voltar").disparar("click");
corpo.querySelector(".pe-agente .pe-mini[data-acao='novo-projeto']").disparar("click");
await espera();
conferir(!!documento.querySelector(".dialogo"), "o diálogo de novo projeto não abriu");
const campo = documento.querySelector(".dialogo-campo");
campo.value = "Projeto Novo";
documento.querySelector(".dialogo-acoes .primario").disparar("click");
await espera();
conferir(chamadas.some((c) => c.url === "/api/agentes/vincular" && c.corpo.projeto === "Projeto Novo"),
         "o projeto criado não foi vinculado ao agente");
conferir(!documento.querySelector(".dialogo"), "o diálogo não fechou depois de salvar");

// recolher o painel: trilho no lugar do corpo
painel.querySelector(".lateral-toggle").disparar("click");
conferir(painel.temClasse("recolhido"), "o painel não se recolheu");

if (problemas.length) {
  console.log("FALHOU:");
  for (const problema of problemas) { console.log(" - " + problema); }
  process.exit(1);
}
console.log("painel esquerdo: tudo conferido (" + chamadas.length + " chamadas ao servidor)");
