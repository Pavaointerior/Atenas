"use strict";

// Sessões no painel esquerdo: "Sem projeto", mover de projeto e apagar várias.
const AtenasPainelSessoes = (() => {
  const marcadas = new Set();
  let selecionando = false, onde = "";

  function botao(rotulo, classe, ao) {
    const item = document.createElement("button");
    item.type = "button";
    item.className = classe || "pe-novo";
    item.textContent = rotulo;
    item.addEventListener("click", (evento) => { evento.stopPropagation(); ao(item); });
    return item;
  }

  function sair() { selecionando = false; marcadas.clear(); }

  async function mover(ancora, sessao, ctx) {
    if (ctx.executando.has(sessao.id)) {
      ctx.status("esta sessão tem tarefa em andamento: espere terminar", true);
      return;
    }
    const itens = [""].concat(ctx.projetos).map((projeto) => ({
      nome: projeto || "Sem projeto",
      ativo: (sessao.projeto || "") === projeto,
      ao: async () => {
        try {
          await Atenas.enviar("/api/sessao", { id: sessao.id, acao: "dono", projeto });
          document.dispatchEvent(new CustomEvent("atenas:sessao-movida", { detail: { id: sessao.id } }));
          ctx.status("sessão movida para " + (projeto || "Sem projeto"));
          await ctx.carregar();
        } catch (erro) { ctx.status(erro.message, true); }
      },
    }));
    AtenasMenus.abrir(ancora, itens);
  }

  async function apagar(ctx) {
    const ids = [...marcadas].filter((id) => !ctx.executando.has(id));
    if (!ids.length) { ctx.status("marque ao menos uma sessão parada", true); return; }
    if (!await AtenasDialogo.confirmar("Apagar sessões",
        "Apagar " + ids.length + " sessões? Não tem volta.")) { return; }
    const apagadas = [];
    try {
      for (const id of ids) {
        await Atenas.enviar("/api/sessao/apagar", { id });
        apagadas.push(id);
      }
    } catch (erro) { ctx.status(erro.message, true); }
    sair();
    // só avisa o chat depois de apagar todas, para ele não reabrir uma marcada
    for (const id of apagadas) {
      document.dispatchEvent(new CustomEvent("atenas:sessao-apagada", { detail: { id } }));
    }
    await ctx.carregar();
  }

  // Botões que aparecem ao segurar o dedo numa sessão.
  function enfeitar(caixa, acoes, sessao, ctx) {
    if (selecionando) {
      const marcada = marcadas.has(sessao.id);
      caixa.classList.toggle("pe-marcada", marcada);
      caixa.querySelector(".pe-t").textContent =
        (marcada ? "☑ " : "☐ ") + (sessao.titulo || "nova conversa");
      acoes.textContent = "";
      return;
    }
    acoes.prepend(
      botao("Mover", "pe-mini pe-texto", (item) => mover(item, sessao, ctx)),
      botao("Selecionar", "pe-mini pe-texto", () => {
        selecionando = true;
        marcadas.add(sessao.id);
        ctx.pintar();
      }));
  }

  // Barra do modo de seleção; a troca de pasta encerra o modo.
  function barra(corpo, caminho, ctx) {
    const aqui = caminho.agente + "/" + caminho.projeto;
    if (aqui !== onde) { sair(); onde = aqui; }
    if (!selecionando) { return; }
    const linha = document.createElement("div");
    linha.className = "pe-barra";
    linha.append(
      botao("Apagar (" + marcadas.size + ")", "pe-novo", () => apagar(ctx)),
      botao("Cancelar", "pe-novo", () => { sair(); ctx.pintar(); }));
    corpo.append(linha);
  }

  // Em modo de seleção o toque marca em vez de abrir.
  function tocar(evento, ctx) {
    const caixa = selecionando && evento.target.closest(".pe-sessao");
    if (!caixa) { return false; }
    const id = caixa.dataset.sessao;
    if (!marcadas.delete(id)) { marcadas.add(id); }
    ctx.pintar();
    return true;
  }

  return { enfeitar, barra, tocar };
})();
