"use strict";

// Aviso de rede: só acorda quando um pedido falha de verdade, checa /api/ping
// a cada 2s por até 60s e recarrega uma única vez quando o servidor volta.
// Fora disso fica dormindo — olhar a tela com o servidor fora não dispara nada.
const AtenasReconectar = (() => {
  const ESPERA = 2000;
  const PACIENTE = 60000;
  const aviso = document.getElementById("aviso-reconexao");
  let perdido = false;
  let inicio = 0;
  let relogio = null;
  let recarregando = false;

  function mostrar(texto, estado) {
    if (!aviso) { return; }
    aviso.textContent = texto;
    aviso.hidden = false;
    aviso.dataset.estado = estado || "";
  }

  function esconder() {
    if (!aviso) { return; }
    aviso.hidden = true;
    aviso.textContent = "";
    aviso.dataset.estado = "";
  }

  async function vivo() {
    try {
      await Atenas.pedir("/api/ping");
      return true;
    } catch (erro) {
      return false;
    }
  }

  async function conferir() {
    if (!perdido || recarregando) { return; }
    if (await vivo()) {
      perdido = false;
      recarregando = true;
      mostrar("Conectado! Atualizando…", "bom");
      setTimeout(() => location.reload(), 400);
      return;
    }
    if (Date.now() - inicio > PACIENTE) {
      mostrar("O servidor não voltou. Atualize a página quando ele estiver de pé.", "ruim");
      return;
    }
    relogio = setTimeout(conferir, ESPERA);
  }

  function falhou() {
    if (perdido || recarregando) { return; }
    perdido = true;
    inicio = Date.now();
    mostrar("Conexão perdida. Reconectando…", "ruim");
    relogio = setTimeout(conferir, ESPERA);
  }

  window.addEventListener("online", esconder);

  return { falhou, perdido: () => perdido };
})();