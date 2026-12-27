// Engrenagem do chat e os botões do pé do painel esquerdo.
// A tela de ajustes em si vive em js/ajustes.js: é a mesma que o cartão
// "Configurações" da tela inicial abre.
(function () {
  'use strict';

  var lugar = document.getElementById('painel-esquerda');
  if (!lugar) { return; }

  // Botão do pé do painel esquerdo (aberto ou em trilho).
  function botaoDoPe(classe, titulo, desenho, acao) {
    var botao = document.createElement('button');
    botao.className = 'pe-botao ' + classe;
    botao.type = 'button';
    botao.title = titulo;
    botao.setAttribute('aria-label', titulo);
    botao.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true">' + desenho + '</svg>';
    // sem o stopPropagation, o toque no trilho recolhido também abriria o painel
    botao.onclick = function (evento) { evento.stopPropagation(); acao(); };
    lugar.appendChild(botao);
  }

  botaoDoPe('inicio-botao', 'Início',
    '<path d="M3 11l9-7 9 7"/><path d="M5.5 9.5V20h13V9.5"/><path d="M10 20v-5.5h4V20"/>',
    function () { location.href = '/'; });

  botaoDoPe('navegador-botao', 'Navegador',
    '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
    function () {
      if (typeof AtenasNavSobre === 'undefined' || !AtenasNavSobre.abrir()) { location.href = '/navegador.html'; }
    });

  botaoDoPe('ajustes-botao', 'Configurações',
    '<circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r="7"/>' +
    '<path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9L7 7M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>',
    function () { AtenasAjustes.abrir(); });

  // aplica a aparência escolhida assim que o chat abre
  var aparencia = document.createElement('script');
  aparencia.src = '/js/aparencia.js';
  document.body.appendChild(aparencia);
})();
