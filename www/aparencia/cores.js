// Seção Cores.
(function () {
  function paleta(v) {
    var nomes = ['fundo', 'painel', 'campo', 'codigo', 'texto', 'fraco', 'acento', 'acento-texto',
      'acento-suave', 'linha', 'usuario-fundo', 'usuario-texto'];
    return 'body.tela-chat{color-scheme:' + v[0] + ';' +
      nomes.map(function (n, i) { return '--' + n + ':' + v[i + 1] + ';'; }).join('') + '}' +
      'body.tela-chat .caixa:focus-within{background:var(--campo)}';
  }
  var claroCodigo = 'body.tela-chat{--cod-chave:#7b3fa0;--cod-texto:#1f7a52;--cod-numero:#9a6200;' +
    '--cod-titulo:#1d5f99;--cod-variavel:#a8402f}';
  APARENCIA.secao({ id: 'cores', nome: 'Cores', opcoes: [
    { id: 'padrao', nome: 'Noturno (padrão)', css: '' },
    { id: 'preto', nome: 'Preto', css: paleta(['dark', '#000000', '#000000', '#111111', '#0a0a0a',
      '#e8e8e8', '#8a8a8a', '#8fd0b0', '#000000', '#14201b', '#262626', '#17302a', '#d4f0e2']) },
    { id: 'azul', nome: 'Azul noite', css: paleta(['dark', '#0d1321', '#121a2b', '#18223a', '#0a0f1a',
      '#e1e7f5', '#8d99b5', '#8ab4ff', '#0d1321', '#1b2742', '#26324d', '#1f3158', '#dbe6ff']) },
    { id: 'claro', nome: 'Claro', css: paleta(['light', '#f6f7f9', '#ffffff', '#ffffff', '#eef1f5',
      '#14161c', '#666e7d', '#2f5bd0', '#ffffff', '#eef2fd', '#e1e4ea', '#dfe8fc', '#14161c']) + claroCodigo },
    { id: 'sepia', nome: 'Sépia', css: paleta(['light', '#f4ecd8', '#efe5cc', '#fbf5e6', '#eadfc3',
      '#3b2f20', '#7d6c52', '#8a5a2b', '#fbf5e6', '#e6d7b5', '#dccca8', '#e3d0a6', '#3b2f20']) + claroCodigo }
  ] });
})();
