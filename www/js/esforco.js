"use strict";

// Janelinha de esforço, à direita de cada modelo no menu do chip.
const AtenasEsforco = (() => {
  let janela = null;

  function fechar() {
    if (janela) { janela.remove(); janela = null; }
  }

  function item(texto, ativo, ao) {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "menu-item" + (ativo ? " ativo" : "");
    botao.textContent = texto;
    if (ao) { botao.addEventListener("click", ao); } else { botao.disabled = true; }
    return botao;
  }

  function posicionar(ancora) {
    const alvo = ancora.getBoundingClientRect();
    const caixa = janela.getBoundingClientRect();
    const menu = ancora.closest(".menu").getBoundingClientRect();
    let esquerda = menu.right + 4;
    if (esquerda + caixa.width > window.innerWidth - 8) {
      esquerda = Math.max(8, alvo.left - caixa.width - 4);
    }
    janela.style.left = esquerda + "px";
    janela.style.top = Math.max(8, Math.min(alvo.top,
      window.innerHeight - caixa.height - 8)) + "px";
  }

  async function abrir(ancora, modelo, avisar) {
    fechar();
    const minha = document.createElement("div");
    janela = minha;
    minha.className = "menu menu-lado";
    minha.appendChild(item("carregando…"));
    document.body.appendChild(minha);
    posicionar(ancora);
    try {
      const dados = await Atenas.enviar("/api/provedores/esforco", { modelo });
      if (janela !== minha) { return; }
      minha.textContent = "";
      for (const nivel of dados.niveis) {
        minha.appendChild(item(nivel.nome, nivel.id === dados.atual, async () => {
          try {
            await Atenas.enviar("/api/provedores/esforco", { modelo, nivel: nivel.id });
            AtenasMenus.fechar();
            avisar("Esforço: " + nivel.nome, "ok");
          } catch (erro) {
            avisar(erro.message, "erro");
          }
        }));
      }
      if (!dados.niveis.length) { minha.appendChild(item("sem ajuste neste modelo")); }
      posicionar(ancora);
    } catch (erro) {
      fechar();
      avisar(erro.message, "erro");
    }
  }

  return { abrir, fechar, contem: (alvo) => Boolean(janela && janela.contains(alvo)) };
})();
