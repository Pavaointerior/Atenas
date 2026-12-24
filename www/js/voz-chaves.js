"use strict";

// Tela de Voz: lista das chaves guardadas, com a que está em uso e o apagar.
(function () {
  const caixa = document.getElementById("vChaves");

  function desenhar(chaves) {
    caixa.textContent = "";
    (chaves || []).forEach((item, numero) => {
      const linha = document.createElement("div");
      linha.className = "cfg-acoes";
      const nome = document.createElement("span");
      nome.textContent = (numero + 1) + ". " + item.chave + (item.ativa ? " (em uso)" : "");
      const botao = document.createElement("button");
      botao.type = "button";
      botao.textContent = "Apagar";
      botao.addEventListener("click", async () => {
        if (!confirm("Apagar a chave " + item.chave + "?")) { return; }
        botao.disabled = true;
        try { desenhar((await Atenas.enviar("/api/voz/chave/apagar", { numero })).voz.chaves); }
        catch (erro) { botao.disabled = false; nome.textContent = erro.message; }
      });
      linha.append(nome, botao);
      caixa.appendChild(linha);
    });
  }

  document.addEventListener("atenas:voz-carregada", (e) => { if (e.detail) { desenhar(e.detail.chaves); } });
  document.addEventListener("atenas:voz-salva", (e) => desenhar(e.detail.chaves));
})();
