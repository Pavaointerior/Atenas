// Aparência do chat: junta as opções escolhidas e aplica como CSS.
// Cada seção é um arquivo em /aparencia/. Seção nova = arquivo novo + nome em ARQUIVOS.
// A primeira opção de cada seção é o padrão (sem CSS nenhum).
(function () {
  'use strict';

  var ARQUIVOS = ['cores', 'paineis', 'cabecalho', 'mensagens', 'texto', 'caixa', 'detalhes'];
  var CHAVE = 'atenas-aparencia';
  var secoes = [];
  var api = window.APARENCIA = { secoes: secoes, aoMudar: null };

  function ler() {
    var dados = {};
    try { dados = JSON.parse(localStorage.getItem(CHAVE)) || {}; } catch (e) { dados = {}; }
    dados.escolhas = dados.escolhas || {};
    dados.temas = dados.temas || {};
    return dados;
  }

  function gravar(dados) {
    try { localStorage.setItem(CHAVE, JSON.stringify(dados)); } catch (e) { /* sem armazenamento */ }
    aplicar();
    // a tela de ajustes roda dentro do chat: avisa o chat para mudar na hora
    if (window.parent !== window && window.parent.APARENCIA) { window.parent.APARENCIA.aplicar(); }
  }

  // Sem o painel esquerdo, a engrenagem vai para o cabeçalho: nunca some.
  function guardarEngrenagem(escolha) {
    var botao = document.querySelector('.ajustes-botao');
    if (!botao) { return; }
    var semEsquerdo = escolha === 'direito' || escolha === 'nenhum';
    var lugar = semEsquerdo ? document.querySelector('header .direita')
      : document.getElementById('painel-esquerda');
    if (lugar && botao.parentNode !== lugar) { lugar.appendChild(botao); }
  }

  function aplicar() {
    if (!document.body.classList.contains('tela-chat')) { return; }
    var escolhas = ler().escolhas;
    var css = secoes.map(function (s) {
      var opcao = s.opcoes.filter(function (o) { return o.id === escolhas[s.id]; })[0];
      return opcao ? opcao.css : '';
    }).join('\n');
    var estilo = document.getElementById('aparencia');
    if (!estilo) {
      estilo = document.createElement('style');
      estilo.id = 'aparencia';
      document.head.appendChild(estilo);
    }
    estilo.textContent = css;
    guardarEngrenagem(escolhas.paineis);
  }

  api.aplicar = aplicar;
  api.secao = function (secao) {
    secoes.push(secao);
    aplicar();
    if (api.aoMudar) { api.aoMudar(); }
  };
  api.escolhas = function () { return ler().escolhas; };
  api.temas = function () { return ler().temas; };
  api.escolher = function (secao, opcao) {
    var d = ler();
    d.escolhas[secao] = opcao;
    gravar(d);
  };
  api.padrao = function () { var d = ler(); d.escolhas = {}; gravar(d); };
  api.salvarTema = function (nome) { var d = ler(); d.temas[nome] = d.escolhas; gravar(d); };
  api.usarTema = function (nome) { var d = ler(); d.escolhas = d.temas[nome] || {}; gravar(d); };
  api.apagarTema = function (nome) { var d = ler(); delete d.temas[nome]; gravar(d); };

  ARQUIVOS.forEach(function (nome) {
    var s = document.createElement('script');
    s.src = '/aparencia/' + nome + '.js';
    s.async = false;
    document.head.appendChild(s);
  });
})();
