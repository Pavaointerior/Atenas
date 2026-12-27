"use strict";

// Menu flutuante de escolhas (chips de modelo e agente, botão de anexar).
// Um menu por vez; tocar de novo na âncora fecha. Item com `sub` mostra os
// níveis do pai na mesma caixa, sem abrir um segundo menu.
const AtenasMenus = (() => {
  const MARGEM = 8;
  const LARGURA_MIN = 210;
  const LARGURA_MAX = 320;
  let caixa = null;
  let ancoraAtual = null;

  function fechar() {
    if (!caixa) { return; }
    if (typeof AtenasEsforco !== "undefined") { AtenasEsforco.fechar(); }
    caixa.remove();
    caixa = null;
    ancoraAtual = null;
  }

  function posicionar() {
    const alvo = ancoraAtual.getBoundingClientRect();
    // Menu aberto por chip nasce com a mesma largura do chip; o texto quebra
    // em linhas em vez de alargar a janela ou criar rolagem horizontal.
    // Piso de LARGURA_MIN só para chip muito curto ("Modelo") não virar fiapo.
    if (caixa.classList.contains("menu-chip")) {
      const teto = Math.min(LARGURA_MAX, Math.round(window.innerWidth * 0.92));
      const largura = Math.max(Math.round(alvo.width), Math.min(LARGURA_MIN, teto));
      caixa.style.width = Math.min(largura, teto) + "px";
    }
    const menu = caixa.getBoundingClientRect();
    const esquerda = Math.max(MARGEM, Math.min(
      alvo.left, window.innerWidth - menu.width - MARGEM));
    let topo = alvo.top - menu.height - 6;
    if (topo < MARGEM) {
      topo = Math.min(alvo.bottom + 6, window.innerHeight - menu.height - MARGEM);
    }
    caixa.style.left = esquerda + "px";
    caixa.style.top = Math.max(MARGEM, topo) + "px";
  }

  // Texto com pontos de quebra depois dos separadores, para o nome longo
  // cair em linhas inteiras em vez de partir no meio de uma palavra.
  function textoQuebravel(alvo, texto) {
    const pedacos = String(texto || "").match(/[^-:/\u00b7_.\s]+[-:/\u00b7_.\s]*|\s+/g) || [String(texto || "")];
    pedacos.forEach((pedaco, i) => {
      alvo.appendChild(document.createTextNode(pedaco));
      if (i < pedacos.length - 1) { alvo.appendChild(document.createElement("wbr")); }
    });
  }

  function botaoPrincipal(dados) {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "menu-item" + (dados.ativo ? " ativo" : "");
    const rotulo = document.createElement("span");
    textoQuebravel(rotulo, dados.nome || "");
    botao.appendChild(rotulo);
    if (dados.dica && dados.dica !== dados.nome) {
      const dica = document.createElement("small");
      textoQuebravel(dica, dados.dica);
      botao.appendChild(dica);
    }
    botao.addEventListener("click", () => {
      fechar();
      if (dados.ao) { dados.ao(); }
    });
    return botao;
  }

  function comNiveis(dados) {
    const bloco = document.createElement("div");
    bloco.className = "menu-bloco";
    bloco.appendChild(botaoPrincipal(Object.assign({}, dados, { sub: null })));
    if (dados.lado) {
      bloco.classList.add("com-lado");
      const seta = document.createElement("button");
      seta.type = "button";
      seta.className = "menu-seta";
      seta.title = "Esforço de raciocínio";
      seta.textContent = "›";
      seta.addEventListener("click", () => dados.lado(seta));
      bloco.appendChild(seta);
    }
    if (!dados.sub || !dados.sub.length) { return bloco; }
    const linha = document.createElement("div");
    linha.className = "menu-sub";
    for (const nivel of dados.sub) {
      const botao = document.createElement("button");
      botao.type = "button";
      botao.className = "menu-nivel" + (nivel.ativo ? " ativo" : "");
      botao.textContent = nivel.nome || "";
      botao.addEventListener("click", () => {
        fechar();
        if (nivel.ao) { nivel.ao(); }
      });
      linha.appendChild(botao);
    }
    bloco.appendChild(linha);
    return bloco;
  }

  function abrir(ancora, itens) {
    if (!ancora) { return; }
    if (caixa && ancoraAtual === ancora) { fechar(); return; }
    fechar();
    caixa = document.createElement("div");
    caixa.className = "menu" + (ancora.classList.contains("chip") ? " menu-chip" : "");
    caixa.setAttribute("role", "menu");
    for (const dados of itens || []) {
      if (dados.grupo) {
        const titulo = document.createElement("div");
        titulo.className = "menu-grupo";
        titulo.textContent = dados.grupo;
        caixa.appendChild(titulo);
        continue;
      }
      if (dados.nome) { caixa.appendChild(comNiveis(dados)); }
    }
    if (!caixa.children.length) {
      const vazio = document.createElement("div");
      vazio.className = "menu-grupo";
      vazio.textContent = "Nada disponível";
      caixa.appendChild(vazio);
    }
    document.body.appendChild(caixa);
    ancoraAtual = ancora;
    posicionar();
  }

  document.addEventListener("pointerdown", (evento) => {
    if (!caixa) { return; }
    if (caixa.contains(evento.target)) { return; }
    if (typeof AtenasEsforco !== "undefined" && AtenasEsforco.contem(evento.target)) { return; }
    if (ancoraAtual && ancoraAtual.contains(evento.target)) { return; }
    fechar();
  });
  document.addEventListener("keydown", (evento) => {
    if (evento.key === "Escape") { fechar(); }
  });
  window.addEventListener("resize", fechar);

  return { abrir, fechar };
})();