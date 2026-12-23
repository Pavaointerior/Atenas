// Engrenagem do chat: uma tela só de configurações.
// Cada seção é uma página aberta à direita. Para criar uma seção nova,
// basta acrescentar uma linha em SECOES.
(function () {
  'use strict';

  var SECOES = [
    { nome: 'Provedores', url: '/config.html' },
    { nome: 'Agentes', url: '/agentes.html' },
    { nome: 'Memória', url: '/memoria.html' },
    { nome: 'Voz', url: '/voz.html' },
    { nome: 'Aparência', url: '/aparencia.html' }
  ];
  // Dentro da tela, os atalhos de voltar e de trocar de página sobram.
  var ESCONDER = '.voltar, a.botao[href="/agentes.html"], a.botao[href="/config.html"]' +
    '{display:none !important}';
  var tela = null, quadro = null, botoes = [];

  function criar(tag, classe, texto) {
    var no = document.createElement(tag);
    if (classe) { no.className = classe; }
    if (texto) { no.textContent = texto; }
    return no;
  }

  function mostrar(indice) {
    botoes.forEach(function (b, i) { b.classList.toggle('ativo', i === indice); });
    quadro.src = SECOES[indice].url;
  }

  function fechar() {
    tela.hidden = true;
    quadro.src = 'about:blank';
  }

  function montar() {
    tela = criar('div', 'ajustes');

    var menu = criar('nav', 'ajustes-menu');
    var sair = criar('button', 'ajustes-fechar', '← Chat');
    sair.type = 'button';
    sair.onclick = fechar;
    menu.appendChild(sair);
    SECOES.forEach(function (secao, i) {
      var b = criar('button', 'ajustes-item', secao.nome);
      b.type = 'button';
      b.onclick = function () { mostrar(i); };
      botoes.push(b);
      menu.appendChild(b);
    });

    quadro = criar('iframe', 'ajustes-quadro');
    quadro.title = 'Configurações';
    quadro.onload = function () {
      var doc = quadro.contentDocument;
      if (!doc || !doc.head) { return; }
      var regra = doc.createElement('style');
      regra.textContent = ESCONDER;
      doc.head.appendChild(regra);
    };

    tela.appendChild(menu);
    tela.appendChild(quadro);
    document.body.appendChild(tela);
  }

  function abrir() {
    if (!tela) { montar(); }
    // as cores podem ter mudado na seção Aparência: relê a cada abertura
    var estilo = getComputedStyle(document.body);
    tela.style.backgroundColor = estilo.backgroundColor;
    tela.style.color = estilo.color;
    tela.hidden = false;
    mostrar(0);
  }

  var lugar = document.getElementById('painel-esquerda');
  if (!lugar) { return; }

  // Botão do pé do painel esquerdo (aberto ou em trilho).
  function botaoDoPe(classe, titulo, desenho, acao) {
    var botao = criar('button', 'pe-botao ' + classe);
    botao.type = 'button';
    botao.title = titulo;
    botao.setAttribute('aria-label', titulo);
    botao.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true">' + desenho + '</svg>';
    // sem o stopPropagation, o toque no trilho recolhido também abriria o painel
    botao.onclick = function (evento) { evento.stopPropagation(); acao(); };
    lugar.appendChild(botao);
  }

  botaoDoPe('navegador-botao', 'Navegador',
    '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
    function () {
      if (typeof AtenasNavSobre === 'undefined' || !AtenasNavSobre.abrir()) { location.href = '/navegador.html'; }
    });

  botaoDoPe('ajustes-botao', 'Configurações',
    '<circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r="7"/>' +
    '<path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9L7 7M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>',
    abrir);

  // aplica a aparência escolhida assim que o chat abre
  var aparencia = document.createElement('script');
  aparencia.src = '/js/aparencia.js';
  document.body.appendChild(aparencia);
})();
