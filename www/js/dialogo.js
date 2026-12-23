"use strict";

// Diálogos do Atenas: pedir um texto e confirmar uma ação.
//
// Substituem prompt() e confirm(), que não abrem no WebView do APK (o
// python-for-android não liga o onJsPrompt/onJsConfirm). São a única janela
// modal do app, então vivem num módulo só, com o CSS em css/dialogo.css.
const AtenasDialogo = (() => {
  let aberto = null; // { caixa, resolver }

  function aoTeclar(evento) {
    if (aberto && evento.key === "Escape") {
      evento.preventDefault();
      encerrar(null);
    }
  }

  function encerrar(valor) {
    if (!aberto) { return; }
    const { caixa, resolver } = aberto;
    aberto = null;
    document.removeEventListener("keydown", aoTeclar, true);
    caixa.remove();
    resolver(valor);
  }

  function montar(titulo, texto) {
    const caixa = document.createElement("div");
    caixa.className = "dialogo";
    const moldura = document.createElement("div");
    moldura.className = "dialogo-caixa";
    moldura.setAttribute("role", "dialog");
    moldura.setAttribute("aria-modal", "true");
    moldura.setAttribute("aria-label", titulo);

    const nome = document.createElement("h2");
    nome.className = "dialogo-titulo";
    nome.textContent = titulo;
    moldura.append(nome);

    if (texto) {
      const aviso = document.createElement("p");
      aviso.className = "dialogo-texto";
      aviso.textContent = texto;
      moldura.append(aviso);
    }
    caixa.append(moldura);
    caixa.addEventListener("pointerdown", (evento) => {
      if (evento.target === caixa) { encerrar(null); }
    });
    return { caixa, moldura };
  }

  function botao(rotulo, classe) {
    const elemento = document.createElement("button");
    elemento.type = "button";
    elemento.textContent = rotulo;
    if (classe) { elemento.className = classe; }
    return elemento;
  }

  function abrir(caixa, preparar) {
    if (aberto) { encerrar(null); }
    document.body.append(caixa);
    document.addEventListener("keydown", aoTeclar, true);
    return new Promise((resolver) => {
      aberto = { caixa: caixa, resolver: resolver };
      preparar();
    });
  }

  /** Pede um texto. Devolve o texto aparado ou null (cancelou/vazio). */
  function pedir(titulo, valorInicial, rotulo) {
    const { caixa, moldura } = montar(titulo, "");
    const campo = document.createElement("input");
    campo.type = "text";
    campo.className = "dialogo-campo";
    campo.value = valorInicial || "";
    campo.setAttribute("aria-label", titulo);

    const acoes = document.createElement("div");
    acoes.className = "dialogo-acoes";
    const cancelar = botao("Cancelar");
    const salvar = botao(rotulo || "Salvar", "primario");
    acoes.append(cancelar, salvar);
    moldura.append(campo, acoes);

    return abrir(caixa, () => {
      cancelar.addEventListener("click", () => encerrar(null));
      salvar.addEventListener("click", () => encerrar(campo.value.trim() || null));
      campo.addEventListener("keydown", (evento) => {
        if (evento.key === "Enter") {
          evento.preventDefault();
          encerrar(campo.value.trim() || null);
        }
      });
      campo.focus();
      campo.select();
    });
  }

  /** Confirma uma ação destrutiva. Devolve true só quando ele confirma. */
  function confirmar(titulo, texto, rotulo) {
    const { caixa, moldura } = montar(titulo, texto);
    const acoes = document.createElement("div");
    acoes.className = "dialogo-acoes";
    const cancelar = botao("Cancelar");
    const apagar = botao(rotulo || "Apagar", "perigo");
    acoes.append(cancelar, apagar);
    moldura.append(acoes);

    return abrir(caixa, () => {
      cancelar.addEventListener("click", () => encerrar(false));
      apagar.addEventListener("click", () => encerrar(true));
      cancelar.focus();
    });
  }

  /** Pede aprovação para o agente usar uma ferramenta. Devolve true/false. */
  async function aprovar(pergunta, nome, argumentos) {
    const { caixa, moldura } = montar("Aprovar ferramenta", pergunta);
    const detalhes = document.createElement("div");
    detalhes.className = "dialogo-detalhes";
    const pre = document.createElement("pre");
    pre.className = "dialogo-args";
    let corpoArgs = argumentos;
    if (typeof corpoArgs === "string") {
      try { corpoArgs = JSON.parse(corpoArgs); } catch (erro) { corpoArgs = argumentos; }
    }
    if (typeof corpoArgs === "string") {
      pre.textContent = nome + "(" + corpoArgs + ")";
    } else {
      pre.textContent = nome + "(" + JSON.stringify(corpoArgs || {}, null, 2) + ")";
    }
    detalhes.append(pre);
    moldura.append(detalhes);

    const acoes = document.createElement("div");
    acoes.className = "dialogo-acoes";
    const recusar = botao("Recusar");
    const aprovarBtn = botao("Aprovar", "primario");
    acoes.append(recusar, aprovarBtn);
    moldura.append(acoes);

    return abrir(caixa, () => {
      recusar.addEventListener("click", () => encerrar(false));
      aprovarBtn.addEventListener("click", () => encerrar(true));
      recusar.focus();
    });
  }

  /** Fecha a janela aberta como se o usuário tivesse cancelado. */
  function fechar() {
    encerrar(null);
  }

  return { pedir, confirmar, aprovar, fechar };
})();
