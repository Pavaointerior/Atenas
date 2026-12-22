"use strict";

// Painéis laterais da tela de chat: o painel não tem cabeçalho — o botão de
// recolher flutua no alto, na borda interna, na mesma faixa do cabeçalho
// central; abaixo dele vem o corpo onde a tela põe o conteúdo, e uma alça de
// arrasto na borda interna. Recolhido, o painel vira trilho.
//
// O estado vive no localStorage: a largura é uma só; o recolhimento é guardado
// por modo de tela — "largo" e "estreito". O corte do estreito é o mesmo do
// UruChat (retrato ou até 1000px de largura): nele os painéis nascem
// recolhidos e se recolhem sozinhos quando a tela gira para esse modo. O
// módulo roda no fim do body, antes do primeiro desenho, então não há o
// painel que abre e fecha sozinho na carga.
const AtenasPainel = (() => {
  const CHAVE = "atenas.chat.paineis.v2";
  const LARGURA_PADRAO = 264;
  const LARGURA_MINIMA = 180;
  const LARGURA_MAXIMA = 460;
  const PASSO_TECLA = 24;
  const ESTREITO = window.matchMedia("(max-width: 1000px), (orientation: portrait)");

  const montados = [];

  function modo() {
    return ESTREITO.matches ? "estreito" : "largo";
  }

  function lerTudo() {
    try {
      const dados = JSON.parse(localStorage.getItem(CHAVE) || "{}");
      return dados && typeof dados === "object" ? dados : {};
    } catch (erro) {
      return {};
    }
  }

  function larguraValida(valor, padrao) {
    const numero = Number(valor);
    if (!Number.isFinite(numero)) { return padrao; }
    return Math.min(LARGURA_MAXIMA, Math.max(LARGURA_MINIMA, Math.round(numero)));
  }

  function recolhidoGuardado(lado) {
    const porModo = (lerTudo().recolhido || {})[modo()] || {};
    return porModo[lado];
  }

  function gravar(lado, largura, recolhido) {
    const tudo = lerTudo();
    const recolhidos = tudo.recolhido || {};
    tudo.largura = Object.assign({}, tudo.largura, { [lado]: largura });
    recolhidos[modo()] = Object.assign({}, recolhidos[modo()], { [lado]: recolhido });
    tudo.recolhido = recolhidos;
    try { localStorage.setItem(CHAVE, JSON.stringify(tudo)); } catch (erro) { return; }
  }

  function criar(elemento) {
    const lado = elemento.dataset.lado === "direita" ? "direita" : "esquerda";
    const salvo = lerTudo();
    const doModo = recolhidoGuardado(lado);
    let largura = larguraValida((salvo.largura || {})[lado], LARGURA_PADRAO);
    let recolhido = doModo === undefined ? true : Boolean(doModo);
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "lateral-recolher";
    // o painel direito usa o ícone de ajustes (duas linhas com bolinhas);
    // o esquerdo continua com a seta.
    botao.append(AtenasIcone.criar(lado === "direita" ? "ajustes" : "seta"));

    const corpo = document.createElement("div");
    corpo.className = "lateral-corpo";
    corpo.id = elemento.id + "-corpo";

    const alca = document.createElement("div");
    alca.className = "lateral-arrasto";
    alca.tabIndex = 0;
    alca.setAttribute("role", "separator");
    alca.setAttribute("aria-orientation", "vertical");
    alca.setAttribute("aria-label", "Largura do painel");

    elemento.append(botao, corpo, alca);

    function pintarLargura() {
      elemento.style.setProperty("--largura-lateral", largura + "px");
      alca.setAttribute("aria-valuenow", String(largura));
      alca.setAttribute("aria-valuemin", String(LARGURA_MINIMA));
      alca.setAttribute("aria-valuemax", String(LARGURA_MAXIMA));
    }

    function pintarRecolhido() {
      elemento.classList.toggle("recolhido", recolhido);
      botao.setAttribute("aria-expanded", String(!recolhido));
      botao.setAttribute("aria-controls", corpo.id);
      botao.title = (recolhido ? "Expandir" : "Recolher") + " painel";
      botao.setAttribute("aria-label", botao.title);
      gravar(lado, largura, recolhido);
    }

    function definirRecolhido(valor) {
      recolhido = valor;
      pintarRecolhido();
    }

    function alternar() {
      definirRecolhido(!recolhido);
    }

    function definirLargura(valor) {
      largura = larguraValida(valor, LARGURA_PADRAO);
      pintarLargura();
      gravar(lado, largura, recolhido);
    }

    // Virada de tela: no estreito os dois se recolhem; no largo, cada um volta
    // para o que o usuário tinha deixado.
    function ajustarModo() {
      const guardado = recolhidoGuardado(lado);
      recolhido = guardado === undefined || ESTREITO.matches || Boolean(guardado);
      pintarRecolhido();
    }

    // Arrasto com ponteiro capturado: o movimento continua fora da alça.
    alca.addEventListener("pointerdown", (evento) => {
      evento.preventDefault();
      alca.setPointerCapture(evento.pointerId);
      alca.classList.add("arrastando");
      const xInicial = evento.clientX;
      const larguraInicial = largura;

      function mover(movimento) {
        const andado = movimento.clientX - xInicial;
        definirLargura(lado === "esquerda" ? larguraInicial + andado : larguraInicial - andado);
      }

      function soltar() {
        alca.classList.remove("arrastando");
        alca.removeEventListener("pointermove", mover);
        alca.removeEventListener("pointerup", soltar);
        alca.removeEventListener("pointercancel", soltar);
      }

      alca.addEventListener("pointermove", mover);
      alca.addEventListener("pointerup", soltar);
      alca.addEventListener("pointercancel", soltar);
    });

    // Teclado na alça: setas mudam a largura, Enter e Espaço recolhem.
    alca.addEventListener("keydown", (evento) => {
      const passo = evento.key === "ArrowLeft" ? -PASSO_TECLA
        : evento.key === "ArrowRight" ? PASSO_TECLA : 0;
      if (passo) {
        evento.preventDefault();
        definirLargura(largura + (lado === "esquerda" ? passo : -passo));
      } else if (evento.key === "Enter" || evento.key === " ") {
        evento.preventDefault();
        alternar();
      }
    });

    alca.addEventListener("dblclick", alternar);
    botao.addEventListener("click", alternar);
    // Recolhido, o trilho todo é um botão: tocar nele expande o painel.
    elemento.addEventListener("click", (evento) => {
      if (!recolhido || document.documentElement.classList.contains("pd-janela")) { return; }
      if (!evento.target.closest(".lateral-recolher")) { definirRecolhido(false); }
    });

    pintarLargura();
    pintarRecolhido();

    const painel = {
      corpo: corpo,
      alternar: alternar,
      definirLargura: definirLargura,
      ajustarModo: ajustarModo,
    };
    montados.push(painel);
    return painel;
  }

  function montar(elementos) {
    const alvos = typeof elementos === "string"
      ? document.querySelectorAll(elementos)
      : elementos || document.querySelectorAll(".lateral");
    return Array.from(alvos).map(criar);
  }

  ESTREITO.addEventListener("change", () => {
    for (const painel of montados) { painel.ajustarModo(); }
  });

  return { criar, montar };
})();

// O módulo se monta sozinho: basta ter um <aside class="lateral"> na página.
// Esta folha entra no fim do body, então o DOM já está pronto.
AtenasPainel.montar();
