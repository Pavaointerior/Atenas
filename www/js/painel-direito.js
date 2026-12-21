"use strict";

// Painel direito do chat do Atenas — mesmo desenho e mesmas funções do UruChat.
//
//   Raiz             gaveta com as três camadas (Atenas, Workspace, Agentes),
//                    árvore navegável, abrir arquivo no editor certo
//   Editor HTML      nome editável, Salvar, Limpar, Prévia/Parar, linhas
//                    numeradas, realce de sintaxe, scroll sincronizado,
//                    Tab com dois espaços, Ctrl+S
//   Editor de texto  nome editável, Salvar, Limpar, quebra de linha real,
//                    Ctrl+S
//
// O conteúdo entra no .lateral-corpo (paineis.js é dono do recolher e da
// alça de arrasto). Nada de innerHTML com dado do servidor: só DOM.
const AtenasPainelDireito = (() => {
  const CHAVE = "atenas.painel-direito";
  const PASTA_HTML = "workspace/editor-html";
  const PASTA_TEXTO = "workspace/editor-texto";
  const SILENCIO = 700;          // ms de silêncio antes de gravar sozinho
  const ABAS = [
    { id: "raiz", rotulo: "Raiz", icone: "projeto" },
    { id: "html", rotulo: "Editor HTML", icone: "ferramenta" },
    { id: "texto", rotulo: "Editor de texto", icone: "conversa" },
  ];
  // As três camadas da aba Raiz. "" é a pasta do próprio app.
  const CAMADAS = [
    { id: "atenas", rotulo: "Atenas", dir: "" },
    { id: "workspace", rotulo: "Workspace", dir: "" },
    { id: "agentes", rotulo: "Agentes", dir: "" },
  ];
  const PARA_HTML = ["html", "htm", "css", "js", "svg", "json"];

  let corpo = null;
  let capsula = null;
  let gatilho = null;
  let montado = false;
  let estado = { aba: "raiz", camada: "atenas", dir: "" };
  // histórico da aba Raiz: pilha de {camada, dir}, como no navegador
  let hist = { pilha: [], pos: -1 };
  let html = { caminho: "", nomeTocado: false, sujo: false, tSalvar: null, vendo: false };
  let texto = { caminho: "", nomeTocado: false, sujo: false, tSalvar: null };
  let menu = null;
  let marcados = [];
  let aberto = { caminho: "", texto: "", md: false, estilizado: true, editando: false };
  let avisouEstilo = false;
  let tLongo = null;
  let ignorarClique = false;

  /* ---------------- utilidades ---------------- */

  function el(tag, classe, conteudo) {
    const novo = document.createElement(tag);
    if (classe) { novo.className = classe; }
    if (conteudo !== undefined) { novo.textContent = conteudo; }
    return novo;
  }

  function icone(nome) {
    return AtenasIcone.criar(nome);
  }

  function guardarEstado() {
    try { localStorage.setItem(CHAVE, JSON.stringify(estado)); } catch (erro) { /* sem storage */ }
  }

  function lerEstado() {
    try {
      const bruto = JSON.parse(localStorage.getItem(CHAVE) || "{}");
      if (bruto && typeof bruto === "object") {
        if (ABAS.some((a) => a.id === bruto.aba)) { estado.aba = bruto.aba; }
        if (CAMADAS.some((c) => c.id === bruto.camada)) { estado.camada = bruto.camada; }
        if (typeof bruto.dir === "string") { estado.dir = bruto.dir; }
      }
    } catch (erro) { /* guardado corrompido: fica o padrão */ }
  }

  function avisar(elemento, mensagem, tipo) {
    if (!elemento) { return; }
    elemento.textContent = mensagem || "";
    elemento.className = "pd-rodape" + (tipo ? " " + tipo : "");
    if (mensagem) {
      clearTimeout(elemento._t);
      elemento._t = setTimeout(() => {
        elemento.textContent = "";
        elemento.className = "pd-rodape";
      }, 5000);
    }
  }

  /* ---------------- histórico da aba Raiz ---------------- */

  function mesmaTrilha(a, b) {
    return a.camada === b.camada && a.dir === b.dir;
  }

  function registrar(camada, dir) {
    if (hist.pos >= 0 && mesmaTrilha(hist.pilha[hist.pos], { camada: camada, dir: dir })) {
      pintarNavegacao();
      return;
    }
    hist.pilha.length = hist.pos + 1;   // navegar no meio descarta o "avançar"
    hist.pilha.push({ camada: camada, dir: dir });
    if (hist.pilha.length > 60) { hist.pilha.shift(); }
    hist.pos = hist.pilha.length - 1;
    pintarNavegacao();
  }

  function pintarNavegacao() {
    if (!corpo) { return; }
    const voltar = corpo.querySelector('[data-papel="nav-voltar"]');
    const avancar = corpo.querySelector('[data-papel="nav-avancar"]');
    if (voltar) { voltar.disabled = hist.pos <= 0; }
    if (avancar) { avancar.disabled = hist.pos >= hist.pilha.length - 1; }
  }

  function aplicarTrilha(passo) {
    const alvo = hist.pilha[hist.pos + passo];
    if (!alvo) { return; }
    hist.pos += passo;
    estado.camada = alvo.camada;
    estado.dir = alvo.dir;
    guardarEstado();
    pintarNavegacao();
    carregarLista();
  }

  function abrirPasta(camada, dir) {
    estado.camada = camada;
    estado.dir = dir || "";
    registrar(estado.camada, estado.dir);
    guardarEstado();
    carregarLista();
  }

  function camadaAtual() {
    return CAMADAS.find((c) => c.id === estado.camada) || CAMADAS[0];
  }

  function extensao(caminho) {
    const partes = String(caminho || "").split(".");
    return partes.length > 1 ? partes.pop().toLowerCase() : "";
  }

  function nomeBase(caminho) {
    return String(caminho || "").split("/").pop() || "";
  }

  /* ---------------- menu de toque longo ---------------- */

  function fecharMenu() {
    if (menu && menu.parentNode) { menu.parentNode.removeChild(menu); }
    menu = null;
  }

  function abrirMenu(caminho, x, y, ehPasta) {
    fecharMenu();
    menu = el("div", "pd-menu");
    menu.setAttribute("role", "menu");

    function opcao(rotulo, acao) {
      const botao = el("button", "pd-menu-item", rotulo);
      botao.type = "button";
      botao.setAttribute("role", "menuitem");
      botao.addEventListener("click", (evento) => {
        evento.stopPropagation();
        fecharMenu();
        acao();
      });
      menu.appendChild(botao);
    }

    if (ehPasta) {
      opcao("Abrir a pasta", () => abrirPasta(estado.camada, caminho));
    } else {
      opcao("Abrir", () => abrirArquivo(caminho));
      opcao("Baixar", () => baixarArquivo(caminho));
      opcao("Apagar", () => apagarArquivo(caminho));
    }

    document.body.appendChild(menu);
    // cabe na tela: nunca abre para fora
    const largura = menu.offsetWidth || 168;
    const altura = menu.offsetHeight || 120;
    const esq = Math.max(8, Math.min(x, window.innerWidth - largura - 8));
    const topo = Math.max(8, Math.min(y, window.innerHeight - altura - 8));
    menu.style.left = esq + "px";
    menu.style.top = topo + "px";
  }

  function baixarArquivo(caminho) {
    const url = "/api/fs/baixar?raiz=" + encodeURIComponent(estado.camada)
      + "&caminho=" + encodeURIComponent(caminho);
    const ligacao = document.createElement("a");
    ligacao.href = url;
    ligacao.download = nomeBase(caminho);
    document.body.appendChild(ligacao);
    ligacao.click();
    document.body.removeChild(ligacao);
  }

  async function apagarArquivo(caminho) {
    if (!window.confirm("Apagar " + nomeBase(caminho) + "?")) { return; }
    try {
      await Atenas.enviar("/api/fs/apagar", { raiz: estado.camada, caminho: caminho, recursivo: true });
      avisar(corpo.querySelector('[data-papel="raiz-status"]'), "apagado: " + caminho, "ok");
      carregarLista();
    } catch (erro) {
      avisar(corpo.querySelector('[data-papel="raiz-status"]'), erro.message, "erro");
    }
  }

  /* ---------------- visor, envio e seleção ---------------- */

  function ehMarkdown(nome) { return /\.(md|markdown|mdx)$/i.test(String(nome || "")); }
  function ehEditavel(nome) { return /\.(md|markdown|mdx|txt|csv|tsv|srt|json)$/i.test(String(nome || "")); }

  function pintarVisor() {
    const visorTexto = corpo.querySelector('[data-papel="visor-texto"]');
    const visorMd = corpo.querySelector('[data-papel="visor-md"]');
    const visorAlt = corpo.querySelector('[data-papel="visor-alt"]');
    const visorEditar = corpo.querySelector('[data-papel="visor-editar"]');
    const visorEdicao = corpo.querySelector('[data-papel="visor-edicao"]');
    const visorPe = corpo.querySelector('[data-papel="visor-pe"]');
    if (!visorTexto || !visorMd || !visorAlt || !visorEditar || !visorEdicao || !visorPe) { return; }
    if (aberto.editando) {
      visorTexto.hidden = true;
      visorMd.hidden = true;
      visorEdicao.hidden = false;
      visorPe.hidden = false;
      visorAlt.hidden = true;
      visorEditar.hidden = true;
      return;
    }
    visorEdicao.hidden = true;
    visorPe.hidden = true;
    let estilizado = aberto.md && aberto.estilizado;
    if (estilizado) {
      const feito = typeof window.formatarMarkdown === "function"
        && window.formatarMarkdown(visorMd, aberto.texto);
      if (!feito) {
        estilizado = false; // mantem a escolha do usuario, so cai no texto
        const aviso = corpo.querySelector('[data-papel="raiz-status"]');
        if (aviso && !avisouEstilo) {
          avisouEstilo = true;
          avisar(aviso, "estilizado indisponivel: markdown nao carregado", "erro");
        }
      }
    }
    const codigo = corpo.querySelector(".pd-visor-codigo");
    if (estilizado) {
      visorMd.hidden = false;
      if (codigo) { codigo.hidden = true; }
      visorTexto.hidden = true;
    } else {
      if (codigo) { codigo.hidden = false; }
      visorTexto.hidden = false;
      visorMd.hidden = true;
      const nums = corpo.querySelector('[data-papel="visor-nums"]');
      const linhas = String(aberto.texto || "").split("\n");
      let regua = "";
      for (let i = 1; i <= linhas.length; i += 1) { regua += i + "\n"; }
      if (nums) { nums.textContent = regua; }
      visorTexto.textContent = aberto.texto;
      // realce de sintaxe quando a biblioteca está na página
      if (window.hljs && linhas.length > 1) {
        try {
          const lingua = (aberto.caminho.split(".").pop() || "").toLowerCase();
          const mapa = { js: "javascript", py: "python", sh: "bash", html: "xml", htm: "xml", json: "json", css: "css", md: "markdown" };
          const alvo = mapa[lingua] || lingua;
          if (hljs.getLanguage(alvo)) {
            visorTexto.innerHTML = hljs.highlight(aberto.texto, { language: alvo }).value;
          }
        } catch (erro) { /* fica o texto puro */ }
      }
    }
    visorAlt.hidden = !aberto.md;
    visorAlt.textContent = aberto.estilizado ? "Texto" : "Estilizado";
    visorEditar.hidden = estado.camada !== "workspace" || !ehEditavel(aberto.caminho);
  }

  function fecharVisor(visor, visorTexto, visorMd, visorEdicao, visorPe, visorAlt, visorEditar) {
    const visorEdicaoEl = corpo.querySelector('[data-papel="visor-edicao"]');
    if (aberto.editando && visorEdicaoEl && visorEdicaoEl.value !== aberto.texto
        && !window.confirm("Descartar as alterações não salvas?")) { return; }
    visor.hidden = true;
    aberto = { caminho: "", texto: "", md: false, estilizado: true, editando: false };
    visorTexto.textContent = "";
    visorMd.textContent = "";
    visorEdicaoEl.value = "";
    visorAlt.hidden = true;
    visorEditar.hidden = true;
  }

  async function abrirArquivo(caminho) {
    try {
      const dados = await Atenas.pedir("/api/fs/ler?raiz=" + encodeURIComponent(estado.camada)
        + "&caminho=" + encodeURIComponent(caminho));
      if (dados.erro) {
        avisar(corpo.querySelector('[data-papel="raiz-status"]'), dados.erro, "erro");
        return;
      }
      aberto.caminho = caminho;
      aberto.texto = dados.conteudo || "";
      aberto.md = ehMarkdown(caminho);
      aberto.estilizado = aberto.md;
      aberto.editando = false;
      const visor = corpo.querySelector('[data-papel="visor"]');
      corpo.querySelector('[data-papel="visor-nome"]').textContent = caminho;
      visor.hidden = false;
      pintarVisor();
    } catch (erro) {
      avisar(corpo.querySelector('[data-papel="raiz-status"]'), erro.message, "erro");
    }
  }

  function baixarMarcados() {
    const url = "/api/fs/baixar?raiz=" + encodeURIComponent(estado.camada)
      + marcados.map((c) => "&caminho=" + encodeURIComponent(c)).join("");
    const ligacao = document.createElement("a");
    ligacao.href = url;
    ligacao.download = "";
    document.body.appendChild(ligacao);
    ligacao.click();
    document.body.removeChild(ligacao);
  }

  async function enviarArquivos(arquivos, progresso, bEnviar) {
    const lista = Array.from(arquivos || []);
    if (!lista.length) { return; }
    const rodape = corpo.querySelector('[data-papel="raiz-status"]');
    const recusados = [];
    for (let i = 0; i < lista.length; i += 1) {
      const arquivo = lista[i];
      progresso.hidden = false;
      progresso.textContent = "Enviando " + (i + 1) + "/" + lista.length + "…";
      try {
        const base64 = await lerBase64(arquivo);
        const dados = await Atenas.enviar(
          "/api/fs/enviar?raiz=" + encodeURIComponent(estado.camada)
            + "&caminho=" + encodeURIComponent(estado.dir || ""),
          { nome: arquivo.name, dados_base64: base64 });
        if (dados.erro) { recusados.push(arquivo.name + ": " + dados.erro); }
      } catch (erro) {
        recusados.push(arquivo.name + ": " + erro.message);
      }
    }
    progresso.hidden = true;
    progresso.textContent = "";
    await carregarLista();
    if (recusados.length) { avisar(rodape, recusados.join(" "), "erro"); }
    else { avisar(rodape, lista.length + " arquivo(s) enviado(s)", "ok"); }
  }

  function lerBase64(arquivo) {
    return new Promise((resolver, rejeitar) => {
      const leitor = new FileReader();
      leitor.onload = () => {
        const texto = String(leitor.result || "");
        resolver(texto.slice(texto.indexOf(",") + 1));
      };
      leitor.onerror = () => rejeitar(new Error("falha ao ler o arquivo"));
      leitor.readAsDataURL(arquivo);
    });
  }

  function ajustarBotaoEnviar() {
    if (!corpo) { return; }
    const botao = corpo.querySelector('[data-papel="raiz-enviar"]');
    const rotulo = corpo.querySelector('[data-papel="raiz-enviar-rotulo"]');
    if (!botao || !rotulo) { return; }
    const n = marcados.length;
    botao.classList.toggle("baixando", n > 0);
    rotulo.textContent = n ? "Baixar (" + n + ")" : "Enviar";
    botao.title = n ? "Baixar o que está marcado" : "Enviar arquivo para esta pasta";
  }

  /* ---------------- aba Raiz ---------------- */

  function montarRaiz() {
    const painel = el("div", "pd-painel");
    painel.dataset.painel = "raiz";

    // topo: caminho que abre a gaveta das três camadas
    const topo = el("div", "pd-topo");
    const caminho = el("button", "pd-caminho");
    caminho.type = "button";
    caminho.title = "Escolher a camada: Atenas, Workspace ou Agentes";
    caminho.append(icone("projeto"));
    const caminhoTexto = el("span", "", camadaAtual().rotulo);
    caminhoTexto.dataset.papel = "caminho-texto";
    caminho.append(caminhoTexto);
    const seta = icone("seta");
    seta.classList.add("seta");
    caminho.appendChild(seta);

    const gaveta = el("div", "pd-gaveta");
    gaveta.dataset.papel = "gaveta";
    gaveta.hidden = true;

    for (const camada of CAMADAS) {
      const botao = el("button", "pd-gaveta-cab");
      botao.type = "button";
      botao.append(el("b", "", camada.rotulo));
      botao.append(el("small", "", camada.id === "atenas" ? "raiz do app" : camada.rotulo.toLowerCase()));
      botao.addEventListener("click", () => {
        fecharGaveta();
        abrirPasta(camada.id, "");
      });
      gaveta.appendChild(botao);
    }

    caminho.addEventListener("click", () => {
      gaveta.hidden = !gaveta.hidden;
      caminho.classList.toggle("aberta", !gaveta.hidden);
    });

    // voltar / avançar: desabilitados quando não há para onde ir
    const linhaTopo = el("div", "pd-linha-topo");
    const nav = el("div", "pd-nav");
    const bVoltar = el("button", "pd-nav-botao", "");
    bVoltar.type = "button";
    bVoltar.dataset.papel = "nav-voltar";
    bVoltar.title = "Voltar";
    bVoltar.setAttribute("aria-label", "Voltar");
    const tracoVolta = icone("seta");
    tracoVolta.classList.add("volta");
    bVoltar.append(tracoVolta);
    bVoltar.addEventListener("click", () => aplicarTrilha(-1));
    const bAvancar = el("button", "pd-nav-botao", "");
    bAvancar.type = "button";
    bAvancar.dataset.papel = "nav-avancar";
    bAvancar.title = "Avançar";
    bAvancar.setAttribute("aria-label", "Avançar");
    bAvancar.append(icone("seta"));
    bAvancar.addEventListener("click", () => aplicarTrilha(1));
    nav.append(bVoltar, bAvancar);
    linhaTopo.append(nav, caminho);

    topo.append(linhaTopo, gaveta);

    // barra de envio: vira "Baixar (N)" quando há itens marcados
    const envio = el("div", "pd-envio");
    const bEnviar = el("button", "pd-enviar");
    bEnviar.type = "button";
    bEnviar.dataset.papel = "raiz-enviar";
    bEnviar.append(icone("mais"));
    const rotuloEnviar = el("span", "", "Enviar");
    rotuloEnviar.dataset.papel = "raiz-enviar-rotulo";
    bEnviar.appendChild(rotuloEnviar);
    const inpEnviar = document.createElement("input");
    inpEnviar.type = "file";
    inpEnviar.multiple = true;
    inpEnviar.className = "pd-arq-input";
    inpEnviar.dataset.papel = "raiz-enviar-input";
    const progresso = el("span", "pd-progresso");
    progresso.dataset.papel = "raiz-progresso";
    progresso.hidden = true;
    envio.append(bEnviar, inpEnviar, progresso);

    const arvore = el("div", "pd-arvore");
    arvore.dataset.papel = "arvore";

    // visor de arquivo: cobre a árvore quando um arquivo é aberto
    const visor = el("div", "pd-visor");
    visor.dataset.papel = "visor";
    visor.hidden = true;
    const visorCab = el("div", "pd-visor-cab");
    const visorNome = el("span", "", "");
    visorNome.dataset.papel = "visor-nome";
    const visorAlt = el("button", "pd-visor-alt", "Texto");
    visorAlt.type = "button";
    visorAlt.dataset.papel = "visor-alt";
    visorAlt.hidden = true;
    const visorEditar = el("button", "pd-visor-alt", "Editar");
    visorEditar.type = "button";
    visorEditar.dataset.papel = "visor-editar";
    visorEditar.hidden = true;
    const visorFechar = el("button", "pd-visor-alt", "Fechar");
    visorFechar.type = "button";
    visorFechar.dataset.papel = "visor-fechar";
    visorCab.append(visorNome, visorAlt, visorEditar, visorFechar);
    const visorCodigo = el("div", "pd-visor-codigo");
    const visorNums = el("div", "pd-visor-nums");
    visorNums.dataset.papel = "visor-nums";
    visorNums.setAttribute("aria-hidden", "true");
    const visorTexto = el("pre", "pd-visor-texto");
    visorTexto.dataset.papel = "visor-texto";
    visorCodigo.append(visorNums, visorTexto);
    const visorMd = el("div", "pd-visor-md md");
    visorMd.dataset.papel = "visor-md";
    visorMd.hidden = true;
    const visorEdicao = el("textarea", "pd-visor-edicao");
    visorEdicao.dataset.papel = "visor-edicao";
    visorEdicao.hidden = true;
    visorEdicao.spellcheck = false;
    const visorPe = el("div", "pd-visor-pe");
    visorPe.dataset.papel = "visor-pe";
    visorPe.hidden = true;
    const visorAviso = el("span", "", "");
    visorAviso.dataset.papel = "visor-aviso";
    const visorSalvar = el("button", "pd-visor-alt", "Salvar");
    visorSalvar.type = "button";
    const visorCancelar = el("button", "pd-visor-alt", "Cancelar");
    visorCancelar.type = "button";
    visorPe.append(visorAviso, visorSalvar, visorCancelar);
    visor.append(visorCab, visorCodigo, visorMd, visorEdicao, visorPe);

    const rodape = el("div", "pd-rodape");
    rodape.dataset.papel = "raiz-status";

    painel.append(topo, envio, arvore, visor, rodape);

    /* ---- envio ---- */
    bEnviar.addEventListener("click", () => {
      if (marcados.length) { baixarMarcados(); return; }
      inpEnviar.click();
    });
    inpEnviar.addEventListener("change", () => {
      enviarArquivos(inpEnviar.files, progresso, bEnviar);
      inpEnviar.value = "";
    });

    /* ---- visor ---- */
    visorFechar.addEventListener("click", () => fecharVisor(visor, visorTexto, visorMd, visorEdicao, visorPe, visorAlt, visorEditar));
    // a régua de números acompanha a rolagem do texto
    visorTexto.addEventListener("scroll", () => {
      const nums = corpo.querySelector('[data-papel="visor-nums"]');
      if (nums) { nums.scrollTop = visorTexto.scrollTop; }
    }, { passive: true });
    visorAlt.addEventListener("click", () => {
      aberto.estilizado = !aberto.estilizado;
      pintarVisor();
    });
    visorEditar.addEventListener("click", () => {
      aberto.editando = true;
      visorEdicao.value = aberto.texto;
      pintarVisor();
      visorEdicao.focus();
    });
    visorCancelar.addEventListener("click", () => {
      aberto.editando = false;
      pintarVisor();
    });
    visorSalvar.addEventListener("click", async () => {
      try {
        await Atenas.enviar("/api/fs/gravar", {
          raiz: estado.camada, caminho: aberto.caminho, conteudo: visorEdicao.value });
        aberto.texto = visorEdicao.value;
        aberto.editando = false;
        pintarVisor();
        avisar(rodape, "gravado: " + aberto.caminho, "ok");
      } catch (erro) {
        visorAviso.textContent = erro.message;
      }
    });

    return painel;
  }

  function fecharGaveta() {
    if (!corpo) { return; }
    const gaveta = corpo.querySelector('[data-papel="gaveta"]');
    const caminho = corpo.querySelector(".pd-caminho");
    if (gaveta) { gaveta.hidden = true; }
    if (caminho) { caminho.classList.remove("aberta"); }
  }

  async function carregarLista() {
    if (!corpo) { return; }
    const arvore = corpo.querySelector('[data-papel="arvore"]');
    const caminhoTexto = corpo.querySelector('[data-papel="caminho-texto"]');
    const rodape = corpo.querySelector('[data-papel="raiz-status"]');
    const camada = camadaAtual();
    const dir = estado.dir || "";
    arvore.textContent = "";
    caminhoTexto.textContent = camada.rotulo;
    try {
      const dados = await Atenas.pedir("/api/fs/lista?raiz=" + encodeURIComponent(estado.camada)
        + "&caminho=" + encodeURIComponent(dir));
      const relativo = dados.dir || "";
      caminhoTexto.textContent = camada.rotulo + (relativo ? " · /" + relativo : "");

      // "voltar" só aparece quando já se entrou numa pasta
      const base = 0;
      const atual = relativo.split("/").filter(Boolean).length;
      if (atual > base) {
        const voltar = el("button", "pd-item");
        voltar.type = "button";
        voltar.title = "Subir uma pasta";
        voltar.append(icone("seta"));
        voltar.appendChild(el("span", "pd-item-nome", ".."));
        voltar.addEventListener("click", () => {
          const partes = relativo.split("/").filter(Boolean);
          partes.pop();
          abrirPasta(estado.camada, partes.join("/"));
        });
        arvore.appendChild(voltar);
      }

      if (!dados.itens.length) {
        arvore.appendChild(el("div", "pd-vazio", "pasta vazia"));
      }
      for (const entrada of dados.itens) {
        // o servidor manda "tipo": "pasta" | "arquivo"
        const ehPasta = entrada.tipo === "pasta";
        const botao = el("button", "pd-item");
        botao.type = "button";
        botao.title = entrada.caminho;
        const desenho = icone(ehPasta ? "projeto" : "arquivo");
        desenho.classList.add(ehPasta ? "pasta" : "arq");
        botao.appendChild(desenho);
        botao.appendChild(el("span", "pd-item-nome", entrada.nome + (ehPasta ? "/" : "")));
        if (!ehPasta) {
          botao.appendChild(el("span", "pd-item-tam", Atenas.bytes(entrada.tamanho)));
        }
        botao.addEventListener("click", () => {
          if (ignorarClique) { ignorarClique = false; return; }
          if (marcados.length) {
            const posicao = marcados.indexOf(entrada.caminho);
            if (posicao >= 0) { marcados.splice(posicao, 1); } else { marcados.push(entrada.caminho); }
            botao.classList.toggle("marcado", marcados.includes(entrada.caminho));
            ajustarBotaoEnviar();
            return;
          }
          if (ehPasta) {
            marcados = [];
            abrirPasta(estado.camada, entrada.caminho);
          } else {
            abrirArquivo(entrada.caminho);
          }
        });
        botao.addEventListener("pointerdown", (evento) => {
          if (evento.button > 0) { return; }
          clearTimeout(tLongo);
          tLongo = setTimeout(() => {
            ignorarClique = true;
            abrirMenu(entrada.caminho, evento.clientX || 0, evento.clientY || 0, ehPasta);
          }, 550);
        });
        for (const fim of ["pointerup", "pointercancel", "pointerleave"]) {
          botao.addEventListener(fim, () => clearTimeout(tLongo));
        }
        botao.addEventListener("contextmenu", (evento) => {
          evento.preventDefault();
          ignorarClique = true;
          abrirMenu(entrada.caminho, evento.clientX || 0, evento.clientY || 0, ehPasta);
        });
        arvore.appendChild(botao);
      }
      ajustarBotaoEnviar();
      avisar(rodape, "");
    } catch (erro) {
      arvore.textContent = "";
      arvore.appendChild(el("div", "pd-vazio", erro.message));
      avisar(rodape, erro.message, "erro");
    }
  }

  /* ---------------- Editor HTML ---------------- */

  function montarHtml() {
    const painel = el("div", "pd-painel");
    painel.dataset.painel = "html";

    const cab = el("div", "pd-edit-cab");
    const nome = el("input", "pd-edit-nome");
    nome.type = "text";
    nome.dataset.papel = "html-nome";
    nome.value = "pagina.html";
    nome.spellcheck = false;
    nome.setAttribute("autocapitalize", "off");
    nome.setAttribute("autocomplete", "off");
    nome.setAttribute("aria-label", "Nome do arquivo");
    nome.title = "Nome do arquivo ao salvar";

    const salvar = botaoAcao("salvar", "Salvar", "Salvar na pasta do editor");
    const limpar = botaoAcao("limpar", "Limpar", "Limpar o código");
    const ver = botaoAcao("", "Prévia", "Ver o resultado");
    const parar = botaoAcao("", "Parar", "Fechar a prévia");
    parar.hidden = true;
    cab.append(nome, salvar, limpar, ver, parar);

    const area = el("div", "pd-edit-area");
    const nums = el("div", "pd-nums");
    nums.setAttribute("aria-hidden", "true");
    const caixa = el("div", "pd-caixa");
    const realce = el("pre", "pd-realce");
    realce.setAttribute("aria-hidden", "true");
    const realceCod = el("code");
    realce.appendChild(realceCod);
    const campo = el("textarea", "pd-codigo");
    campo.dataset.papel = "html-codigo";
    campo.spellcheck = false;
    campo.setAttribute("autocapitalize", "off");
    campo.setAttribute("autocomplete", "off");
    campo.setAttribute("aria-label", "Código HTML");
    caixa.append(realce, campo);
    area.append(nums, caixa);

    const previa = el("div", "pd-previa");
    previa.hidden = true;
    const quadro = document.createElement("iframe");
    quadro.className = "pd-quadro";
    quadro.hidden = true;
    // sandbox sem allow-same-origin: o código colado não alcança o app.
    quadro.setAttribute("sandbox", "allow-scripts allow-forms allow-modals allow-popups");
    quadro.setAttribute("title", "Prévia do HTML");

    const rodape = el("div", "pd-rodape");
    rodape.dataset.papel = "html-status";

    painel.append(cab, area, previa, quadro, rodape);

    // --- funções do editor HTML ---
    function contarLinhas(txt) {
      const n = String(txt || "").split("\n").length;
      return n < 2 ? 2 : n;
    }

    function pintarNumeros() {
      let saida = "";
      for (let i = 1; i <= contarLinhas(campo.value); i += 1) { saida += i + "\n"; }
      nums.textContent = saida;
      pintarRealce();
    }

    function pintarRealce() {
      const txt = campo.value;
      if (window.hljs) {
        try {
          realceCod.innerHTML = hljs.highlight(txt, { language: "xml" }).value;
        } catch (erro) {
          realceCod.textContent = txt;
        }
      } else {
        realceCod.textContent = txt;
      }
      // sem isso a última linha some
      realceCod.appendChild(document.createTextNode("\n"));
    }

    function sincronizar() {
      nums.scrollTop = campo.scrollTop;
      realce.scrollTop = campo.scrollTop;
      realce.scrollLeft = campo.scrollLeft;
    }

    function pararPrevia() {
      html.vendo = false;
      previa.hidden = true;
      previa.textContent = "";
      quadro.hidden = true;
      quadro.removeAttribute("srcdoc");
      area.hidden = false;
      ver.classList.remove("on");
      ver.querySelector("span").textContent = "Prévia";
      parar.hidden = true;
    }

    function abrirPrevia() {
      const codigo = campo.value;
      html.vendo = true;
      area.hidden = true;
      parar.hidden = false;
      ver.classList.add("on");
      ver.querySelector("span").textContent = "Atualizar";
      if (!codigo.trim()) {
        previa.hidden = false;
        previa.textContent = "Nada para mostrar: cole um código HTML.";
        return;
      }
      previa.hidden = true;
      quadro.hidden = false;
      Atenas.enviar("/api/previa", { codigo: codigo })
        .then((dados) => {
          if (dados.erro) { avisar(rodape, dados.erro, "erro"); return; }
          quadro.src = dados.url;
          avisar(rodape, "prévia montada", "ok");
        })
        .catch((erro) => avisar(rodape, erro.message, "erro"));
    }

    function limparTudo(perguntar) {
      if (perguntar && campo.value.trim() && !window.confirm("Limpar o código do editor?")) { return; }
      pararPrevia();
      campo.value = "";
      html.sujo = false;
      clearTimeout(html.tSalvar);
      pintarNumeros();
      sincronizar();
      campo.focus();
      avisar(rodape, "");
    }

    async function salvarArquivo() {
      const alvo = destinoHtml();
      try {
        await Atenas.enviar("/api/fs/gravar", {
          raiz: estado.camada, caminho: alvo, conteudo: campo.value });
        html.caminho = alvo;
        html.sujo = false;
        salvar.classList.add("ok");
        setTimeout(() => salvar.classList.remove("ok"), 1200);
        avisar(rodape, "gravado em " + alvo, "ok");
        if (estado.aba === "raiz") { carregarLista(); }
      } catch (erro) {
        avisar(rodape, erro.message, "erro");
      }
    }

    function destinoHtml() {
      const base = String(nome.value || "").trim() || "pagina.html";
      const arquivo = extensao(base) ? base : base + ".html";
      return PASTA_HTML + "/" + arquivo;
    }

    campo.addEventListener("scroll", sincronizar);
    campo.addEventListener("input", () => {
      html.sujo = true;
      pintarNumeros();
      clearTimeout(html.tSalvar);
      html.tSalvar = setTimeout(() => { if (html.sujo) { salvarArquivo(); } }, SILENCIO);
    });
    campo.addEventListener("keydown", (evento) => {
      if (evento.key === "Tab") {
        evento.preventDefault();
        const inicio = campo.selectionStart;
        campo.setRangeText("  ", inicio, campo.selectionEnd, "end");
        pintarNumeros();
      } else if ((evento.ctrlKey || evento.metaKey) && evento.key.toLowerCase() === "s") {
        evento.preventDefault();
        salvarArquivo();
      }
    });
    nome.addEventListener("input", () => { html.nomeTocado = true; });
    nome.addEventListener("keydown", (evento) => {
      if (evento.key === "Enter") { evento.preventDefault(); salvarArquivo(); }
    });
    salvar.addEventListener("click", salvarArquivo);
    limpar.addEventListener("click", () => limparTudo(true));
    ver.addEventListener("click", abrirPrevia);
    parar.addEventListener("click", (evento) => { evento.stopPropagation(); pararPrevia(); });

    painel._pintar = () => { pintarNumeros(); sincronizar(); };

    // Ao montar a aba, traz o último código guardado da prévia (autosave do
    // servidor): a tela reabre com o que estava lá, sem precisar colar de novo.
    if (!campo.value) {
      Atenas.pedir("/api/previa/atual")
        .then((dados) => {
          if (!dados || !dados.codigo || campo.value) { return; }
          campo.value = dados.codigo;
          pintarNumeros();
          sincronizar();
        })
        .catch(() => { /* sem prévia guardada */ });
    }
    return painel;
  }

  function pintarHtml() {
    if (!corpo) { return; }
    const painel = corpo.querySelector('[data-painel="html"]');
    if (painel && painel._pintar) { painel._pintar(); }
  }

  /* ---------------- Editor de texto ---------------- */
  // Mesmas funções do UruChat: Abrir (gaveta com as duas raízes), Novo,
  // Salvar, Salvar como, Quebra de linha, Formatos, fonte (tamanho e peso),
  // numeração de linhas e aviso no pé.

  const TAM_MIN = 10;
  const TAM_MAX = 32;
  const TAM_PADRAO = 15;
  const PESOS = [["400", "Normal"], ["500", "Médio"], ["600", "Semi"], ["700", "Negrito"]];

  let et = {
    onde: "editor",
    caminho: "",
    aberto: null,
    sujo: false,
    gaveta: false,
    fonte: { tamanho: TAM_PADRAO, peso: "400" },
    quebra: true,
  };

  function montarTexto() {
    const painel = el("div", "pd-painel");
    painel.dataset.painel = "texto";

    /* ---- barra ---- */
    const barra = el("div", "pd-et-barra");

    const bAbrir = botaoEt("Abrir", "Abrir arquivo", () => alternarGaveta());
    const bNovo = botaoEt("Novo", "Começar um arquivo em branco", () => novoTexto());
    const bSalvar = botaoEt("Salvar", "Salvar (Ctrl+S)", () => salvarTexto(), "principal");
    const bSalvarComo = botaoEt("Salvar como", "Salvar com outro nome (cópia)", () => salvarTextoComo());
    const bQuebra = botaoEt("Quebra", "Ligar ou desligar a quebra de linha (Ctrl+J)", () => {
      et.quebra = !et.quebra;
      aplicarQuebra();
    });
    const bFormatos = botaoEt("Formatos", "Que tipos de arquivo o editor abre", () => mostrarFormatos());

    const rotuloNome = el("span", "pd-et-nome", "sem arquivo");
    rotuloNome.dataset.papel = "et-nome";

    const fonte = el("div", "pd-et-fonte");
    fonte.append(el("label", "", "Fonte"));
    const bMenos = el("button", "", "A");
    bMenos.type = "button";
    bMenos.title = "Diminuir";
    bMenos.addEventListener("click", () => mudarTam(-1));
    const rotuloTam = el("span", "pd-et-tam", String(TAM_PADRAO));
    rotuloTam.dataset.papel = "et-tam";
    const bMais = el("button", "", "A");
    bMais.type = "button";
    bMais.title = "Aumentar";
    bMais.addEventListener("click", () => mudarTam(1));
    const seletorPeso = document.createElement("select");
    seletorPeso.dataset.papel = "et-peso";
    for (const [valor, rotulo] of PESOS) {
      const opcao = document.createElement("option");
      opcao.value = valor;
      opcao.textContent = rotulo;
      seletorPeso.appendChild(opcao);
    }
    seletorPeso.addEventListener("change", () => {
      et.fonte.peso = seletorPeso.value;
      aplicarFonte();
    });
    fonte.append(bMenos, rotuloTam, bMais, seletorPeso);

    barra.append(bAbrir, bNovo, bSalvar, bSalvarComo, bQuebra, bFormatos, rotuloNome, fonte);

    /* ---- gaveta ---- */
    const gaveta = el("div", "pd-et-gaveta");
    gaveta.hidden = true;
    const origens = el("div", "pd-et-origens");
    const ORIGENS = { editor: "Editor de texto", sdcard: "Cartão (sdcard)" };
    for (const chave of Object.keys(ORIGENS)) {
      const botao = el("button", "pd-et-origem", ORIGENS[chave]);
      botao.type = "button";
      botao.dataset.origem = chave;
      botao.addEventListener("click", () => {
        et.onde = chave;
        et.caminho = "";
        pintarOrigens();
        andarGaveta();
      });
      origens.appendChild(botao);
    }
    const trilha = el("div", "pd-et-trilha");
    trilha.dataset.papel = "et-trilha";
    const lista = el("div", "pd-et-lista");
    lista.dataset.papel = "et-lista";
    gaveta.append(origens, trilha, lista);

    /* ---- papel ---- */
    const papel = el("div", "pd-et-papel");
    const nums = el("div", "pd-et-nums");
    nums.dataset.papel = "et-nums";
    nums.setAttribute("aria-hidden", "true");
    const campo = el("textarea", "pd-et-campo");
    campo.dataset.papel = "et-campo";
    campo.spellcheck = false;
    campo.setAttribute("aria-label", "Texto");
    papel.append(nums, campo);

    /* ---- pé ---- */
    const pe = el("div", "pd-et-pe");
    const aviso = el("span", "pd-et-aviso");
    aviso.dataset.papel = "et-aviso";
    pe.appendChild(aviso);

    painel.append(barra, gaveta, papel, pe);

    /* ---- funções ---- */

    function textoCampo() {
      return campo.value;
    }

    function definirCampo(t) {
      campo.value = t || "";
      pintarNumeros();
    }

    function pintarNumeros() {
      const n = textoCampo().split("\n").length;
      let saida = "";
      for (let i = 1; i <= n; i += 1) { saida += i + "\n"; }
      nums.textContent = saida;
      sincronizarRolagem();
    }

    function sincronizarRolagem() {
      nums.scrollTop = campo.scrollTop;
    }

    function avisarTexto(txt, tipo) {
      aviso.textContent = txt || "";
      aviso.className = "pd-et-aviso" + (tipo ? " " + tipo : "");
    }

    function aplicarFonte() {
      campo.style.fontSize = et.fonte.tamanho + "px";
      campo.style.fontWeight = et.fonte.peso;
      nums.style.fontSize = Math.max(10, et.fonte.tamanho - 2) + "px";
      rotuloTam.textContent = String(et.fonte.tamanho);
      seletorPeso.value = et.fonte.peso;
      try { localStorage.setItem("atenas_et_fonte", JSON.stringify(et.fonte)); } catch (erro) { /* sem storage */ }
    }

    function mudarTam(passo) {
      et.fonte.tamanho = Math.max(TAM_MIN, Math.min(TAM_MAX, et.fonte.tamanho + passo));
      aplicarFonte();
      avisarTexto("Fonte em " + et.fonte.tamanho + "px.");
    }

    function aplicarQuebra() {
      campo.classList.toggle("sem-quebra", !et.quebra);
      bQuebra.classList.toggle("principal", et.quebra);
      bQuebra.title = (et.quebra ? "Quebra de linha ligada" : "Quebra de linha desligada") + " (Ctrl+J)";
      try { localStorage.setItem("atenas_et_quebra", et.quebra ? "1" : "0"); } catch (erro) { /* sem storage */ }
      sincronizarRolagem();
    }

    function carregarPreferencias() {
      try {
        const guardado = JSON.parse(localStorage.getItem("atenas_et_fonte") || "null");
        if (guardado && guardado.tamanho) {
          et.fonte.tamanho = Math.max(TAM_MIN, Math.min(TAM_MAX, parseInt(guardado.tamanho, 10) || TAM_PADRAO));
          et.fonte.peso = String(guardado.peso || "400");
        }
      } catch (erro) { /* guardado corrompido */ }
      try { et.quebra = localStorage.getItem("atenas_et_quebra") !== "0"; } catch (erro) { /* sem storage */ }
      aplicarFonte();
      aplicarQuebra();
    }

    function pintarOrigens() {
      for (const botao of origens.children) {
        botao.classList.toggle("ativa", botao.dataset.origem === et.onde);
      }
    }

    function alternarGaveta() {
      if (et.gaveta) { fecharGaveta(); return; }
      et.gaveta = true;
      gaveta.hidden = false;
      gaveta.dataset.modo = "abrir";
      pintarOrigens();
      andarGaveta();
    }

    function fecharGaveta() {
      et.gaveta = false;
      gaveta.hidden = true;
    }

    async function andarGaveta() {
      trilha.textContent = "";
      lista.textContent = "";
      const raiz = et.onde;
      const caminho = et.caminho;
      trilha.appendChild(el("span", "", "/" + (caminho || ORIGENS[raiz])));
      try {
        const dados = await Atenas.pedir("/api/ed/lista?raiz=" + encodeURIComponent(raiz)
          + "&caminho=" + encodeURIComponent(caminho));
        if (dados.erro) { avisarTexto(dados.erro, "erro"); return; }
        if (caminho) {
          const voltar = el("button", "pd-et-item");
          voltar.type = "button";
          voltar.append(icone("seta"));
          voltar.appendChild(el("span", "", ".."));
          voltar.addEventListener("click", () => {
            const partes = caminho.split("/").filter(Boolean);
            partes.pop();
            et.caminho = partes.join("/");
            andarGaveta();
          });
          lista.appendChild(voltar);
        }
        for (const item of dados.itens) {
          const botao = el("button", "pd-et-item");
          botao.type = "button";
          const pasta = item.tipo === "pasta";
          botao.append(icone(pasta ? "projeto" : "arquivo"));
          botao.appendChild(el("span", "", item.nome + (pasta ? "/" : "")));
          if (!pasta) {
            botao.appendChild(el("small", "", Atenas.bytes(item.bytes)));
            if (!item.texto) { botao.classList.add("apagado"); }
          }
          botao.addEventListener("click", () => {
            if (pasta) {
              et.caminho = caminho ? caminho + "/" + item.nome : item.nome;
              andarGaveta();
            } else {
              abrirTexto(caminho ? caminho + "/" + item.nome : item.nome);
            }
          });
          lista.appendChild(botao);
        }
        if (!dados.itens.length) { lista.appendChild(el("div", "pd-vazio", "pasta vazia")); }
        avisarTexto(dados.gravavel ? "" : "Esta origem é só leitura.");
      } catch (erro) {
        avisarTexto(erro.message, "erro");
      }
    }

    async function abrirTexto(rel) {
      try {
        const dados = await Atenas.pedir("/api/ed/ler?raiz=" + encodeURIComponent(et.onde)
          + "&caminho=" + encodeURIComponent(rel));
        if (dados.erro) { avisarTexto(dados.erro, "erro"); return; }
        et.aberto = { raiz: dados.raiz, caminho: dados.caminho, nome: dados.nome };
        et.sujo = false;
        definirCampo(dados.texto);
        rotuloNome.textContent = dados.nome;
        fecharGaveta();
        avisarTexto(dados.aviso || ("aberto: " + dados.nome));
      } catch (erro) {
        avisarTexto(erro.message, "erro");
      }
    }

    function novoTexto() {
      et.aberto = null;
      et.sujo = false;
      definirCampo("");
      rotuloNome.textContent = "sem arquivo";
      fecharGaveta();
      avisarTexto("Arquivo novo. Salve para dar um nome.");
      campo.focus();
    }

    async function salvarTexto() {
      const nome = et.aberto ? et.aberto.caminho : "";
      if (!nome) { return salvarTextoComo(); }
      return gravarEm(nome);
    }

    async function salvarTextoComo() {
      const sugerido = et.aberto ? et.aberto.caminho : "novo.txt";
      const nome = window.prompt("Salvar como (dentro de Editor de texto):", sugerido);
      if (!nome) { return null; }
      return gravarEm(nome.trim());
    }

    async function gravarEm(rel) {
      try {
        const dados = await Atenas.enviar("/api/ed/gravar", {
          raiz: "editor",
          caminho: rel,
          conteudo: textoCampo(),
        });
        if (dados.erro) { avisarTexto(dados.erro, "erro"); return; }
        et.aberto = { raiz: "editor", caminho: dados.caminho, nome: dados.nome };
        et.sujo = false;
        rotuloNome.textContent = dados.nome;
        bSalvar.classList.add("ok");
        setTimeout(() => bSalvar.classList.remove("ok"), 1200);
        avisarTexto("gravado em Editor de texto/" + dados.caminho, "ok");
      } catch (erro) {
        avisarTexto(erro.message, "erro");
      }
    }

    async function mostrarFormatos() {
      if (et.gaveta && gaveta.dataset.modo === "formatos") { fecharGaveta(); return; }
      et.gaveta = true;
      gaveta.hidden = false;
      gaveta.dataset.modo = "formatos";
      trilha.textContent = "";
      trilha.appendChild(el("span", "", "Tipos que o editor abre"));
      lista.textContent = "";
      avisarTexto("Consultando o servidor…");
      try {
        const dados = await Atenas.pedir("/api/ed/formatos");
        if (dados.erro) { avisarTexto(dados.erro, "erro"); return; }
        const nuvem = el("div", "pd-et-tipos");
        for (const ext of dados.extensoes) { nuvem.appendChild(el("span", "pd-et-tipo", ext)); }
        lista.appendChild(nuvem);
        lista.appendChild(el("div", "pd-et-nota",
          "Arquivo sem extensão também abre. Limite de " + dados.limite_kb + " KB por arquivo."));
        lista.appendChild(el("div", "pd-et-nota",
          "O resto (imagem, áudio, compactado) não abre — na gaveta aparecem apagados."));
        avisarTexto("São " + dados.extensoes.length + " extensões.");
      } catch (erro) {
        avisarTexto(erro.message, "erro");
      }
    }

    /* ---- eventos ---- */
    campo.addEventListener("input", () => {
      et.sujo = true;
      pintarNumeros();
    });
    campo.addEventListener("scroll", sincronizarRolagem);
    campo.addEventListener("keydown", (evento) => {
      if (evento.key === "Tab") {
        evento.preventDefault();
        const inicio = campo.selectionStart;
        campo.setRangeText("  ", inicio, campo.selectionEnd, "end");
        pintarNumeros();
      } else if ((evento.ctrlKey || evento.metaKey) && evento.key.toLowerCase() === "s") {
        evento.preventDefault();
        salvarTexto();
      } else if ((evento.ctrlKey || evento.metaKey) && evento.key.toLowerCase() === "j") {
        evento.preventDefault();
        et.quebra = !et.quebra;
        aplicarQuebra();
      }
    });

    carregarPreferencias();
    pintarNumeros();
    return painel;
  }

  function botaoEt(rotulo, dica, acao, extra) {
    const botao = el("button", "pd-et-b" + (extra ? " " + extra : ""));
    botao.type = "button";
    botao.title = dica || rotulo;
    botao.appendChild(el("span", "", rotulo));
    botao.addEventListener("click", acao);
    return botao;
  }

  function botaoAcao(extra, rotulo, dica) {
    const botao = el("button", "pd-acao" + (extra ? " " + extra : ""));
    botao.type = "button";
    botao.title = dica || rotulo;
    botao.append(icone(extra === "limpar" ? "lixeira" : extra === "salvar" ? "certo" : "ferramenta"));
    botao.appendChild(el("span", "", rotulo));
    return botao;
  }

  /* ---------------- abas ---------------- */

  function abrirJanela(id) {
    trocarAba(id);
    document.documentElement.classList.add("pd-janela");
    fecharCapsula();
  }

  function fecharJanela() {
    document.documentElement.classList.remove("pd-janela");

  }

  function trocarAba(id) {
    estado.aba = id;
    guardarEstado();
    if (!corpo) { return; }
    for (const botao of corpo.querySelectorAll(".pd-aba")) {
      const ativa = botao.dataset.aba === id;
      botao.classList.toggle("ativa", ativa);
      botao.setAttribute("aria-selected", String(ativa));
    }
    for (const painel of corpo.querySelectorAll(".pd-painel")) {
      painel.classList.toggle("ativa", painel.dataset.painel === id);
    }
    for (const item of capsula ? capsula.querySelectorAll(".pd-capsula-item") : []) {
      item.classList.toggle("ativa", item.dataset.aba === id);
    }
    if (id === "raiz") { carregarLista(); }
    if (id === "html") { pintarHtml(); }
  }

  /* ---------------- círculo flutuante + cápsula ---------------- */
  // Mesmo gesto do UruChat: o círculo anda pela tela, dorme na borda e abre
  // a cápsula com as três abas. 1º toque acorda; 2º abre.

  const MARGEM = 8;   // respiro quando o círculo está solto
  const DORME = 34;   // a que distância da borda ele deita
  const TOQUE = 8;    // abaixo disso é toque, não arrasto

  let pos = { x: 0, y: 0 };
  let lado = null;
  let dormindo = false;
  let aberta = false;

  function tela() {
    return { w: window.innerWidth, h: window.innerHeight };
  }

  function med() {
    return { w: gatilho.offsetWidth || 52, h: gatilho.offsetHeight || 52 };
  }

  // Sem memória no navegador: nasce e volta sempre dormindo no canto
  // inferior direito da tela ATUAL — girar a tela não o joga para fora.
  function cantoInferiorDireito() {
    const t = tela();
    const m = med();
    pos.x = t.w - m.w * 0.5;
    pos.y = t.h - m.h - MARGEM;
    dormindo = true;
    lado = "dir";
  }

  function aplicar() {
    gatilho.style.left = pos.x + "px";
    gatilho.style.top = pos.y + "px";
    gatilho.style.right = "auto";
    gatilho.style.bottom = "auto";
    gatilho.classList.add("pos");
    gatilho.classList.toggle("dormindo", dormindo);
    gatilho.title = dormindo ? "Toque para acordar" : "Área de trabalho";
  }

  function limitar() {
    const t = tela();
    const m = med();
    pos.x = Math.max(-m.w / 2, Math.min(pos.x, t.w - m.w / 2));
    pos.y = Math.max(MARGEM, Math.min(pos.y, t.h - m.h - MARGEM));
  }

  function deitar(l) {
    const t = tela();
    const m = med();
    dormindo = true;
    lado = l;
    pos.x = (l === "esq") ? (-m.w * 0.5) : (t.w - m.w * 0.5);
    pos.y = Math.max(MARGEM, Math.min(pos.y, t.h - m.h - MARGEM));
    aplicar();
  }

  // Soltou o dedo: perto de uma lateral, deita; senão fica solto.
  function encaixar() {
    const t = tela();
    const m = med();
    const centro = pos.x + m.w / 2;
    if (centro < DORME) { deitar("esq"); }
    else if (t.w - centro < DORME) { deitar("dir"); }
    else { dormindo = false; lado = null; limitar(); aplicar(); }
  }

  function acordar() {
    const t = tela();
    const m = med();
    if (!dormindo) { return; }
    pos.x = (lado === "esq") ? MARGEM : (t.w - m.w - MARGEM);
    dormindo = false;
    lado = null;
    aplicar();
  }

  function montarCapsula() {
    if (capsula) { return capsula; }
    capsula = el("div", "pd-capsula");
    capsula.setAttribute("role", "toolbar");
    capsula.setAttribute("aria-label", "Painel direito");
    for (const aba of ABAS) {
      const botao = el("button", "pd-capsula-item");
      botao.type = "button";
      botao.dataset.aba = aba.id;
      botao.title = aba.rotulo;
      botao.append(icone(aba.icone));
      botao.appendChild(el("span", "pd-capsula-rot", aba.rotulo));
      botao.addEventListener("click", (evento) => {
        evento.stopPropagation();
        abrirJanela(aba.id);
      });
      capsula.appendChild(botao);
    }
    document.body.appendChild(capsula);
    return capsula;
  }

  function posicionarCapsula() {
    if (!capsula) { return; }
    const r = gatilho.getBoundingClientRect();
    const cw = capsula.offsetWidth || 150;
    const ch = capsula.offsetHeight || 54;
    const t = tela();
    const centro = r.left + r.width / 2;
    // Deitada, crescendo para dentro da tela: à esquerda do círculo quando
    // ele está na metade direita, à direita quando está na metade esquerda.
    const esq = (centro > t.w / 2);
    let left = esq ? (r.left - cw - 10) : (r.right + 10);
    if (left < MARGEM) { left = r.right + 10; }
    if (left + cw > t.w - MARGEM) { left = r.left - cw - 10; }
    left = Math.max(MARGEM, Math.min(left, t.w - cw - MARGEM));
    const top = Math.max(MARGEM, Math.min(r.top + r.height / 2 - ch / 2, t.h - ch - MARGEM));
    capsula.style.left = left + "px";
    capsula.style.top = top + "px";
  }

  function atualizarAtiva() {
    if (!capsula) { return; }
    for (const botao of capsula.querySelectorAll(".pd-capsula-item")) {
      botao.classList.toggle("ativa", botao.dataset.aba === estado.aba);
    }
  }

  function abrirCapsula() {
    montarCapsula();
    atualizarAtiva();
    posicionarCapsula();
    capsula.classList.add("on");
    aberta = true;
  }

  function fecharCapsula() {
    if (!capsula) { return; }
    capsula.classList.remove("on");
    aberta = false;
  }

  function alternarCapsula() {
    if (aberta) { fecharCapsula(); } else { abrirCapsula(); }
  }

  function tocar() {
    if (dormindo) { acordar(); return; }   // 1º toque só acorda
    alternarCapsula();
  }

  function montarFab() {
    gatilho = el("button", "pd-fab");
    gatilho.type = "button";
    gatilho.title = "Área de trabalho";
    gatilho.setAttribute("aria-label", "Área de trabalho");
    gatilho.append(icone("ferramenta"));

    cantoInferiorDireito();
    aplicar();

    gatilho.addEventListener("pointerdown", (evento) => {
      if (evento.button > 0) { return; }
      evento.preventDefault();
      const m = med();
      const x0 = evento.clientX;
      const y0 = evento.clientY;
      const p0 = { x: pos.x, y: pos.y };
      const pid = evento.pointerId;
      let indo = false;
      try { gatilho.setPointerCapture(pid); } catch (erro) { /* sem captura */ }

      function mover(e) {
        if (e.pointerId !== pid) { return; }
        const dx = e.clientX - x0;
        const dy = e.clientY - y0;
        if (!indo) {
          if (Math.abs(dx) + Math.abs(dy) < TOQUE) { return; }
          indo = true;
          dormindo = false;
          lado = null;
          gatilho.classList.add("arrastando");
          gatilho.classList.remove("dormindo");
          fecharCapsula();
        }
        const t = tela();
        pos.x = Math.max(-m.w / 2, Math.min(p0.x + dx, t.w - m.w / 2));
        pos.y = Math.max(MARGEM, Math.min(p0.y + dy, t.h - m.h - MARGEM));
        aplicar();
      }

      function soltar(e) {
        if (e.pointerId !== pid) { return; }
        desligar();
        gatilho.classList.remove("arrastando");
        if (indo) { encaixar(); } else { tocar(); }
      }

      function cancelar(e) {
        if (e.pointerId !== pid) { return; }
        desligar();
        gatilho.classList.remove("arrastando");
        pos.x = p0.x;
        pos.y = p0.y;
        aplicar();
      }

      function desligar() {
        gatilho.removeEventListener("pointermove", mover);
        gatilho.removeEventListener("pointerup", soltar);
        gatilho.removeEventListener("pointercancel", cancelar);
      }

      gatilho.addEventListener("pointermove", mover);
      gatilho.addEventListener("pointerup", soltar);
      gatilho.addEventListener("pointercancel", cancelar);
    });

    // Tocar fora fecha o menu de contexto.
    document.addEventListener("pointerdown", (evento) => {
      if (!menu) { return; }
      if (menu.contains(evento.target)) { return; }
      fecharMenu();
    }, true);

    // Tocar fora fecha a cápsula (inclusive ao começar outro arrasto).
    document.addEventListener("pointerdown", (evento) => {
      if (!aberta) { return; }
      if (capsula && (capsula.contains(evento.target) || gatilho.contains(evento.target))) { return; }
      fecharCapsula();
    }, true);

    // Girar a tela: o círculo volta para o canto da tela atual.
    window.addEventListener("resize", () => {
      if (dormindo) { cantoInferiorDireito(); aplicar(); }
      else { limitar(); aplicar(); }
      if (aberta) { posicionarCapsula(); }
    });

    document.addEventListener("keydown", (evento) => {
      if (evento.key === "Escape") { fecharJanela(); }
      if (evento.altKey && estado.aba === "raiz" && !evento.ctrlKey && !evento.metaKey) {
        if (evento.key === "ArrowLeft") { evento.preventDefault(); aplicarTrilha(-1); }
        if (evento.key === "ArrowRight") { evento.preventDefault(); aplicarTrilha(1); }
      }
    });

    document.body.appendChild(gatilho);
  }

  /* ---------------- montagem ---------------- */

  function montar() {
    if (montado) { return; }
    const alvo = document.getElementById("painel-direita");
    if (!alvo) { return; }
    // paineis.js monta o botão de recolher, o .lateral-corpo e a alça de
    // arrasto dentro do aside. O conteúdo entra no corpo, nunca no aside:
    // limpar o aside apagaria o recolher e o redimensionar.
    const corpoPainel = alvo.querySelector(".lateral-corpo");
    if (!corpoPainel) {
      // paineis.js ainda não montou o corpo: tenta de novo no próximo quadro.
      setTimeout(montar, 50);
      return;
    }
    montado = true;
    lerEstado();
    hist.pilha = [{ camada: estado.camada, dir: estado.dir }];
    hist.pos = 0;

    corpo = corpoPainel;
    corpo.classList.add("pd");
    corpo.textContent = "";

    const cab = el("div", "pd-cab");
    const abas = el("div", "pd-abas");
    abas.setAttribute("role", "tablist");
    for (const aba of ABAS) {
      const botao = el("button", "pd-aba");
      botao.type = "button";
      botao.dataset.aba = aba.id;
      botao.setAttribute("role", "tab");
      botao.title = aba.rotulo;
      botao.append(icone(aba.icone), el("span", "", aba.rotulo));
      botao.addEventListener("click", () => trocarAba(aba.id));
      abas.appendChild(botao);
    }
    cab.appendChild(abas);

    // X do modo janela: só aparece quando o painel ocupa a tela toda
    const fechar = el("button", "pd-fechar");
    fechar.type = "button";
    fechar.title = "Fechar a tela cheia";
    fechar.setAttribute("aria-label", "Fechar a tela cheia");
    fechar.append(icone("errado"));
    fechar.addEventListener("click", fecharJanela);
    cab.appendChild(fechar);

    const area = el("div", "pd-corpo");
    area.append(montarRaiz(), montarHtml(), montarTexto());
    corpo.append(cab, area);

    montarFab();
    trocarAba(estado.aba);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", montar);
  } else {
    montar();
  }

  return { montar, trocarAba, carregarLista };
})();
