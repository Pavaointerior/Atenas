// Seção Mensagens.
(function () {
  var eu = 'body.tela-chat .msg.user .texto';
  var ele = 'body.tela-chat .msg.assistant > .texto';
  APARENCIA.secao({ id: 'mensagens', nome: 'Mensagens', opcoes: [
    { id: 'padrao', nome: 'Balão só nas minhas', css: '' },
    { id: 'sem', nome: 'Sem balões', css: eu + '{background:none;padding:0;color:var(--acento);font-weight:600}' },
    { id: 'dois', nome: 'Balões nos dois', css: ele + '{background:var(--campo);padding:12px 16px;border-radius:20px 20px 20px 6px}' },
    { id: 'retos', nome: 'Balões retos', css: eu + '{border-radius:6px}' },
    { id: 'linhas', nome: 'Separadas por linha', css: 'body.tela-chat .msg.assistant{border-bottom:1px solid var(--linha);padding-bottom:16px}' }
  ] });
  APARENCIA.secao({ id: 'largura', nome: 'Largura da conversa', opcoes: [
    { id: 'padrao', nome: 'Média', css: '' },
    { id: 'estreita', nome: 'Estreita', css: 'body.tela-chat{--coluna:520px}' },
    { id: 'larga', nome: 'Larga', css: 'body.tela-chat{--coluna:920px}' },
    { id: 'cheia', nome: 'Tela cheia', css: 'body.tela-chat{--coluna:3000px}' }
  ] });
})();
