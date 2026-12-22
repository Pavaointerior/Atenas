"use strict";

// Ditado: toca para gravar, toca de novo para parar; o texto cai na caixa.
(function () {
  const botao = document.getElementById("ditar");
  const campo = document.getElementById("mensagem");
  const live = document.getElementById("live");
  if (!botao || !campo) { return; }
  const DURACAO_MAXIMA = 180000;
  let gravador = null, fluxo = null, prazo = null, ocupado = false, descartar = false;

  function avisar(texto, tipo) {
    Atenas.status(document.getElementById("status"), texto, tipo);
  }

  function soltarMicrofone() {
    clearTimeout(prazo);
    if (fluxo) { fluxo.getTracks().forEach((t) => t.stop()); fluxo = null; }
    gravador = null;
    botao.classList.remove("on");
  }

  function emBase64(blob) {
    return new Promise((pronto, falhou) => {
      const leitor = new FileReader();
      leitor.onload = () => pronto(String(leitor.result).split(",")[1] || "");
      leitor.onerror = () => falhou(new Error("não consegui ler o áudio"));
      leitor.readAsDataURL(blob);
    });
  }

  async function transcrever(blob) {
    ocupado = true;
    botao.classList.add("esperando");
    avisar("Transcrevendo…", "ok");
    try {
      const dados = await Atenas.enviar("/api/ditado",
        { audio: await emBase64(blob), tipo: blob.type });
      if (dados.texto) {
        const antes = campo.value.trim();
        campo.value = antes ? antes + " " + dados.texto : dados.texto;
        // avisa a caixa para se redimensionar; não dá foco, para o teclado não abrir
        campo.dispatchEvent(new Event("input", { bubbles: true }));
        avisar("", "ok");
      } else {
        avisar("Não ouvi nenhuma fala", "erro");
      }
    } catch (erro) {
      avisar(erro.message, "erro");
    }
    ocupado = false;
    botao.classList.remove("esperando");
  }

  async function gravar() {
    ocupado = true;
    try {
      fluxo = await navigator.mediaDevices.getUserMedia({ audio: true });
      const pedacos = [];
      gravador = new MediaRecorder(fluxo, { audioBitsPerSecond: 32000 });
      gravador.ondataavailable = (e) => { if (e.data.size) { pedacos.push(e.data); } };
      gravador.onstop = () => {
        const tipo = gravador.mimeType || (pedacos[0] && pedacos[0].type) || "audio/webm";
        soltarMicrofone();
        if (!descartar) { transcrever(new Blob(pedacos, { type: tipo })); }
      };
      descartar = false;
      gravador.start();
      botao.classList.add("on");
      prazo = setTimeout(parar, DURACAO_MAXIMA);
      avisar("Gravando… toque de novo para parar", "ok");
    } catch (erro) {
      soltarMicrofone();
      avisar("Microfone: " + erro.message, "erro");
    }
    ocupado = false;
  }

  function parar() {
    if (gravador && gravador.state !== "inactive") { gravador.stop(); }
  }

  botao.addEventListener("click", () => {
    if (ocupado) { return; }
    if (gravador) { parar(); return; }
    if (live && live.classList.contains("on")) {
      avisar("Desligue o modo live para ditar", "erro");
      return;
    }
    gravar();
  });

  // ligar o live no meio de uma gravação descarta o que estava sendo gravado
  if (live) {
    live.addEventListener("click", () => { if (gravador) { descartar = true; parar(); } }, true);
  }
})();
