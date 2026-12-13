"use strict";

// Uma porta só para HTTP: o cookie HttpOnly já foi posto pelo servidor quando
// a WebView abriu /?t=..., então nada aqui carrega token na mão.
const Atenas = (() => {
  async function pedir(caminho, opcoes = {}) {
    const resposta = await fetch(caminho, Object.assign({ credentials: "same-origin" }, opcoes));
    const tipo = resposta.headers.get("Content-Type") || "";
    if (!resposta.ok) {
      const erro = new Error("HTTP " + resposta.status);
      erro.status = resposta.status;
      if (tipo.includes("json")) {
        try {
          const dados = await resposta.json();
          erro.dados = dados;
          if (dados.erro) { erro.message = dados.erro; }
        } catch (e) { /* corpo sem JSON: fica a mensagem do status */ }
      }
      throw erro;
    }
    return tipo.includes("json") ? resposta.json() : resposta;
  }

  function enviar(caminho, corpo) {
    return pedir(caminho, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(corpo || {}),
    });
  }

  function status(elemento, texto, tipo) {
    elemento.textContent = texto || "";
    elemento.className = "status" + (tipo ? " " + tipo : "");
    if (texto) {
      clearTimeout(elemento._t);
      elemento._t = setTimeout(() => { elemento.textContent = ""; elemento.className = "status"; }, 6000);
    }
  }

  function bytes(tamanho) {
    if (!tamanho) { return "0 B"; }
    if (tamanho < 1024) { return tamanho + " B"; }
    if (tamanho < 1024 * 1024) { return (tamanho / 1024).toFixed(1) + " KB"; }
    return (tamanho / (1024 * 1024)).toFixed(1) + " MB";
  }

  async function listar(elementoLista, dir, aoAbrirPasta, aoAbrirArquivo, nomeAtivo) {
    const dados = await pedir("/api/arquivos?dir=" + encodeURIComponent(dir));
    elementoLista.textContent = "";
    const acima = document.createElement("button");
    acima.className = "item pasta";
    acima.textContent = "↑ ..";
    acima.addEventListener("click", () => aoAbrirPasta(dados.dir.split("/").filter(Boolean).slice(0, -1).join("/")));
    if (dados.dir) { elementoLista.appendChild(acima); }
    for (const entrada of dados.itens) {
      const botao = document.createElement("button");
      botao.className = "item" + (entrada.pasta ? " pasta" : "") + (entrada.caminho === nomeAtivo ? " ativo" : "");
      botao.textContent = entrada.pasta ? entrada.nome + "/" : entrada.nome;
      botao.title = entrada.pasta ? entrada.caminho : entrada.caminho + " · " + bytes(entrada.tamanho);
      botao.addEventListener("click", () => {
        if (entrada.pasta) { aoAbrirPasta(entrada.caminho); } else { aoAbrirArquivo(entrada.caminho); }
      });
      elementoLista.appendChild(botao);
    }
    return dados;
  }

  return { pedir, enviar, status, bytes, listar };
})();
