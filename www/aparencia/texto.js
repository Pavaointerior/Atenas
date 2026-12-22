// Seção Texto.
(function () {
  var alvo = 'body.tela-chat .msg .texto';
  function fonte(f) { return alvo + ',body.tela-chat .caixa textarea{font-family:' + f + '}'; }
  APARENCIA.secao({ id: 'tamanho', nome: 'Tamanho do texto', opcoes: [
    { id: 'padrao', nome: 'Normal', css: '' },
    { id: 'pequeno', nome: 'Pequeno', css: alvo + '{font-size:13.5px}' },
    { id: 'grande', nome: 'Grande', css: alvo + '{font-size:18px}' },
    { id: 'enorme', nome: 'Muito grande', css: alvo + '{font-size:21px}' }
  ] });
  APARENCIA.secao({ id: 'fonte', nome: 'Fonte', opcoes: [
    { id: 'padrao', nome: 'Do sistema', css: '' },
    { id: 'serifa', nome: 'Com serifa', css: fonte('Georgia,"Noto Serif",serif') },
    { id: 'mono', nome: 'Máquina', css: fonte('var(--fonte-mono)') }
  ] });
  APARENCIA.secao({ id: 'linhas', nome: 'Espaço entre linhas', opcoes: [
    { id: 'padrao', nome: 'Normal', css: '' },
    { id: 'junto', nome: 'Junto', css: alvo + '{line-height:1.4}' },
    { id: 'solto', nome: 'Solto', css: alvo + '{line-height:2}' }
  ] });
})();
