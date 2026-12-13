"use strict";

// Faixa de uso embaixo da caixa: turnos, etapas, tokens e contexto.
// Os números são os que o provedor informou ao job — quando ele não informa,
// aparece "–" em vez de zero inventado.
const AtenasUso = (() => {
  const raiz = document.getElementById("uso");
  const CHAVES = ["turnos", "etapas", "entrada", "saida", "cache", "contexto"];
  const NOMES = {
    turnos: "Turnos desta conversa",
    etapas: "Etapas do agente nesta conversa",
    entrada: "Tokens de entrada",
    saida: "Tokens de saída",
    cache: "Tokens lidos do cache",
    contexto: "Contexto usado pelo modelo",
  };
  const VALORES = {};
  for (const chave of CHAVES) {
    VALORES[chave] = raiz ? raiz.querySelector('[data-uso="' + chave + '"] b') : null;
  }

  function numero(valor) {
    const achado = Number(valor);
    return isFinite(achado) && achado > 0 ? Math.floor(achado) : 0;
  }

  function curto(valor) {
    if (valor >= 1000000) {
      return (valor / 1000000).toFixed(1).replace(".", ",").replace(",0", "") + "M";
    }
    if (valor >= 1000) {
      return (valor / 1000).toFixed(1).replace(".", ",").replace(",0", "") + "k";
    }
    return String(valor);
  }

  function pintar(chave, valor, dica) {
    const alvo = VALORES[chave];
    if (alvo) { alvo.textContent = valor; }
    const item = raiz ? raiz.querySelector('[data-uso="' + chave + '"]') : null;
    if (item) { item.title = dica || NOMES[chave]; }
  }

  function contagem(mensagens) {
    let turnos = 0;
    let etapas = 0;
    for (const mensagem of mensagens || []) {
      if (mensagem.role === "user") { turnos += 1; }
      if (mensagem.role === "passo") { etapas += 1; }
      if (mensagem.role === "assistant") {
        etapas += (mensagem.tool_calls || []).length;
      }
    }
    pintar("turnos", String(turnos),
      turnos + (turnos === 1 ? " turno" : " turnos") + " nesta conversa");
    pintar("etapas", String(etapas),
      etapas + (etapas === 1 ? " etapa" : " etapas") + " do agente nesta conversa");
  }

  function job(dados) {
    if (!dados) { return; }
    const entrada = numero(dados.entrada);
    const saida = numero(dados.saida);
    const acerto = numero(dados.cache_hit);
    const janela = numero(dados.janela);
    const ultimo = numero(dados.ultimo_prompt);

    if (dados.uso_ok) {
      pintar("entrada", curto(entrada), entrada + " tokens de entrada neste turno");
      pintar("saida", curto(saida), saida + " tokens de saída neste turno");
    } else {
      pintar("entrada", "–", "Tokens de entrada: o provedor não informou");
      pintar("saida", "–", "Tokens de saída: o provedor não informou");
    }

    if (acerto > 0) {
      pintar("cache", curto(acerto), acerto + " tokens lidos do cache");
    } else {
      pintar("cache", "–", "Cache: o provedor não informou");
    }

    if (janela > 0 && ultimo > 0) {
      const parte = Math.min(1, ultimo / janela);
      pintar("contexto", Math.round(parte * 100) + "%",
        ultimo + " de " + janela + " tokens de contexto");
    } else {
      pintar("contexto", "–", "Contexto: ainda sem dados");
    }
  }

  function limpar() {
    contagem([]);
    for (const chave of ["entrada", "saida", "cache", "contexto"]) {
      pintar(chave, "–");
    }
  }

  function chaveDe(sessao) {
    return "atenas_job_" + sessao;
  }

  function guardar(sessao, jid) {
    try { localStorage.setItem(chaveDe(sessao), String(jid)); } catch (erro) { /* sem storage */ }
  }

  function restaurar(sessao) {
    let jid = "";
    try { jid = localStorage.getItem(chaveDe(sessao)) || ""; } catch (erro) { jid = ""; }
    if (!jid) { return; }
    Atenas.pedir("/api/job?id=" + encodeURIComponent(jid))
      .then((dados) => job(dados))
      .catch(() => { /* job vencido: a faixa fica em "–" */ });
  }

  limpar();
  return { limpar, contagem, job, guardar, restaurar };
})();