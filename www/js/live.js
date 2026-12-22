"use strict";

// Modo live: microfone da WebView -> PCM 16 kHz -> servidor -> PCM 24 kHz de volta.
(function () {
  const botao = document.getElementById("live");
  if (!botao) { return; }
  const TAXA_ENVIO = 16000, TAXA_FALA = 24000, PEDACO = 3200;
  let ligado = false, contexto = null, fluxo = null, nó = null, timer = null, lendo = false;

  function pcm16(amostras, taxa) {
    const fator = taxa / TAXA_ENVIO;   // reduzir a taxa pela média simples
    const saida = new Int16Array(Math.floor(amostras.length / fator));
    for (let i = 0; i < saida.length; i++) {
      let soma = 0, n = 0;
      for (let j = Math.floor(i * fator); j < Math.floor((i + 1) * fator) && j < amostras.length; j++) {
        soma += amostras[j]; n++;
      }
      const v = Math.max(-1, Math.min(1, n ? soma / n : 0));
      saida[i] = v < 0 ? v * 0x8000 : v * 0x7FFF;
    }
    return new Uint8Array(saida.buffer);
  }

  function b64(bytes) {
    let s = "";
    for (let i = 0; i < bytes.length; i += 0x8000) {
      s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
    }
    return btoa(s);
  }

  function deB64(texto) {
    const cru = atob(texto), bytes = new Uint8Array(cru.length);
    for (let i = 0; i < cru.length; i++) { bytes[i] = cru.charCodeAt(i); }
    return bytes;
  }

  let proximo = 0;
  function tocar(bytes) {
    if (!contexto || bytes.length < 2) { return; }
    const amostras = Math.floor(bytes.length / 2);
    const visao = new DataView(bytes.buffer, bytes.byteOffset, amostras * 2);
    const buffer = contexto.createBuffer(1, amostras, TAXA_FALA);
    const canal = buffer.getChannelData(0);
    for (let i = 0; i < amostras; i++) { canal[i] = visao.getInt16(i * 2, true) / 0x8000; }
    const fonte = contexto.createBufferSource();
    fonte.buffer = buffer;
    fonte.connect(contexto.destination);
    // Fila: cada pedaco comeca onde o anterior terminou (sem atropelar).
    const agora = contexto.currentTime;
    if (proximo < agora) { proximo = agora + 0.05; }
    fonte.start(proximo);
    proximo += buffer.duration;
  }

  async function iniciar() {
    contexto = new (window.AudioContext || window.webkitAudioContext)();
    await contexto.resume();
    fluxo = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true,
      noiseSuppression: true, autoGainControl: true } });
    await Atenas.enviar("/api/voz/live/iniciar", {});
    const fonte = contexto.createMediaStreamSource(fluxo);
    nó = contexto.createScriptProcessor ? contexto.createScriptProcessor(4096, 1, 1) : null;
    if (nó) {
      nó.onaudioprocess = async (evento) => {
        if (!ligado || lendo) { return; }
        if (proximo > contexto.currentTime + 0.05) { return; }
        const dados = pcm16(evento.inputBuffer.getChannelData(0), contexto.sampleRate);
        if (dados.length < 2) { return; }
        lendo = true;
        try {
          await Atenas.enviar("/api/voz/live/audio", { audio: b64(dados) });
        } catch (e) { /* pedaço perdido não derruba a ligação */ }
        lendo = false;
      };
      fonte.connect(nó);
      nó.connect(contexto.destination);
    }
    timer = setInterval(async () => {
      try {
        const dados = await Atenas.pedir("/api/voz/live/estado");
        if (dados.audio) { tocar(deB64(dados.audio)); }
        if (dados.erro) { Atenas.status(document.getElementById("status"), dados.erro, "erro"); encerrar(); }
      } catch (e) { /* próxima volta tenta de novo */ }
    }, 300);
  }

  async function encerrar() {
    ligado = false;
    clearInterval(timer);
    if (nó) { try { nó.disconnect(); } catch (e) {} nó = null; }
    if (fluxo) { fluxo.getTracks().forEach((t) => t.stop()); fluxo = null; }
    if (contexto) { try { await contexto.close(); } catch (e) {} contexto = null; }
    botao.classList.remove("on");
    try { await Atenas.enviar("/api/voz/live/parar", {}); } catch (e) {}
  }

  botao.addEventListener("click", async () => {
    const status = document.getElementById("status");
    if (ligado) { await encerrar(); Atenas.status(status, "Modo live encerrado", "ok"); return; }
    try {
      ligado = true;
      botao.classList.add("on");
      await iniciar();
      Atenas.status(status, "Modo live ligado", "ok");
    } catch (erro) {
      await encerrar();
      Atenas.status(status, erro.message || "falha no modo live", "erro");
    }
  });
})();
