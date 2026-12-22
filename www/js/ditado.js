"use strict";

// Ditado em tempo real: o texto aparece na caixa enquanto a pessoa fala.
(function () {
  const botao = document.getElementById("ditar");
  const campo = document.getElementById("mensagem");
  const live = document.getElementById("live");
  if (!botao || !campo) { return; }
  const TAXA = 16000, DURACAO_MAXIMA = 9 * 60000;
  let atual = null;  // uma gravação por vez

  function avisar(texto, tipo) {
    Atenas.status(document.getElementById("status"), texto, tipo);
  }

  // reduz para 16 kHz (média simples) e devolve PCM de 16 bits em base64
  function pcm(amostras, taxa) {
    const fator = taxa / TAXA;
    const saida = new Int16Array(Math.floor(amostras.length / fator));
    for (let i = 0; i < saida.length; i++) {
      let soma = 0, n = 0;
      for (let j = Math.floor(i * fator); j < Math.floor((i + 1) * fator); j++) { soma += amostras[j]; n++; }
      const v = Math.max(-1, Math.min(1, n ? soma / n : 0));
      saida[i] = v < 0 ? v * 0x8000 : v * 0x7FFF;
    }
    return btoa(String.fromCharCode.apply(null, new Uint8Array(saida.buffer)));
  }

  function mostrar(g, texto) {
    campo.value = [g.antes, texto].filter(Boolean).join(" ");
    // redimensiona a caixa sem dar foco, para o teclado não abrir
    campo.dispatchEvent(new Event("input", { bubbles: true }));
    campo.scrollTop = campo.scrollHeight;
  }

  // envia em ordem; o que foi falado antes de a ligação abrir espera na fila
  async function escoar(g) {
    if (g.enviando || !g.pronto) { return; }
    g.enviando = (async () => {
      while (g.fila.length) {
        try { await Atenas.enviar("/api/ditado/audio", { audio: g.fila.shift() }); }
        catch (e) { /* o erro da ligação aparece no estado */ }
      }
      g.enviando = null;
    })();
  }

  function soltarMicrofone(g) {
    clearTimeout(g.prazo);
    clearInterval(g.relogio);
    if (g.no) { g.no.disconnect(); g.no = null; }
    if (g.fluxo) { g.fluxo.getTracks().forEach((t) => t.stop()); }
    if (g.contexto) { g.contexto.close().catch(() => {}); g.contexto = null; }
    botao.classList.remove("on");
  }

  async function parar() {
    const g = atual;
    if (!g || g.parando) { return; }
    g.parando = true;
    soltarMicrofone(g);
    if (!g.pronto) { return; }  // ainda ligando: iniciar() encerra
    botao.classList.add("esperando");
    try {
      escoar(g);
      await g.enviando;
      const dados = await Atenas.enviar("/api/ditado/parar", {});
      if (dados.texto) { mostrar(g, dados.texto); }
      avisar(dados.erro || (dados.texto ? "" : "Não ouvi nenhuma fala"),
        dados.erro || !dados.texto ? "erro" : "ok");
    } catch (erro) {
      avisar(erro.message, "erro");
    }
    botao.classList.remove("esperando");
    atual = null;
  }

  async function iniciar() {
    const g = atual = { antes: campo.value.trim(), fila: [], pronto: false, parando: false };
    botao.classList.add("on");
    avisar("Ligando o ditado…", "ok");
    try {
      g.fluxo = await navigator.mediaDevices.getUserMedia({ audio: {
        noiseSuppression: true, autoGainControl: true } });
      g.contexto = new (window.AudioContext || window.webkitAudioContext)();
      await g.contexto.resume();
      g.no = g.contexto.createScriptProcessor(4096, 1, 1);
      g.no.onaudioprocess = (e) => {
        g.fila.push(pcm(e.inputBuffer.getChannelData(0), e.inputBuffer.sampleRate));
        escoar(g);
      };
      g.contexto.createMediaStreamSource(g.fluxo).connect(g.no);
      g.no.connect(g.contexto.destination);
      await Atenas.enviar("/api/ditado/iniciar", {});
      g.pronto = true;
      if (g.parando) { g.parando = false; await parar(); return; }
      avisar("Pode falar", "ok");
      escoar(g);
      g.prazo = setTimeout(parar, DURACAO_MAXIMA);
      g.relogio = setInterval(async () => {
        try {
          const dados = await Atenas.pedir("/api/ditado/estado");
          if (g.parando) { return; }
          if (dados.texto) { mostrar(g, dados.texto); }
          if (dados.erro) { await parar(); avisar(dados.erro, "erro"); }
        } catch (e) { /* próxima volta tenta de novo */ }
      }, 250);
    } catch (erro) {
      soltarMicrofone(g);
      atual = null;
      avisar(erro.message, "erro");
    }
  }

  botao.addEventListener("click", () => {
    if (atual) { parar(); return; }
    if (live && live.classList.contains("on")) {
      avisar("Desligue o modo live para ditar", "erro");
      return;
    }
    iniciar();
  });

  if (live) { live.addEventListener("click", () => { if (atual) { parar(); } }, true); }
})();
