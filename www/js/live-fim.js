"use strict";

// Fim do Live sem tocar no botão (palavra "encerrar" ou 10 s de silêncio) e,
// quando foi aberto pela voz, o "tu-tu" e o agente falando primeiro.
(function () {
  const botao = document.getElementById("live");
  if (!botao) { return; }
  const SILENCIO_MS = 10000;
  const VOLUME_DE_FALA = 0.04;   // média quadrática do microfone
  const ORDEM = /\bencerr(ar|a|e)$/;
  let ultimo = 0, textos = "", encerrou = false, saudado = false;

  function zerar() { ultimo = 0; textos = ""; encerrou = false; saudado = false; }

  function desligar(motivo) {
    if (encerrou || !botao.classList.contains("on")) { return; }
    encerrou = true;
    botao.click();
    setTimeout(() => Atenas.status(document.getElementById("status"), motivo, "ok"), 600);
  }

  // Só vale como ordem uma frase curta: "encerrar", "pode encerrar".
  function pediuFim(falas) {
    const fala = (falas || []).filter((f) => f.papel === "user").pop();
    if (!fala) { return false; }
    const texto = fala.texto.toLowerCase().replace(/[^a-zà-ú ]/g, " ").trim();
    return texto.split(/\s+/).length <= 4 && ORDEM.test(texto);
  }

  function bipe() {
    const som = new (window.AudioContext || window.webkitAudioContext)();
    [0, 0.14].forEach((inicio) => {
      const nota = som.createOscillator(), volume = som.createGain();
      nota.frequency.value = 880;
      volume.gain.value = 0.15;
      nota.connect(volume);
      volume.connect(som.destination);
      nota.start(som.currentTime + inicio);
      nota.stop(som.currentTime + inicio + 0.09);
    });
    setTimeout(() => som.close(), 600);
  }

  function saudar() {
    saudado = true;
    if (!window.AtenasPorVoz) { return; }
    window.AtenasPorVoz = false;
    bipe();
    setTimeout(() => Atenas.enviar("/api/voz/live/saudar", {}).catch(() => {}), 800);
  }

  document.addEventListener("atenas:live-inicio", zerar);
  document.addEventListener("atenas:live-fim", zerar);

  document.addEventListener("atenas:live-mic", (evento) => {
    const amostras = evento.detail;
    let soma = 0;
    for (let i = 0; i < amostras.length; i++) { soma += amostras[i] * amostras[i]; }
    if (ultimo && Math.sqrt(soma / amostras.length) > VOLUME_DE_FALA) { ultimo = Date.now(); }
  });

  document.addEventListener("atenas:live-estado", (evento) => {
    const { dados, falando } = evento.detail;
    if (!saudado) { saudar(); }
    const novos = JSON.stringify(dados.falas || []);
    if (!ultimo || falando || dados.audio || dados.ferramenta || novos !== textos) {
      ultimo = Date.now();
    }
    if (novos !== textos) {
      textos = novos;
      if (pediuFim(dados.falas)) { desligar("Modo live encerrado a seu pedido"); return; }
    }
    if (Date.now() - ultimo >= SILENCIO_MS) { desligar("Modo live encerrado por silêncio"); }
  });
})();
