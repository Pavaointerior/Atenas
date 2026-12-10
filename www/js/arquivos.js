"use strict";

// Painel reutilizado por Workspace, Backend e Frontend: lista à esquerda,
// editor à direita, Salvar com backup no servidor.
const AtenasPainel = (() => {
  function criar({ dirInicial = "", aoAbrir = null } = {}) {
    const estado = { dir: "", caminho: null };
    const el = {
      lista: document.getElementById("lista"),
      nome: document.getElementById("nome"),
      texto: document.getElementById("texto"),
      salvar: document.getElementById("salvar"),
      status: document.getElementById("status"),
    };

    async function carregarPasta(dir) {
      try {
        const dados = await Atenas.listar(el.lista, dir, carregarPasta, abrir, estado.caminho);
        estado.dir = dados.dir;
        document.getElementById("dir").textContent = "/" + dados.dir;
      } catch (erro) {
        Atenas.status(el.status, "erro: " + erro.message, "erro");
      }
    }

    async function abrir(caminho) {
      try {
        const dados = await Atenas.pedir("/api/arquivo?caminho=" + encodeURIComponent(caminho));
        estado.caminho = dados.caminho;
        el.nome.textContent = dados.caminho;
        el.texto.value = dados.conteudo;
        el.texto.disabled = false;
        el.salvar.disabled = false;
        if (aoAbrir) { aoAbrir(dados); }
        Atenas.status(el.status, Atenas.bytes(dados.tamanho), "ok");
        carregarPasta(estado.dir);
      } catch (erro) {
        Atenas.status(el.status, "erro: " + erro.message, "erro");
      }
    }

    async function salvar() {
      if (!estado.caminho) { return; }
      try {
        const dados = await Atenas.enviar("/api/arquivo", {
          caminho: estado.caminho, conteudo: el.texto.value,
        });
        Atenas.status(el.status, "salvo (" + Atenas.bytes(dados.tamanho) + ")", "ok");
      } catch (erro) {
        Atenas.status(el.status, "erro ao salvar: " + erro.message, "erro");
      }
    }

    el.salvar.addEventListener("click", salvar);
    el.texto.addEventListener("keydown", (evento) => {
      if ((evento.ctrlKey || evento.metaKey) && evento.key === "s") {
        evento.preventDefault();
        salvar();
      }
    });
    carregarPasta(dirInicial);
    return { estado, carregarPasta, abrir, salvar, elementos: el };
  }
  return { criar };
})();
