"use strict";

// Modo live: mostra as falas na conversa enquanto a ligação está aberta.
// Ao desligar, o chat recarrega o histórico e substitui estes balões.
(function () {
  const conversa = document.getElementById("conversa");
  if (!conversa) { return; }

  function balao(papel) {
    const caixa = document.createElement("div");
    caixa.className = "msg " + papel;
    const corpo = document.createElement("div");
    corpo.className = "texto";
    caixa.appendChild(corpo);
    conversa.appendChild(caixa);
    return caixa;
  }

  let baloes = {};
  document.addEventListener("atenas:live-inicio", () => { baloes = {}; });
  document.addEventListener("atenas:live-falas", (evento) => {
    // só acompanha o fim se a pessoa já estava lá embaixo
    const noFim = conversa.scrollHeight - conversa.scrollTop - conversa.clientHeight < 80;
    let mudou = false;
    for (const fala of evento.detail || []) {
      if (!baloes[fala.n]) { baloes[fala.n] = balao(fala.papel); }
      const corpo = baloes[fala.n].firstChild;
      const texto = fala.texto.trim();
      if (corpo.textContent !== texto) { corpo.textContent = texto; mudou = true; }
    }
    if (mudou && noFim) { conversa.scrollTop = conversa.scrollHeight; }
  });
})();
