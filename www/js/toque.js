// Toque sem marca: em tela de toque, o :hover "gruda" no botão depois do
// clique e o foco deixa um contorno. Aqui os dois são removidos.
(function () {
  'use strict';
  if (!window.matchMedia('(pointer: coarse)').matches) { return; }

  function limpar(dono) {
    var regras;
    try { regras = dono.cssRules; } catch (erro) { return; }
    for (var i = regras.length - 1; i >= 0; i--) {
      var regra = regras[i];
      if (regra.selectorText) {
        if (regra.selectorText.indexOf(':hover') < 0) { continue; }
        // separa só nas vírgulas fora de parênteses
        var sobra = regra.selectorText.split(/,(?![^()]*\))/).filter(function (s) {
          return s.indexOf(':hover') < 0;
        });
        if (sobra.length) { regra.selectorText = sobra.join(','); }
        else { dono.deleteRule(i); }
      } else if (regra.cssRules) {
        limpar(regra);
      }
    }
  }

  function limparTudo() {
    Array.prototype.forEach.call(document.styleSheets, limpar);
  }

  limparTudo();
  window.addEventListener('load', limparTudo);

  // tira o foco do botão depois que o toque fez a função dele
  document.addEventListener('click', function (evento) {
    if (!evento.detail) { return; }
    var alvo = evento.target.closest('button, a, summary, [role="button"]');
    if (!alvo) { return; }
    setTimeout(function () {
      if (document.activeElement === alvo) { alvo.blur(); }
    }, 0);
  }, true);
})();
