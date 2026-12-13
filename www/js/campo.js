"use strict";

// Caixa de digitação que cresce com o texto.
// Cresce até o teto (400px ou metade da tela, o que for menor) e volta ao
// tamanho mínimo quando o campo esvazia. A conversa acima é flex:1, então
// encolhe sozinha e o texto novo continua colado no fim.
const AtenasCampo = (() => {
  const campo = document.getElementById("mensagem");
  const conversa = document.getElementById("conversa");
  const TETO = 400;
  const MINIMO = 56;
  const FIM = 40;

  function teto() {
    const metade = (window.innerHeight || 600) * 0.5;
    return Math.max(MINIMO + 20, Math.min(TETO, metade));
  }

  function coladoNoFim() {
    if (!conversa) { return false; }
    return (conversa.scrollHeight - conversa.scrollTop - conversa.clientHeight) < FIM;
  }

  function ajustar() {
    if (!campo || !campo.offsetParent) { return; }
    const colado = coladoNoFim();
    campo.style.height = "auto";
    const limite = teto();
    let altura = Math.min(campo.scrollHeight, limite);
    // scrollHeight não conta a borda: se sobrar 1-2px, completa.
    if (campo.scrollHeight > campo.clientHeight) { altura += 2; }
    campo.style.height = altura + "px";
    campo.style.overflowY = campo.scrollHeight > campo.clientHeight + 1 ? "auto" : "hidden";
    if (colado && conversa) { conversa.scrollTop = conversa.scrollHeight; }
  }

  if (campo) {
    campo.addEventListener("input", ajustar);
    campo.addEventListener("change", ajustar);
    campo.addEventListener("focus", ajustar);
    campo.addEventListener("compositionend", ajustar);
    let espera = null;
    window.addEventListener("resize", () => {
      clearTimeout(espera);
      espera = setTimeout(ajustar, 120);
    });
    document.addEventListener("visibilitychange", () => {
      if (!document.hidden) { ajustar(); }
    });
    ajustar();
  }

  return { ajustar };
})();