"use strict";

// Menu flutuante de escolhas (chips de modelo e agente, botão de anexar).
// Um menu por vez; tocar de novo na âncora fecha. Item com `sub` mostra os
// níveis do pai na mesma caixa, sem abrir um segundo menu.
const AtenasMenus = (() => {
  const MARGEM = 8;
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

  function botaoPrincipal(dados) {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "menu-item" + (dados.ativo ? " ativo" : "");
    const rotulo = document.createElement("span");
    rotulo.textContent = dados.nome || "";
    botao.appendChild(rotulo);
    if (dados.dica) {
      const dica = document.createElement("small");
      dica.textContent = dados.dica;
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
    caixa.className = "menu";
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