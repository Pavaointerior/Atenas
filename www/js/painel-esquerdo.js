"use strict";

// Painel esquerdo do chat: quatro níveis em cartões, no espírito do UruChat —
// Agentes → agente → projeto → sessões.
//
// O painel não alcança o chat por variável global: avisa por evento e o chat
// escuta. Do painel para o chat:
//     atenas:abrir-sessao    {id}
//     atenas:nova-sessao     {agente, projeto}
//     atenas:trocar-agente   {agente}
//     atenas:sessao-apagada  {id}
// Do chat para o painel:  atenas:painel-recarregar
//
// O caminho (nível, agente e projeto) fica no localStorage, então o painel
// reabre onde estava. O desenho é feito com DOM, sem innerHTML: nada do
// servidor vira marcação.
const AtenasPainelEsquerdo = (() => {
  const CHAVE = "atenas.painel-esquerdo";
  const CORES = ["#b8560f", "#2b6aa8", "#8f6c00", "#25714a", "#7a49a8", "#5c5c66"];
  const ESPERA_TOQUE = 500;
  const TOLERANCIA = 8;

  const executando = new Set();
  let raiz = null;
  let corpo = null;
  let topo = null;
  let trilha = null;
  let botaoVoltar = null;
  let botaoNovoAgente = null;
  let botaoNovaSessao = null;
  let caminho = { nivel: 0, agente: "", projeto: "" };
  let dados = { agentes: [], sessoes: [] };
  let ativa = "";
  let espera = null;
  let partida = null;
  let ignorarClique = false;

  /* ---------------- utilidades ---------------- */

  function el(tag, classe, texto) {
    const novo = document.createElement(tag);
    if (classe) { novo.className = classe; }
    if (texto !== undefined) { novo.textContent = texto; }
    return novo;
  }

  function rgba(hex, alfa) {
    const valor = parseInt(hex.slice(1), 16);
    return "rgba(" + (valor >> 16 & 255) + "," + (valor >> 8 & 255) + "," + (valor & 255) + "," + alfa + ")";
  }

  function corDe(indice) {
    const cor = CORES[indice % CORES.length];
    return { c: cor, cb: rgba(cor, .16), cd: rgba(cor, .38) };
  }

  function inicial(texto) {
    return String(texto || "?").trim().charAt(0).toUpperCase() || "?";
  }

  function dataCurta(segundos) {
    // O servidor grava em segundos; o Date do navegador espera milissegundos.
    const quando = new Date((Number(segundos) || 0) * 1000);
    const hoje = new Date();
    const dia = (data) => data.getFullYear() * 10000 + data.getMonth() * 100 + data.getDate();
    if (dia(quando) === dia(hoje)) { return "hoje"; }
    const ontem = new Date(hoje.getFullYear(), hoje.getMonth(), hoje.getDate() - 1);
    if (dia(quando) === dia(ontem)) { return "ontem"; }
    return ("0" + quando.getDate()).slice(-2) + "/" + ("0" + (quando.getMonth() + 1)).slice(-2);
  }

  function avisar(nome, detalhe) {
    document.dispatchEvent(new CustomEvent(nome, { detail: detalhe || {} }));
  }

  function status(mensagem, erro) {
    if (window.Atenas && Atenas.status) {
      Atenas.status(document.getElementById("status"), mensagem, erro ? "erro" : "ok");
    }
  }

  /* ---------------- dados ---------------- */

  function sessoesDe(agente, projeto) {
    return dados.sessoes.filter((sessao) => {
      if ((sessao.agente || "") !== (agente || "")) { return false; }
      return projeto === undefined || (sessao.projeto || "") === projeto;
    });
  }

  function semDono() {
    return dados.sessoes.filter((sessao) => !sessao.agente);
  }

  function projetosSemDono() {
    const vistos = [];
    for (const sessao of semDono()) {
      if (sessao.projeto && !vistos.includes(sessao.projeto)) { vistos.push(sessao.projeto); }
    }
    return vistos;
  }

  function projetosDoAgente(agente) {
    if (!agente) { return []; }
    const registro = dados.agentes.find((item) => item.id === agente.id);
    const nomes = (registro && registro.projetos ? registro.projetos : []).slice();
    for (const sessao of sessoesDe(agente.id)) {
      if (sessao.projeto && !nomes.includes(sessao.projeto)) { nomes.push(sessao.projeto); }
    }
    return nomes;
  }

  function agenteAtual() {
    if (!caminho.agente) {
      return { id: "", nome: "Sem agente", modo: "", projetos: projetosSemDono() };
    }
    return dados.agentes.find((item) => item.id === caminho.agente)
      || { id: caminho.agente, nome: caminho.agente, modo: "", projetos: [] };
  }

  function acharSessao(id) {
    return dados.sessoes.find((item) => item.id === id) || null;
  }

  function lerCaminho() {
    try {
      const salvo = JSON.parse(localStorage.getItem(CHAVE) || "{}");
      caminho = {
        nivel: Number(salvo.nivel) || 0,
        agente: String(salvo.agente || ""),
        projeto: String(salvo.projeto || ""),
      };
      if (caminho.nivel < 0 || caminho.nivel > 3) { caminho.nivel = 0; }
    } catch (erro) {
      caminho = { nivel: 0, agente: "", projeto: "" };
    }
  }

  function gravarCaminho() {
    try { localStorage.setItem(CHAVE, JSON.stringify(caminho)); } catch (erro) { return; }
  }

  // O painel ficou sem falar com o servidor: em vez de um vazio mudo, avisa e
  // deixa o dedo pedir de novo. Acontece quando o servidor reinicia com a
  // página aberta.
  function desenharSemServidor(erro) {
    if (!corpo) { return; }
    corpo.textContent = "";
    const aviso = el("div", "pe-vazio", "não consegui falar com o servidor: " + erro.message);
    const tentar = el("button", "pe-novo pe-tentar", "Tentar de novo");
    tentar.type = "button";
    tentar.dataset.acao = "recarregar-painel";
    corpo.append(aviso, tentar);
  }

  async function carregar() {
    try {
      const [agentes, sessoes] = await Promise.all([
        Atenas.pedir("/api/agentes"),
        Atenas.pedir("/api/sessoes"),
      ]);
      dados.agentes = agentes.agentes || [];
      dados.sessoes = sessoes.sessoes || [];
      if (caminho.agente && !dados.agentes.some((item) => item.id === caminho.agente)) {
        caminho = { nivel: 1, agente: "", projeto: "" };
      }
      pintar();
    } catch (erro) {
      status(erro.message, true);
      desenharSemServidor(erro);
    }
  }

  /* ---------------- desenho ---------------- */

  function cartao(classe) {
    return el("div", "pe-cartao " + classe);
  }

  function botaoMini(icone, titulo, acao) {
    const botao = el("button", "pe-mini");
    botao.type = "button";
    botao.dataset.acao = acao;
    botao.title = titulo;
    botao.setAttribute("aria-label", titulo);
    botao.append(AtenasIcone.criar(icone));
    return botao;
  }

  function alvoDoCartao() {
    const alvo = el("button", "pe-alvo");
    alvo.type = "button";
    return alvo;
  }

  function pilulas(itens) {
    const caixa = el("span", "pe-pilulas");
    for (const item of itens) { caixa.append(el("span", null, item)); }
    return caixa;
  }

  function cartaoGrande() {
    let projetos = projetosSemDono().length;
    for (const agente of dados.agentes) { projetos += projetosDoAgente(agente).length; }
    const sessoes = dados.sessoes.length;

    const caixa = cartao("pe-grande");
    const alvo = alvoDoCartao();
    alvo.dataset.nav = "raiz";
    const icone = el("span", "pe-icone-grande");
    icone.append(AtenasIcone.criar("agentes"));
    const texto = el("span", "pe-txt");
    texto.append(
      el("span", "pe-grande-tit", "Agentes"),
      el("span", "pe-grande-sub",
         dados.agentes.length + " agentes · " + projetos + " projetos · " + sessoes + " sessões"));
    alvo.append(el("span", "pe-brilho"), icone, texto);
    caixa.append(alvo);
    return caixa;
  }

  function resumo(agente) {
    const ferramentas = (agente.ferramentas || []).length;
    const regras = Object.keys(agente.regras || {}).length;
    return ferramentas + (ferramentas === 1 ? " ferramenta" : " ferramentas")
      + " · " + regras + (regras === 1 ? " regra" : " regras");
  }

  function cartaoAgente(agente, indice, semAgente) {
    const cor = corDe(indice);
    const caixa = cartao(semAgente ? "pe-agente pe-sem-dono" : "pe-agente");
    caixa.style.setProperty("--c", cor.c);
    caixa.style.setProperty("--cb", cor.cb);
    caixa.style.setProperty("--cd", cor.cd);

    const projetos = projetosDoAgente(agente).length;
    const sessoes = sessoesDe(agente.id).length;

    // O cartão inteiro navega (não só o miolo): assim o toque vale na borda.
    caixa.dataset.nav = "ag:" + agente.id;
    const alvo = alvoDoCartao();
    alvo.dataset.nav = caixa.dataset.nav;
    const texto = el("span", "pe-txt");
    texto.append(
      el("span", "pe-nome", agente.nome || "sem nome"),
      el("span", "pe-sub", semAgente ? "Conversas sem agente" : resumo(agente)),
      pilulas([projetos + " projetos", sessoes + " sessões"]));
    alvo.append(el("span", "pe-avatar", semAgente ? "?" : inicial(agente.nome)), texto);

    const chev = el("span", "pe-chev");
    chev.append(AtenasIcone.criar("seta"));
    caixa.append(alvo, botaoMini("mais", "Novo projeto deste agente", "novo-projeto"), chev);
    return caixa;
  }

  function cartaoProjeto(nome, indice) {
    const cor = corDe(indice);
    const caixa = cartao("pe-projeto");
    caixa.dataset.projeto = nome;
    caixa.dataset.nav = "pr:" + nome;
    caixa.style.setProperty("--c", cor.c);
    caixa.style.setProperty("--cb", cor.cb);
    caixa.style.setProperty("--cd", cor.cd);

    const minhas = sessoesDe(caminho.agente, nome);
    const ultima = minhas.length
      ? dataCurta(Math.max.apply(null, minhas.map((sessao) => Number(sessao.atualizada) || 0)))
      : "—";

    const alvo = alvoDoCartao();
    alvo.dataset.nav = caixa.dataset.nav;
    const texto = el("span", "pe-txt");
    texto.append(
      el("span", "pe-nome", nome),
      el("span", "pe-sub", minhas.length + " sessões · última " + ultima));
    alvo.append(el("span", "pe-avatar", inicial(nome)), texto);

    const acoes = el("span", "pe-acoes");
    acoes.append(botaoMini("lapis", "Renomear projeto", "renomear-projeto"),
                 botaoMini("lixeira", "Apagar projeto", "apagar-projeto"));
    const nova = botaoMini("mais", "Nova sessão neste projeto", "nova-sessao");
    const chev = el("span", "pe-chev");
    chev.append(AtenasIcone.criar("seta"));
    caixa.append(alvo, acoes, nova, chev);
    return caixa;
  }

  // O que o painel-sessoes.js precisa do painel.
  function contexto() {
    const agente = agenteAtual();
    return { executando, status, carregar, pintar, projetos: projetosDoAgente(agente) };
  }

  // Conversas do agente que não estão em projeto (ex.: chamadas pela voz).
  function cartaoSemProjeto() {
    const soltas = sessoesDe(caminho.agente, "").length;
    if (!soltas) { return null; }
    const caixa = cartao("pe-projeto");
    caixa.dataset.nav = "pr:";
    const alvo = alvoDoCartao();
    alvo.dataset.nav = "pr:";
    const texto = el("span", "pe-txt");
    texto.append(el("span", "pe-nome", "Sem projeto"), el("span", "pe-sub", soltas + " sessões"));
    alvo.append(el("span", "pe-avatar", "…"), texto);
    const chev = el("span", "pe-chev");
    chev.append(AtenasIcone.criar("seta"));
    caixa.append(alvo, chev);
    return caixa;
  }

  function cartaoSessao(sessao) {
    const caixa = cartao("pe-sessao" + (sessao.id === ativa ? " ativa" : ""));
    caixa.dataset.sessao = sessao.id;

    const alvo = alvoDoCartao();
    alvo.dataset.sessao = sessao.id;
    if (executando.has(sessao.id)) {
      const ponto = el("span", "pe-ponto");
      ponto.title = "Tarefa em andamento";
      alvo.append(ponto);
    }
    alvo.append(el("span", "pe-t", sessao.titulo || "nova conversa"),
               el("span", "pe-d", dataCurta(sessao.atualizada)));

    const acoes = el("span", "pe-acoes");
    acoes.append(botaoMini("lapis", "Renomear sessão", "renomear-sessao"),
                 botaoMini("lixeira", "Apagar sessão", "apagar-sessao"));
    caixa.append(alvo, acoes);
    AtenasPainelSessoes.enfeitar(caixa, acoes, sessao, contexto());
    return caixa;
  }

  function desenharAgentes() {
    corpo.append(el("div", "pe-rotulo",
      dados.agentes.length === 1 ? "1 agente" : dados.agentes.length + " agentes"));
    dados.agentes.forEach((agente, indice) => {
      corpo.append(cartaoAgente(agente, indice, false));
    });
    if (semDono().length) {
      corpo.append(cartaoAgente(
        { id: "", nome: "Sem agente", modo: "", projetos: [] },
        CORES.length - 1, true));
    }
  }

  function desenharProjetos() {
    const agente = agenteAtual();
    const nomes = projetosDoAgente(agente);
    if (!nomes.length) {
      corpo.append(el("div", "pe-vazio", "Nenhum projeto vinculado"));
    } else {
      corpo.append(el("div", "pe-rotulo", "Projetos de " + agente.nome));
      nomes.forEach((nome, indice) => corpo.append(cartaoProjeto(nome, indice)));
    }
    const soltas = cartaoSemProjeto();
    if (soltas) { corpo.append(soltas); }
  }

  function desenharSessoes() {
    const minhas = sessoesDe(caminho.agente, caminho.projeto);
    if (!minhas.length) {
      corpo.append(el("div", "pe-vazio", "Nenhuma sessão aqui"));
      return;
    }
    corpo.append(el("div", "pe-rotulo", (caminho.projeto || "Sem projeto") + " · " + minhas.length + " sessões"));
    AtenasPainelSessoes.barra(corpo, caminho, contexto());
    for (const sessao of minhas) { corpo.append(cartaoSessao(sessao)); }
  }

  function animarEntrada() {
    const cartoes = corpo.querySelectorAll(".pe-cartao");
    cartoes.forEach((caixa, indice) => { caixa.style.animationDelay = (indice * 30) + "ms"; });
  }

  function pintarTopo() {
    const agente = agenteAtual();
    // Sem o topo (nível 0), o respiro de 140px vem do próprio corpo.
    corpo.dataset.nivel = String(caminho.nivel);
    topo.hidden = caminho.nivel === 0;
    botaoVoltar.hidden = caminho.nivel === 0;
    botaoNovoAgente.hidden = caminho.nivel !== 1;
    // "Nova sessão" só dentro de um projeto: no nível 2 quem cria é o + de
    // cada cartão (senão a sessão nasceria sem projeto).
    botaoNovaSessao.hidden = caminho.nivel !== 3;

    if (caminho.nivel === 2) { trilha.textContent = agente.nome; }
    else if (caminho.nivel === 3) { trilha.textContent = agente.nome + " › " + (caminho.projeto || "Sem projeto"); }
    else { trilha.textContent = ""; }
  }

  function pintar() {
    if (!corpo) { return; }
    corpo.textContent = "";
    // O topo vive dentro do corpo: reposto a cada repintura, senão a limpeza
    // acima o apaga (a seta de voltar, a trilha e as ações sumiam).
    corpo.append(topo);
    if (caminho.nivel === 0) {
      corpo.append(cartaoGrande(), el("div", "pe-rotulo", "Toque para abrir"));
    } else if (caminho.nivel === 1) {
      desenharAgentes();
    } else if (caminho.nivel === 2) {
      desenharProjetos();
    } else {
      desenharSessoes();
    }
    pintarTopo();
    animarEntrada();
    gravarCaminho();
  }

  /* ---------------- navegação ---------------- */

  function navegar(valor) {
    if (valor === "raiz") {
      caminho.nivel = 1;
    } else if (valor.indexOf("ag:") === 0) {
      caminho.agente = valor.slice(3);
      caminho.projeto = "";
      caminho.nivel = 2;
      avisar("atenas:trocar-agente", { agente: caminho.agente });
    } else if (valor.indexOf("pr:") === 0) {
      caminho.projeto = valor.slice(3);
      caminho.nivel = 3;
    } else {
      return;
    }
    pintar();
  }

  function voltar() {
    if (caminho.nivel === 3) { caminho.nivel = 2; }
    else if (caminho.nivel === 2) { caminho.nivel = 1; caminho.projeto = ""; }
    else { caminho.nivel = 0; caminho.agente = ""; caminho.projeto = ""; }
    pintar();
  }

  /* ---------------- ações ---------------- */

  async function novoProjeto() {
    const nome = await AtenasDialogo.pedir("Novo projeto", "", "Criar");
    if (!nome) { return; }
    await Atenas.enviar("/api/projetos/criar", { nome: nome });
    await vincularProjeto(nome);
    await carregar();
  }

  async function vincularProjeto(nome) {
    if (!caminho.agente) { return; }
    await Atenas.enviar("/api/agentes/vincular", { id: caminho.agente, projeto: nome });
  }

  async function desvincularProjeto(nome, trocado) {
    if (!caminho.agente) { return; }
    await Atenas.enviar("/api/agentes/desvincular",
      { id: caminho.agente, projeto: nome, para: trocado || "" });
  }

  async function renomearProjeto(nome) {
    const novo = await AtenasDialogo.pedir("Renomear projeto", nome);
    if (!novo || novo === nome) { return; }
    await Atenas.enviar("/api/projetos/renomear", { nome: nome, para: novo });
    await desvincularProjeto(nome, novo);
    if (caminho.projeto === nome) { caminho.projeto = novo; }
    await carregar();
  }

  async function apagarProjeto(nome) {
    const quantas = sessoesDe(caminho.agente, nome).length;
    const aviso = quantas
      ? "Apagar o projeto \"" + nome + "\" e soltar " + quantas + " sessões dele?"
      : "Apagar o projeto \"" + nome + "\" e a pasta dele?";
    if (!await AtenasDialogo.confirmar("Apagar projeto", aviso)) { return; }
    await Atenas.enviar("/api/projetos/apagar", { nome: nome });
    await desvincularProjeto(nome, "");
    if (caminho.projeto === nome) { caminho.projeto = ""; caminho.nivel = 2; }
    await carregar();
  }

  function novaSessao(projeto) {
    avisar("atenas:nova-sessao", { agente: caminho.agente, projeto: projeto || caminho.projeto });
  }

  async function renomearSessao(id) {
    const sessao = acharSessao(id);
    const titulo = await AtenasDialogo.pedir("Renomear sessão", sessao ? sessao.titulo : "");
    if (!titulo) { return; }
    await Atenas.enviar("/api/sessao", { id: id, acao: "renomear", titulo: titulo });
    await carregar();
  }

  async function apagarSessao(id) {
    const sessao = acharSessao(id);
    const titulo = sessao ? (sessao.titulo || "nova conversa") : "esta sessão";
    if (executando.has(id)) {
      status("esta sessão tem tarefa em andamento: espere terminar", true);
      return;
    }
    if (!await AtenasDialogo.confirmar("Apagar sessão", "Apagar \"" + titulo + "\"?")) { return; }
    await Atenas.enviar("/api/sessao/apagar", { id: id });
    avisar("atenas:sessao-apagada", { id: id });
    await carregar();
  }

  async function executarAcao(acao, cartao) {
    const projeto = cartao ? cartao.dataset.projeto : "";
    const sessao = cartao ? cartao.dataset.sessao : "";
    try {
      if (acao === "recarregar-painel") { await carregar(); return; }
      if (acao === "novo-projeto") { await novoProjeto(); return; }
      if (acao === "renomear-projeto") { await renomearProjeto(projeto); return; }
      if (acao === "apagar-projeto") { await apagarProjeto(projeto); return; }
      if (acao === "nova-sessao") { novaSessao(projeto || caminho.projeto); return; }
      if (acao === "renomear-sessao") { await renomearSessao(sessao); return; }
      if (acao === "apagar-sessao") { await apagarSessao(sessao); return; }
    } catch (erro) {
      status(erro.message, true);
    }
  }

  /* ---------------- toque ---------------- */

  const SEGMENTAVEIS = ".pe-sessao, .pe-projeto";

  function limparSegmentos() {
    for (const caixa of corpo.querySelectorAll(".pe-seg")) { caixa.classList.remove("pe-seg"); }
  }

  function cancelarEspera() {
    if (espera) { clearTimeout(espera); espera = null; }
  }

  function aoPressionar(evento) {
    if (evento.target.closest("[data-acao]")) { return; }
    const caixa = evento.target.closest(SEGMENTAVEIS);
    if (!caixa) { return; }
    partida = { x: evento.clientX, y: evento.clientY };
    cancelarEspera();
    espera = setTimeout(() => {
      espera = null;
      limparSegmentos();
      caixa.classList.add("pe-seg");
      ignorarClique = true;
      setTimeout(() => { ignorarClique = false; }, 700);
    }, ESPERA_TOQUE);
  }

  function aoMover(evento) {
    if (!espera || !partida) { return; }
    if (Math.abs(evento.clientX - partida.x) > TOLERANCIA
        || Math.abs(evento.clientY - partida.y) > TOLERANCIA) {
      cancelarEspera();
    }
  }

  function aoClicar(evento) {
    if (ignorarClique) { ignorarClique = false; return; }
    if (AtenasPainelSessoes.tocar(evento, contexto())) { return; }
    const acao = evento.target.closest("[data-acao]");
    if (acao) { executarAcao(acao.dataset.acao, acao.closest(".pe-cartao")); return; }
    const sessao = evento.target.closest("[data-sessao]");
    if (sessao && sessao.dataset.sessao) {
      avisar("atenas:abrir-sessao", { id: sessao.dataset.sessao });
      return;
    }
    const nav = evento.target.closest("[data-nav]");
    if (nav) { navegar(nav.dataset.nav); }
  }

  /* ---------------- topo ---------------- */

  function botaoAcao(rotulo, acao, icone) {
    const botao = el("button", "pe-novo");
    botao.type = "button";
    botao.dataset.acao = acao;
    botao.append(AtenasIcone.criar(icone), el("span", "pe-rot", rotulo));
    return botao;
  }

  function montarTopo() {
    topo = el("div", "pe-topo");
    botaoVoltar = el("button", "pe-voltar");
    botaoVoltar.type = "button";
    botaoVoltar.title = "Voltar um nível";
    botaoVoltar.setAttribute("aria-label", "Voltar um nível");
    botaoVoltar.append(AtenasIcone.criar("seta"));
    botaoVoltar.addEventListener("click", voltar);

    trilha = el("span", "pe-trilha");
    botaoNovoAgente = el("a", "pe-novo");
    botaoNovoAgente.href = "/agentes.html";
    botaoNovoAgente.title = "Cadastrar agente";
    botaoNovoAgente.append(AtenasIcone.criar("agentes"), el("span", "pe-rot", "Novo agente"));
    botaoNovaSessao = botaoAcao("Nova sessão", "nova-sessao", "conversa");

    topo.append(botaoVoltar, trilha, botaoNovoAgente, botaoNovaSessao);
    // O topo (seta de voltar, trilha, Novo agente, Nova sessão) vive dentro do
    // corpo, abaixo do respiro: o painel não tem faixa própria no alto.
    corpo.prepend(topo);
  }

  /* ---------------- API ---------------- */

  function definirAtiva(id) {
    if (ativa === id) { return; }
    ativa = id || "";
    if (caminho.nivel === 3) { pintar(); }
  }

  function definirExecutando(id, ligado) {
    if (!id) { return; }
    const antes = executando.has(id);
    if (ligado) { executando.add(id); } else { executando.delete(id); }
    if (antes !== ligado && caminho.nivel === 3) { pintar(); }
  }

  function iniciar() {
    raiz = document.getElementById("painel-esquerda");
    corpo = document.getElementById("painel-esquerda-corpo");
    if (!raiz || !corpo) { return null; }
    lerCaminho();
    montarTopo();
    // O clique é ouvido no painel inteiro (topo e lista); o toque longo, só
    // na lista, que é onde moram os cartões.
    raiz.addEventListener("click", aoClicar);
    corpo.addEventListener("pointerdown", aoPressionar);
    corpo.addEventListener("pointermove", aoMover);
    for (const tipo of ["pointerup", "pointercancel", "pointerleave"]) {
      corpo.addEventListener(tipo, cancelarEspera);
    }
    corpo.addEventListener("contextmenu", (evento) => evento.preventDefault());
    document.addEventListener("pointerdown", (evento) => {
      if (!evento.target.closest(".pe-seg")) { limparSegmentos(); }
    });
    document.addEventListener("atenas:painel-recarregar", carregar);
    // Voltando para a aba, a lista se repinta: o servidor pode ter subido (ou
    // caído) enquanto a tela estava de lado.
    document.addEventListener("visibilitychange", () => {
      if (!document.hidden) { carregar(); }
    });
    carregar();
  }

  /** Onde o painel está agora — o chat usa para criar a sessão no lugar certo. */
  function caminhoAtual() {
    return { nivel: caminho.nivel, agente: caminho.agente, projeto: caminho.projeto };
  }

  return {
    iniciar: iniciar,
    carregar: carregar,
    pintar: pintar,
    definirAtiva: definirAtiva,
    definirExecutando: definirExecutando,
    caminho: caminhoAtual,
  };
})();

// O painel se monta sozinho dentro do <aside> que o módulo de painéis criou.
AtenasPainelEsquerdo.iniciar();
