// Tela Memória: escolhe um arquivo, corrige o texto, salva ou apaga.
(function () {
  'use strict';

  function el(id) { return document.getElementById(id); }
  var arquivos = [], atual = 'perfil', armado = false;

  function avisar(texto) { el('status').textContent = texto; }

  function desarmar() {
    armado = false;
    el('apagar').textContent = 'Apagar arquivo';
  }

  function escolher(nome) {
    atual = nome;
    desarmar();
    arquivos.forEach(function (a) {
      if (a.nome === nome) { el('texto').value = a.texto; }
    });
    Array.prototype.forEach.call(el('arquivos').children, function (b) {
      b.classList.toggle('ativo', b.textContent === nome);
    });
  }

  function carregar() {
    return fetch('/api/memoria').then(function (r) { return r.json(); }).then(function (d) {
      if (d.erro) { throw new Error(d.erro); }
      arquivos = d.arquivos;
      el('arquivos').textContent = '';
      arquivos.forEach(function (a) {
        var b = document.createElement('button');
        b.type = 'button';
        b.textContent = a.nome;
        b.onclick = function () { avisar(''); escolher(a.nome); };
        el('arquivos').appendChild(b);
      });
      var existe = arquivos.some(function (a) { return a.nome === atual; });
      escolher(existe ? atual : 'perfil');
    });
  }

  function gravar(texto, aviso) {
    fetch('/api/memoria/salvar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ arquivo: atual, texto: texto })
    }).then(function (r) { return r.json(); }).then(function (d) {
      if (d.erro) { throw new Error(d.erro); }
      return carregar().then(function () { avisar(aviso); });
    }).catch(function (e) { avisar('Erro: ' + e.message); });
  }

  el('salvar').onclick = function () { gravar(el('texto').value, 'Salvo'); };
  // dois toques: sem janela de confirmação e sem apagar por engano
  el('apagar').onclick = function () {
    if (!armado) {
      armado = true;
      el('apagar').textContent = 'Toque de novo para apagar';
      return;
    }
    gravar('', 'Apagado');
  };
  carregar().catch(function (e) { avisar('Erro: ' + e.message); });
})();
