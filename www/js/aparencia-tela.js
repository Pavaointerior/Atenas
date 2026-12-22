// Tela Aparência: cada seção é uma "tagzinha" que abre as opções.
(function () {
  'use strict';

  function el(id) { return document.getElementById(id); }
  var abertas = {};

  function botao(texto, ativo, acao) {
    var b = document.createElement('button');
    b.type = 'button';
    b.textContent = texto;
    if (ativo) { b.className = 'primario'; }
    b.onclick = acao;
    return b;
  }

  function desenhar() {
    var escolhas = APARENCIA.escolhas();
    el('secoes').textContent = '';
    APARENCIA.secoes.forEach(function (s) {
      var caixa = document.createElement('details');
      caixa.open = !!abertas[s.id];
      caixa.ontoggle = function () { abertas[s.id] = caixa.open; };
      var titulo = document.createElement('summary');
      titulo.textContent = s.nome;
      var lista = document.createElement('div');
      lista.className = 'ap-opcoes';
      s.opcoes.forEach(function (o) {
        var ativo = (escolhas[s.id] || 'padrao') === o.id;
        lista.appendChild(botao(o.nome, ativo, function () {
          APARENCIA.escolher(s.id, o.id);
          desenhar();
        }));
      });
      caixa.appendChild(titulo);
      caixa.appendChild(lista);
      el('secoes').appendChild(caixa);
    });

    el('temas').textContent = '';
    Object.keys(APARENCIA.temas()).forEach(function (nome) {
      el('temas').appendChild(botao(nome, false, function () {
        APARENCIA.usarTema(nome);
        desenhar();
      }));
      el('temas').appendChild(botao('✕', false, function () {
        APARENCIA.apagarTema(nome);
        desenhar();
      }));
    });
  }

  el('padrao').onclick = function () { APARENCIA.padrao(); desenhar(); };
  el('salvar').onclick = function () {
    var nome = el('nome').value.trim();
    if (!nome) { return; }
    APARENCIA.salvarTema(nome);
    el('nome').value = '';
    desenhar();
  };
  APARENCIA.aoMudar = desenhar;
  desenhar();
})();
