"use strict";

// Tela de chat: junta o painel (dono da sessão), a tarefa do servidor e o
// desenho. O servidor guarda a conversa; aqui só se pede, se acompanha e se
// mostra — recarregar a página não perde nada.
const AtenasChat = (() => {
  const conversa = document.getElementById("conversa");
  const campo = document.getElementById("mensagem");
  const botaoEnviar = document.getElementById("enviar");
  const status = document.getElementById("status");
  const botaoDescer = document.getElementById("descer");
  const chipModelo = document.getElementById("chip-modelo");
  const chipAgente = document.getElementById("chip-agente");
  const caminhoProjeto = document.getElementById("caminho-projeto");
  const caminhoSessao = document.getElementById("caminho-sessao");

  const CHAVE_SESSAO = "atenas_sessao";
  const CHAVE_AGENTE = "atenas_agente";
  const FIM = 40;

  let sessao = "";
  let agente = "";
  let projeto = "";
  let modelo = "";
  let modelos = [];
  let agentes = [];
  let historico = [];
  let ocupado = false;
  let jobAtual = null;
  let vistosDoJob = 0;
  let jobRetomado = "";
  let vez = 0;
  let seguir = true;
  let topoAnterior = 0;
  let gesto = false;
  let relogioGesto = null;
  let anexoEsperando = false;

  AtenasMensagens.usar(conversa);

  // ---------- utilidades ----------

  function avisar(texto, tipo) {
    Atenas.status(status, texto, tipo);
  }

  function pausa(ms) {
    return new Promise((ok) => setTimeout(ok, ms));
  }

  function painel() {
    return window.AtenasPainelEsquerdo || null;
  }

  // O painel escuta este evento (é o contrato dele): a lista se repinta sem
  // que o chat precise conhecer a API do painel.
  function recarregarPainel() {
    document.dispatchEvent(new Event("atenas:painel-recarregar"));
  }

  function caminhoDoPainel() {
    const api = painel();
    const atual = api && api.caminho ? api.caminho() : null;
    return { agente: (atual && atual.agente) || "",
             projeto: (atual && atual.projeto) || "" };
  }

  function nomeCurto(valor) {
    const pedacos = String(valor || "").split("/");
    return pedacos[pedacos.length - 1] || String(valor || "");
  }

  function guardarSessao() {
    try { localStorage.setItem(CHAVE_SESSAO, sessao); } catch (erro) { /* sem storage */ }
  }

  function lembrar(chave, valor) {
    try { localStorage.setItem(chave, valor); } catch (erro) { /* sem storage */ }
  }

  function lembrado(chave) {
    try { return localStorage.getItem(chave) || ""; } catch (erro) { return ""; }
  }

  // ---------- rolagem ----------

  function pintarDescer() {
    if (botaoDescer) { botaoDescer.classList.toggle("visivel", !seguir); }
  }

  function descer() {
    seguir = true;
    conversa.scrollTop = conversa.scrollHeight;
    pintarDescer();
  }

  function marcarGesto() {
    gesto = true;
    clearTimeout(relogioGesto);
    relogioGesto = setTimeout(() => { gesto = false; }, 400);
  }

  for (const tipo of ["wheel", "touchstart", "touchmove", "pointerdown", "keydown"]) {
    conversa.addEventListener(tipo, marcarGesto, { passive: true });
  }

  conversa.addEventListener("scroll", () => {
    const topo = conversa.scrollTop;
    if (gesto && topo < topoAnterior - 1) {
      seguir = false;
    } else if (conversa.scrollHeight - topo - conversa.clientHeight < FIM) {
      seguir = true;
    }
    topoAnterior = topo;
    pintarDescer();
  });

  // ---------- caminho e chips ----------

  function pintarCaminho(titulo) {
    const doPainel = caminhoDoPainel();
    if (caminhoProjeto) {
      caminhoProjeto.textContent = projeto || doPainel.projeto || "Geral";
    }
    if (caminhoSessao) {
      caminhoSessao.textContent = titulo || "Nova conversa";
    }
  }

  function resumo(registro) {
    const ferramentas = (registro.ferramentas || []).length;
    const regras = Object.keys(registro.regras || {}).length;
    return ferramentas + (ferramentas === 1 ? " ferramenta" : " ferramentas")
      + " · " + regras + (regras === 1 ? " regra" : " regras");
  }

  function pintarChips() {
    if (chipModelo) {
      chipModelo.textContent = modelo ? nomeCurto(modelo) : "Modelo";
      const achado = modelos.find((item) => item.valor === modelo);
      chipModelo.title = achado ? achado.rotulo : (modelo || "Escolher o modelo");
    }
    if (chipAgente) {
      const dono = agentes.find((item) => item.id === agente);
      chipAgente.textContent = dono ? (dono.nome || dono.id) : "Agente";
      chipAgente.title = dono ? resumo(dono) : "Escolher o agente";
    }
  }

  async function carregarCatalogos() {
    try {
      const [catalogo, lista] = await Promise.all([
        Atenas.pedir("/api/modelos"),
        Atenas.pedir("/api/agentes"),
      ]);
      modelos = catalogo.modelos || [];
      if (catalogo.atual) { modelo = catalogo.atual; }
      agentes = lista.agentes || [];
    } catch (erro) {
      avisar(erro.message, "erro");
    }
    if (!agente) { agente = lembrado(CHAVE_AGENTE); }
    if (agente && !agentes.some((item) => item.id === agente)) {
      agente = "";
      lembrar(CHAVE_AGENTE, "");
    }
    pintarChips();
  }

  async function trocarModelo(valor) {
    try {
      const dados = await Atenas.enviar("/api/provedores/usar", { modelo: valor });
      modelo = dados.modelo || valor;
      pintarChips();
      avisar("Modelo: " + nomeCurto(modelo), "ok");
    } catch (erro) {
      avisar(erro.message, "erro");
    }
  }

  function abrirModelos() {
    const itens = [];
    let grupoAtual = "";
    for (const item of modelos) {
      const provedor = String(item.valor || "").split("/")[0] || "";
      if (provedor !== grupoAtual) {
        grupoAtual = provedor;
        const rotulo = String(item.rotulo || "").split(" · ")[0];
        itens.push({ grupo: rotulo || provedor });
      }
      itens.push({
        nome: nomeCurto(item.valor),
        dica: String(item.rotulo || "").split(" · ")[1] || "",
        ativo: item.valor === modelo,
        ao: () => trocarModelo(item.valor),
        lado: (seta) => AtenasEsforco.abrir(seta, item.valor, avisar),
      });
    }
    AtenasMenus.abrir(chipModelo, itens);
  }

  async function escolherAgente(id) {
    agente = id || "";
    lembrar(CHAVE_AGENTE, agente);
    pintarChips();
    if (!sessao) { return; }
    try {
      await Atenas.enviar("/api/sessao",
        { id: sessao, acao: "dono", agente, projeto });
      recarregarPainel();
    } catch (erro) {
      avisar(erro.message, "erro");
    }
  }

  function abrirAgentes() {
    const itens = [{ nome: "Sem agente", dica: "conversa pura", ativo: !agente,
                     ao: () => escolherAgente("") }];
    for (const registro of agentes) {
      itens.push({ nome: registro.nome || registro.id, dica: resumo(registro),
                   ativo: registro.id === agente, ao: () => escolherAgente(registro.id) });
    }
    itens.push({ nome: "Gerenciar agentes…", ao: () => { window.location.href = "/agentes.html"; } });
    AtenasMenus.abrir(chipAgente, itens);
  }

  // ---------- sessões ----------

  // Quantas mensagens da transcrição do job já aparecem no histórico (o job
  // grava o usuário no início e a resposta no fim; nada é gravado duas vezes).
  function quantasJaEstao(lista, tarefa) {
    const jid = tarefa && tarefa.id;
    let n = 0;
    for (let i = lista.length - 1; i >= 0 && n < 1; i -= 1) {
      if ((lista[i] || {}).job === jid) { n += 1; }
    }
    return n > 0 ? contarTranscricao(lista, jid) : 0;
  }

  function contarTranscricao(lista, jid) {
    let n = 0;
    for (const item of lista) {
      if ((item || {}).job === jid) { n += 1; }
    }
    return n;
  }

  async function tarefaDaSessao(id) {
    try {
      const ativos = await Atenas.pedir("/api/jobs/ativos");
      const jid = ativos.ativos && ativos.ativos[id];
      if (!jid) { return null; }
      const job = await Atenas.pedir("/api/job?id=" + encodeURIComponent(jid));
      return { id: jid, base: Number(job.base) || 0 };
    } catch (erro) {
      return null;
    }
  }

  async function abrirSessao(id) {
    vez += 1;
    sessao = id;
    guardarSessao();
    const api = painel();
    if (api && api.definirAtiva) { api.definirAtiva(id); }
    AtenasTempo.limpar();
    ocupado = false;
    jobAtual = null;
    anexoEsperando = false;
    pintarBotao();
    try {
      const dados = await Atenas.pedir("/api/sessao?id=" + encodeURIComponent(id));
      agente = (dados.meta && dados.meta.agente) || "";
      projeto = (dados.meta && dados.meta.projeto) || "";
      pintarCaminho(dados.meta && dados.meta.titulo);
      const tarefa = await tarefaDaSessao(id);
      const todas = dados.mensagens || [];
      historico = todas;
      AtenasMensagens.desenhar(historico);
      // O que o usuário já viu precisa continuar na tela, mesmo que o job em
      // curso ainda não tenha gravado a resposta: o acompanhamento só acrescenta
      // a transcrição que ainda não está no histórico.
      if (tarefa) { vistosDoJob = quantasJaEstao(historico, tarefa); }
      AtenasUso.limpar();
      AtenasUso.contagem(historico);
      descer();
      if (!tarefa) { AtenasUso.restaurar(id); }
      if (tarefa) { acompanhar(tarefa.id, vez); }
    } catch (erro) {
      avisar(erro.message, "erro");
    }
  }

  async function nova(agentePedido, projetoPedido) {
    const alvo = (agentePedido === undefined || agentePedido === null)
      ? caminhoDoPainel()
      : { agente: agentePedido, projeto: projetoPedido || "" };
    try {
      const criada = await Atenas.enviar("/api/sessoes", {
        titulo: "",
        agente: alvo.agente || "",
        projeto: alvo.projeto || "",
      });
      await abrirSessao(criada.id);
      recarregarPainel();
      campo.focus();
    } catch (erro) {
      avisar(erro.message, "erro");
    }
  }

  async function sessaoInicial() {
    const guardada = lembrado(CHAVE_SESSAO);
    try {
      const lista = await Atenas.pedir("/api/sessoes");
      const sessoes = lista.sessoes || [];
      const achada = sessoes.find((item) => item.id === guardada);
      if (achada) { await abrirSessao(achada.id); return; }
      if (sessoes.length) { await abrirSessao(sessoes[0].id); return; }
      await nova();
    } catch (erro) {
      avisar(erro.message, "erro");
    }
  }

  // ---------- turno ----------

  // Com o turno rodando e o campo vazio o botão vira "Parar" (o avião dá lugar
  // ao quadrado). Com texto digitado ele continua "Enviar" e a mensagem entra
  // no turno em curso.
  function pintarBotao() {
    const parando = Boolean(ocupado && jobAtual && !campo.value.trim());
    botaoEnviar.replaceChildren(AtenasIcone.criar(parando ? "parar" : "aviao"));
    botaoEnviar.title = parando ? "Parar" : "Enviar";
    botaoEnviar.setAttribute("aria-label", botaoEnviar.title);
    botaoEnviar.classList.toggle("parar", parando);
    // Trava o envio enquanto algum anexo ainda sobe; "Parar" nunca trava.
    botaoEnviar.disabled = !parando && AtenasAnexos.ocupado();
  }
  document.addEventListener("anexos:estado", pintarBotao);


  async function esperar(jid, minha) {
    let vistos = jid === jobRetomado ? vistosDoJob : 0;
    let falhas = 0;
    for (;;) {
      if (minha !== vez) { return { estado: "saiu", transcricao: [] }; }
      let job;
      try {
        job = await Atenas.pedir("/api/job?id=" + encodeURIComponent(jid));
        falhas = 0;
      } catch (erro) {
        if (erro.status === 404) { return { estado: "sumiu", transcricao: [] }; }
        if (falhas >= 40) { AtenasReconectar.falhou(); return { estado: "caiu", transcricao: [] }; }
        falhas += 1;
        await pausa(1500);
        continue;
      }
      if (minha !== vez) { return { estado: "saiu", transcricao: [] }; }

      // Ferramenta esperando aprovação: abre a janela e só volta a acompanhar
      // depois que o usuário decidir. O turno fica pausado no servidor.
      if (job.aprovacao && minha === vez) {
        const pedido = job.aprovacao;
        let aceita = null;
        try {
          aceita = await AtenasDialogo.aprovar(pedido.pergunta, pedido.nome, pedido.args);
          // null = a janela foi fechada sem resposta (o turno foi parado):
          // não há decisão a enviar, o servidor já está encerrando.
          if (aceita !== null) {
            await Atenas.enviar("/api/job/aprovar", { id: jid, aceita: aceita });
            if (!aceita) { avisar("Você recusou a ferramenta " + pedido.nome + ".", "ok"); }
          }
        } catch (erro) {
          avisar("Não foi possível responder à aprovação: " + erro.message, "erro");
        }
        if (minha !== vez) { return { estado: "saiu", transcricao: [] }; }
        await pausa(300);
        continue;
      }

      const transcricao = job.transcricao || [];
      if (vistos < transcricao.length) {
        for (; vistos < transcricao.length; vistos += 1) {
          AtenasMensagens.mostrar(transcricao[vistos]);
        }
        AtenasTempo.primeiro();
      }
      AtenasMensagens.vivos(job);
      // Falha de conexão com o provedor: janela discreta enquanto o job
      // espera a rede voltar. O botão encerra o turno de verdade.
      AtenasReconexao.ver(job.reconexao, () => { parar(); });
      AtenasUso.contagem(historico.concat(transcricao));
      AtenasUso.job(job);
      if (seguir) { descer(); }

      if (job.estado === "concluido" || job.estado === "erro" || job.estado === "parado") {
        AtenasReconexao.esconder();
        AtenasMensagens.vivoLimpar();
        return { estado: job.estado, transcricao };
      }
      await pausa(job.parcial || job.parcial_r || job.parcial_p ? 350 : 1200);
    }
  }

  async function acompanhar(jid, minha) {
    ocupado = true;
    jobAtual = jid;
    jobRetomado = vistosDoJob > 0 ? jid : "";
    pintarBotao();
    const resultado = await esperar(jid, minha);
    if (minha !== vez) { return; }
    if (resultado.estado === "saiu") { return; }
    AtenasTempo.terminar(AtenasMensagens.ultimoBloco());
    // O que o job mostrou já está na tela: o histórico só precisa saber disso.
    historico = historico.concat(resultado.transcricao || []);
    AtenasUso.contagem(historico);
    jobAtual = null;
    ocupado = false;
    pintarBotao();
    if (resultado.estado === "erro") { avisar("O turno terminou com erro.", "erro"); }
    if (resultado.estado === "caiu") { avisar("A conexão caiu durante a tarefa.", "erro"); }
    if (resultado.estado === "sumiu") {
      avisar("A tarefa sumiu do servidor; recarregando a conversa.", "erro");
      abrirSessao(sessao);
      return;
    }
    recarregarPainel();
    if (anexoEsperando) {
      anexoEsperando = false;
      setTimeout(enviar, 0);
    }
  }

  async function enviarTextoNoJob(texto) {
    if (!jobAtual) { return false; }
    try {
      const dados = await Atenas.enviar("/api/job/mensagem",
        { id: jobAtual, mensagem: texto });
      return Boolean(dados.ok);
    } catch (erro) {
      return false;
    }
  }

  async function falarDuranteTurno(texto, anexos) {
    if (anexos.length) {
      anexoEsperando = true;
      avisar("O anexo vai junto assim que esta resposta terminar.", "ok");
      return;
    }
    if (!texto) { return; }
    campo.value = "";
    AtenasCampo.ajustar();
    pintarBotao();
    if (await enviarTextoNoJob(texto)) { return; }
    // O turno terminou entre a digitação e o envio: a mensagem vira um turno
    // novo, em vez de voltar para o campo sem explicação.
    campo.value = texto;
    AtenasCampo.ajustar();
    avisar("O turno terminou; enviando como nova mensagem.", "ok");
    await enviar();
  }

  async function desenharAteBase(jid) {
    try {
      const [dados] = await Promise.all([
        Atenas.pedir("/api/sessao?id=" + encodeURIComponent(sessao)),
        Atenas.pedir("/api/job?id=" + encodeURIComponent(jid)),
      ]);
      historico = dados.mensagens || [];
      AtenasMensagens.desenhar(historico);
      AtenasUso.contagem(historico);
    } catch (erro) {
      avisar(erro.message, "erro");
    }
  }

  async function enviar() {
    const texto = campo.value.trim();
    const anexos = AtenasAnexos.getPendentes();
    if (!texto && !anexos.length) { return; }
    if (AtenasAnexos.ocupado()) {
      avisar("Aguarde: o anexo ainda está sendo enviado.", "erro");
      return;
    }
    if (ocupado) { await falarDuranteTurno(texto, anexos); return; }
    // Sem sessão o turno não tem onde ser gravado: avisa e devolve o texto,
    // em vez de criar uma sessão e enviar a mesma mensagem duas vezes.
    if (!sessao) {
      avisar("Escolha ou crie uma conversa antes de enviar.", "erro");
      return;
    }

    const minha = vez;
    ocupado = true;
    pintarBotao();
    AtenasTempo.ligar();
    campo.value = "";
    AtenasCampo.ajustar();
    AtenasAnexos.limpar();
    AtenasMensagens.usuario(texto, anexos);

    let jid = "";
    try {
      const criado = await Atenas.enviar("/api/chat", {
        mensagem: texto,
        sessao,
        agente,
        modelo,
        anexos: anexos.map((anexo) => ({
          nome: anexo.nome, tipo: anexo.tipo, dataUrl: anexo.dataUrl,
          caminho: anexo.caminho, tamanho: anexo.tamanho,
        })),
      });
      jid = criado.job;
    } catch (erro) {
      if (erro.status === 409 && erro.dados && erro.dados.job) {
        jid = erro.dados.job;
        await desenharAteBase(jid);
      } else {
        avisar(erro.message, "erro");
        AtenasTempo.limpar();
        if (texto && !campo.value.trim()) { campo.value = texto; }
        AtenasCampo.ajustar();
        ocupado = false;
        pintarBotao();
        return;
      }
    }

    if (jid) {
      jobAtual = jid;
      AtenasUso.guardar(sessao, jid);
      await acompanhar(jid, minha);
    }
  }

  async function parar() {
    if (!jobAtual) { return; }
    const jid = jobAtual;
    // Se a janela de aprovação estiver aberta, ela sai junto com o turno.
    AtenasDialogo.fechar();
    avisar("Parando…", "ok");
    try {
      const dados = await Atenas.enviar("/api/job/parar", { id: jid });
      if (!dados.ok) {
        // A tarefa já tinha terminado: o acompanhamento fecha o estado.
        avisar("A tarefa já havia terminado.", "ok");
      }
    } catch (erro) {
      avisar(erro.message, "erro");
    }
  }

  // ---------- eventos ----------

  function ligarEventos() {
    botaoEnviar.addEventListener("click", () => {
      if (ocupado && jobAtual && !campo.value.trim()) { parar(); return; }
      enviar();
    });

    campo.addEventListener("input", () => {
      pintarBotao();
      AtenasCampo.ajustar();
    });

    campo.addEventListener("keydown", (evento) => {
      if (evento.key === "Enter" && !evento.shiftKey) {
        evento.preventDefault();
        enviar();
        return;
      }
      if (evento.key === "Enter" && (evento.ctrlKey || evento.metaKey)) {
        evento.preventDefault();
        enviar();
      }
    });

    if (botaoDescer) { botaoDescer.addEventListener("click", descer); }
    chipModelo.addEventListener("click", abrirModelos);
    chipAgente.addEventListener("click", abrirAgentes);

    document.addEventListener("atenas:abrir-sessao", (evento) => {
      const id = evento.detail && evento.detail.id;
      if (id && id !== sessao) { abrirSessao(id); }
    });

    document.addEventListener("atenas:nova-sessao", (evento) => {
      const detalhe = evento.detail || {};
      nova(detalhe.agente, detalhe.projeto);
    });

    document.addEventListener("atenas:sessao-movida", (evento) => {
      if (evento.detail && evento.detail.id === sessao) { abrirSessao(sessao); }
    });

    document.addEventListener("atenas:sessao-apagada", (evento) => {
      const id = evento.detail && evento.detail.id;
      if (id && id === sessao) {
        sessao = "";
        historico = [];
        AtenasMensagens.limpar();
        AtenasUso.limpar();
        sessaoInicial();
      }
    });

    window.addEventListener("beforeunload", () => {
      if (jobAtual) { AtenasUso.guardar(sessao, jobAtual); }
    });
  }

  async function iniciar() {
    ligarEventos();
    await carregarCatalogos();
    await sessaoInicial();
    pintarBotao();
  }

  iniciar();

  return { abrir: abrirSessao, nova, enviar, parar, sessao: () => sessao };
})();