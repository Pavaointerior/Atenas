"use strict";

// Faixa de uso embaixo da caixa. A fonte é a sessão gravada no servidor: cada
// chamada ao modelo guarda o seu uso, então os números valem para a conversa
// inteira e continuam certos ao reabrir. Tocar num item mostra o que ele é.
const AtenasUso = (() => {
  const raiz = document.getElementById("uso");
  const CHAVES = ["turnos", "etapas", "entrada", "saida", "total", "cache", "acerto", "contexto"];
  const frases = {};
  let marca = "";
  let pedido = 0;
  let balao = null;
  let relogio = 0;

  function item(chave) {
    return raiz ? raiz.querySelector('[data-uso="' + chave + '"]') : null;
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

  function inteiro(valor) {
    return valor.toLocaleString("pt-BR");
  }

  function plural(n, um, varios) {
    return inteiro(n) + " " + (n === 1 ? um : varios);
  }

  function pintar(chave, valor, frase) {
    const alvo = item(chave);
    if (!alvo) { return; }
    const texto = alvo.querySelector("b");
    if (texto) { texto.textContent = valor; }
    frases[chave] = frase;
    alvo.setAttribute("aria-label", frase);
  }

  function somar(mensagens) {
    const s = { turnos: 0, passosTurno: 0, passos: 0, entrada: 0, saida: 0,
                cache: 0, medidas: 0, ultimo: 0, janela: 0 };
    for (const m of mensagens || []) {
      if (m.role === "user") { s.turnos += 1; s.passosTurno = 0; }
      if (m.role !== "assistant") { continue; }
      // um passo é uma resposta que pede ferramentas, com quantas chamadas for
      if ((m.tool_calls || []).length) { s.passos += 1; s.passosTurno += 1; }
      const u = m.uso || {};
      const entrada = numero(u.prompt_tokens) || numero(u.input_tokens);
      const saida = numero(u.completion_tokens) || numero(u.output_tokens);
      if (!entrada && !saida) { continue; }
      const detalhe = u.prompt_tokens_details || {};
      const cache = numero(detalhe.cached_tokens) || numero(u.prompt_cache_hit_tokens)
        || numero(u.cache_read_input_tokens);
      s.medidas += 1;
      s.entrada += entrada;
      s.saida += saida;
      s.cache += Math.min(cache, entrada);
      s.ultimo = entrada;
      s.janela = numero(m.janela);
    }
    return s;
  }

  function anel(parte) {
    const arco = raiz ? raiz.querySelector(".uso-arco") : null;
    if (arco) { arco.style.strokeDasharray = (parte * 100) + " 100"; }
  }

  function mostrar(mensagens) {
    const s = somar(mensagens);
    pintar("turnos", String(s.turnos),
      plural(s.turnos, "turno", "turnos") + " nesta sessão");
    pintar("etapas", String(s.passosTurno),
      plural(s.passosTurno, "passo", "passos") + " neste turno (" + inteiro(s.passos) + " na sessão)");

    const tem = s.medidas > 0;
    const sem = "ainda sem dados do provedor";
    pintar("entrada", tem ? curto(s.entrada) : "–",
      tem ? inteiro(s.entrada) + " tokens de entrada nesta sessão" : "Entrada: " + sem);
    pintar("saida", tem ? curto(s.saida) : "–",
      tem ? inteiro(s.saida) + " tokens de saída nesta sessão" : "Saída: " + sem);
    pintar("total", tem ? curto(s.entrada + s.saida) : "–",
      tem ? inteiro(s.entrada + s.saida) + " tokens no total nesta sessão" : "Total: " + sem);
    pintar("cache", tem ? curto(s.cache) : "–",
      tem ? inteiro(s.cache) + " tokens lidos do cache nesta sessão" : "Cache: " + sem);

    const acerto = s.entrada ? Math.round(100 * s.cache / s.entrada) : 0;
    pintar("acerto", tem ? acerto + "%" : "–",
      tem ? acerto + "% de cache nesta sessão" : "Porcentagem de cache: " + sem);

    const parte = s.janela && s.ultimo ? Math.min(1, s.ultimo / s.janela) : 0;
    anel(parte);
    pintar("contexto", parte ? Math.round(parte * 100) + "%" : "–",
      parte ? "Contexto: " + inteiro(s.ultimo) + " de " + inteiro(s.janela) + " tokens"
        : "Contexto: sem dados (confira o tamanho do contexto no provedor)");
  }

  function sessaoAtual() {
    return typeof AtenasChat === "undefined" ? "" : AtenasChat.sessao();
  }

  // Só relê a sessão quando algo mudou.
  function reler(nova) {
    const sessao = sessaoAtual();
    const chave = sessao + "|" + nova;
    if (!sessao || chave === marca) { return; }
    marca = chave;
    const meu = ++pedido;
    Atenas.pedir("/api/sessao?id=" + encodeURIComponent(sessao))
      .then((dados) => { if (meu === pedido) { mostrar(dados.mensagens); } })
      .catch(() => { marca = ""; });
  }

  let tamanho = 0;

  function contagem(mensagens) {
    tamanho = (mensagens || []).length;
    reler(tamanho);
  }

  function job(dados) {
    if (dados) { reler(tamanho + "|" + dados.id + "|" + dados.estado); }
  }

  function limpar() {
    marca = "";
    pedido += 1;
    tamanho = 0;
    mostrar([]);
  }

  function explicar(alvo) {
    if (!balao) {
      balao = document.createElement("div");
      balao.className = "uso-balao";
      balao.setAttribute("role", "status");
      document.body.appendChild(balao);
    }
    clearTimeout(relogio);
    balao.textContent = frases[alvo.dataset.uso] || "";
    balao.hidden = false;
    const r = alvo.getBoundingClientRect();
    const meia = balao.offsetWidth / 2;
    const x = Math.max(meia + 8, Math.min(window.innerWidth - meia - 8, r.left + r.width / 2));
    balao.style.left = x + "px";
    balao.style.top = (r.top - balao.offsetHeight - 6) + "px";
    relogio = setTimeout(() => { balao.hidden = true; }, 3000);
  }

  for (const chave of CHAVES) {
    const alvo = item(chave);
    if (alvo) { alvo.addEventListener("click", () => explicar(alvo)); }
  }

  // o uso vem da sessão: não há mais o que guardar por tarefa
  function guardar() {}
  function restaurar() {}

  limpar();
  return { limpar, contagem, job, guardar, restaurar };
})();
