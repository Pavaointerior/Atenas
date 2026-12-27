"use strict";

// Tela de ajustes: um menu de seções à esquerda e um iframe à direita com as
// páginas de configuração. É a mesma tela para as duas portas: o botão de
// engrenagem no chat e o cartão "Configurações" da tela inicial.
const AtenasAjustes = (() => {
  // Uma seção nova é uma linha aqui.
  const SECOES = [
    { nome: "Provedores", url: "/config.html" },
    { nome: "Agentes", url: "/agentes.html" },
    { nome: "Memória", url: "/memoria.html" },
    { nome: "Voz", url: "/voz.html" },
    { nome: "Aparência", url: "/aparencia.html" },
    { nome: "Mascotes", url: "/mascotes.html" },
  ];
  // Dentro da tela, os atalhos de voltar e de trocar de página sobram: lá eles
  // são seções do menu. A regra entra depois das folhas da página, com o mesmo
  // seletor delas, então vence pela ordem — sem precisar de !important.
  const ESCONDER = 'header .voltar, a.botao[href="/agentes.html"],' +
    ' a.botao[href="/config.html"] { display: none; }';
  let tela = null, quadro = null, botoes = [];

  function criar(tag, classe, texto) {
    const no = document.createElement(tag);
    if (classe) { no.className = classe; }
    if (texto) { no.textContent = texto; }
    return no;
  }

  function mostrar(indice) {
    botoes.forEach((b, i) => b.classList.toggle("ativo", i === indice));
    quadro.src = SECOES[indice].url;
  }

  function fechar() {
    if (!tela) { return; }
    tela.hidden = true;
    quadro.src = "about:blank";
  }

  // Casa do canto: fecha a tela e devolve quem abriu (o chat ou o início).
  const CASA = '<svg viewBox="0 0 24 24" aria-hidden="true">' +
    '<path d="M3 11l9-7 9 7"/><path d="M5.5 9.5V20h13V9.5"/>' +
    '<path d="M10 20v-5.5h4V20"/></svg>';

  function montar() {
    tela = criar("div", "ajustes");

    const menu = criar("nav", "ajustes-menu");
    const sair = criar("button", "ajustes-fechar");
    sair.type = "button";
    sair.title = "Fechar";
    sair.setAttribute("aria-label", "Fechar");
    sair.innerHTML = CASA;
    sair.onclick = fechar;
    menu.appendChild(sair);
    SECOES.forEach((secao, i) => {
      const b = criar("button", "ajustes-item", secao.nome);
      b.type = "button";
      b.onclick = () => mostrar(i);
      botoes.push(b);
      menu.appendChild(b);
    });

    quadro = criar("iframe", "ajustes-quadro");
    quadro.title = "Configurações";
    quadro.onload = () => {
      const doc = quadro.contentDocument;
      if (!doc || !doc.head) { return; }
      const regra = doc.createElement("style");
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
    const estilo = getComputedStyle(document.body);
    tela.style.backgroundColor = estilo.backgroundColor;
    tela.style.color = estilo.color;
    tela.hidden = false;
    mostrar(0);
  }

  // Na tela inicial o cartão "Configurações" aponta para /config.html: com a
  // tela de ajustes por perto, o toque abre a tela inteira em vez da página
  // solta — assim as duas portas mostram a mesma coisa.
  function ligarCartoes() {
    document.querySelectorAll('a.cartao[href="/config.html"]').forEach((link) => {
      link.addEventListener("click", (evento) => {
        evento.preventDefault();
        abrir();
      });
    });
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", ligarCartoes);
  } else {
    ligarCartoes();
  }

  return { abrir, fechar };
})();
