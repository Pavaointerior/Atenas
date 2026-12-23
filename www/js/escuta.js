"use strict";

// Voz: botão liga/desliga nas Configurações e, quando a escuta chama, abre o
// chat e liga o Live.
(function () {
  if (window.top !== window) { return; }  // navegador aberto por cima do chat
  const pagina = location.pathname;

  if (pagina === "/config.html") {
    const barra = document.querySelector("header .direita");
    const status = document.getElementById("status");
    if (barra) {
      const botao = document.createElement("button");
      botao.type = "button";
      botao.hidden = true;
      barra.prepend(botao);
      let ligada = false;
      const desenhar = (e) => {
        ligada = !!e.ligada;
        botao.hidden = !e.disponivel;
        botao.textContent = ligada ? "Voz: ligada" : "Voz: desligada";
        botao.title = e.situacao || "";
        if (e.falta && e.falta.length) {
          Atenas.status(status, "Libere " + e.falta[0] + " e toque de novo", "erro");
        } else if (ligada && String(e.situacao).startsWith("erro")) {
          Atenas.status(status, e.situacao, "erro");
        }
      };
      const ler = () => Atenas.pedir("/api/escuta").then(desenhar).catch(() => {});
      botao.addEventListener("click", async () => {
        try {
          desenhar(await Atenas.enviar("/api/escuta", { ligada: !ligada }));
          setTimeout(ler, 3000);
        } catch (erro) { Atenas.status(status, erro.message, "erro"); }
      });
      ler();
    }
  }

  const noChat = pagina === "/chat.html";
  let ocupado = false;
  setInterval(async () => {
    if (ocupado || document.visibilityState !== "visible" || document.readyState !== "complete") { return; }
    // no chat, só atende depois que a conversa inicial carregou
    if (noChat && !(typeof AtenasChat !== "undefined" && AtenasChat.sessao())) { return; }
    ocupado = true;
    try {
      const dados = await Atenas.enviar("/api/escuta/pedido", { atender: noChat });
      if (dados.pedido) {
        if (noChat) {
          const live = document.getElementById("live");
          // chamado pelo nome: conversa nova daquele agente
          if (dados.agente && live && !live.classList.contains("on")) { await AtenasChat.nova(dados.agente, ""); }
          if (live && !live.classList.contains("on")) { window.AtenasPorVoz = true; live.click(); }
        } else {
          location.href = "/chat.html";
        }
      }
    } catch (erro) { /* próxima volta tenta de novo */ }
    ocupado = false;
  }, 1500);
})();
