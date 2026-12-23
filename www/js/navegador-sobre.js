"use strict";

// Com o Live ligado, o navegador abre por cima do chat: sair da tela cortaria a voz.
const AtenasNavSobre = (() => {
  let caixa = null;

  function fechar() {
    if (!caixa) { return; }
    caixa.remove();
    caixa = null;
    Atenas.enviar("/api/nav/esconder").catch(() => {});
  }

  function abrir() {
    const live = document.getElementById("live");
    if (!live || !live.classList.contains("on")) { return false; }
    if (caixa) { return true; }
    caixa = document.createElement("div");
    caixa.style.cssText = "position:fixed;inset:0;z-index:2000;background:#0e1214;box-sizing:border-box;"
      + "padding:env(safe-area-inset-top,0px) 0 env(safe-area-inset-bottom,0px)";
    const quadro = document.createElement("iframe");
    quadro.title = "Navegador";
    quadro.style.cssText = "display:block;width:100%;height:100%;border:0";
    // as margens das barras já estão na caixa
    quadro.addEventListener("load", () => { quadro.contentDocument.body.style.padding = "0"; });
    quadro.src = "/navegador.html";
    caixa.appendChild(quadro);
    document.body.appendChild(caixa);
    history.pushState({ atenasNav: true }, "");  // o gesto de voltar só fecha o navegador
    return true;
  }

  window.addEventListener("popstate", fechar);
  window.addEventListener("message", (evento) => {
    if (evento.origin === location.origin && evento.data === "atenas:fechar-nav") { history.back(); }
  });

  return { abrir };
})();
