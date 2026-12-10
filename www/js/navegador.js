"use strict";

const status = document.getElementById("status");
const quadro = document.getElementById("quadro");

document.getElementById("abrirInterno").addEventListener("click", () => {
  const caminho = (document.getElementById("interno").value || "/").trim();
  quadro.src = caminho.startsWith("/") ? caminho : "/" + caminho;
  Atenas.status(status, "abrindo " + quadro.src, "ok");
});

document.getElementById("abrirExterno").addEventListener("click", async () => {
  const url = (document.getElementById("externo").value || "").trim();
  if (!url) { Atenas.status(status, "informe a url", "erro"); return; }
  try {
    await Atenas.enviar("/api/navegar", { url });
    Atenas.status(status, "pedido enviado à WebView do app", "ok");
  } catch (erro) {
    Atenas.status(status, erro.message, "erro");
  }
});

quadro.addEventListener("load", () => Atenas.status(status, "carregado", "ok"));
