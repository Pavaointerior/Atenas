// Seção Painéis.
(function () {
  var semEsquerdo = 'body.tela-chat #painel-esquerda{display:none!important}';
  var semDireito = 'body.tela-chat #painel-direita,body.tela-chat .pd-fab{display:none!important}';
  APARENCIA.secao({ id: 'paineis', nome: 'Painéis', opcoes: [
    { id: 'padrao', nome: 'Os dois', css: '' },
    { id: 'esquerdo', nome: 'Só o esquerdo', css: semDireito },
    { id: 'direito', nome: 'Só o direito', css: semEsquerdo },
    { id: 'nenhum', nome: 'Nenhum', css: semEsquerdo + semDireito }
  ] });
})();
