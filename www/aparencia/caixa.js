// Seção Caixa de digitação.
APARENCIA.secao({ id: 'caixa', nome: 'Caixa de digitação', opcoes: [
  { id: 'padrao', nome: 'Arredondada', css: '' },
  { id: 'compacta', nome: 'Compacta', css: 'body.tela-chat .caixa{padding-top:6px;gap:2px}body.tela-chat .caixa textarea{min-height:34px}' },
  { id: 'alta', nome: 'Alta', css: 'body.tela-chat .caixa textarea{min-height:110px}' },
  { id: 'reta', nome: 'Cantos retos', css: 'body.tela-chat .caixa{border-radius:6px}' },
  { id: 'contorno', nome: 'Com contorno', css: 'body.tela-chat .caixa{border:1px solid var(--acento)}' }
] });
