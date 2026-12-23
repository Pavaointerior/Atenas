"use strict";

// Desenho da conversa: bolhas, raciocínio, execuções e texto formatado.
// O histórico vem do servidor (`mensagens.jsonl`) e o andamento vem do job;
// os dois entram por aqui, para a tela ter uma única forma de desenhar.
const AtenasMensagens = (() => {
  let lista = null;
  let bloco = null;
  let grupoPassos = null;
  let grupoCorpo = null;
  let grupoContador = null;
  let passoAtual = null;
  const vivo = { raciocinio: null, passo: null, texto: null };

  function usar(elemento) {
    lista = elemento;
  }

  function novoGrupo() {
    grupoPassos = null;
    grupoCorpo = null;
    grupoContador = null;
    passoAtual = null;
  }

  function novoBloco() {
    bloco = null;
    novoGrupo();
  }

  // Último bloco do agente desenhado: é onde o selo do tempo entra quando a
  // resposta não chegou a abrir um bloco novo (erro cedo, por exemplo).
  function ultimoBloco() {
    if (bloco) { return bloco; }
    if (!lista) { return null; }
    const todos = lista.querySelectorAll(".msg.assistant");
    return todos.length ? todos[todos.length - 1] : null;
  }

  function limpar() {
    if (lista) { lista.textContent = ""; }
    vivoLimpar();
    novoBloco();
  }

  // ---------- bolhas ----------

  function blocoAgente() {
    if (!bloco) {
      bloco = document.createElement("div");
      bloco.className = "msg assistant";
      if (lista) { lista.appendChild(bloco); }
    }
    return bloco;
  }

  function usuario(textoOriginal, anexos) {
    novoBloco();
    vivoLimpar();
    const caixa = document.createElement("div");
    caixa.className = "msg user";
    // Os anexos ficam fora do balão (que é só o .texto), em cima dele.
    // `const` de outro script não vira propriedade de window: testar o nome.
    if (typeof AtenasAnexos !== "undefined") { AtenasAnexos.desenharNaFala(caixa, anexos); }
    // Foto sem legenda não ganha um balão vazio.
    if (textoOriginal || !caixa.children.length) {
      const corpo = document.createElement("div");
      corpo.className = "texto";
      corpo.textContent = textoOriginal || "";
      caixa.appendChild(corpo);
    }
    if (lista) { lista.appendChild(caixa); }
    return caixa;
  }

  function aviso(texto) {
    const paragrafo = document.createElement("p");
    paragrafo.className = "aviso";
    paragrafo.textContent = texto;
    if (lista) { lista.appendChild(paragrafo); }
  }

  function erro(mensagem) {
    const caixa = blocoAgente();
    const corpo = document.createElement("div");
    corpo.className = "texto erro";
    corpo.textContent = "erro: " + mensagem;
    caixa.appendChild(corpo);
    novoBloco();
  }

  // ---------- pedaços do turno ----------

  function raciocinio(conteudo, manterVivo) {
    if (!conteudo) { return null; }
    if (!manterVivo) { vivoLimpar(); }
    const caixa = document.createElement("details");
    caixa.className = "pens";
    const resumo = document.createElement("summary");
    resumo.append(AtenasIcone.criar("seta", "seta"),
                  AtenasIcone.criar("pensar"),
                  document.createTextNode("Raciocínio"));
    const corpo = document.createElement("div");
    corpo.className = "corpo";
    corpo.textContent = conteudo;
    caixa.append(resumo, corpo);
    blocoAgente().appendChild(caixa);
    return corpo;
  }

  function grupo() {
    if (!grupoPassos) {
      grupoPassos = document.createElement("details");
      grupoPassos.className = "passos";
      grupoContador = document.createElement("span");
      const resumo = document.createElement("summary");
      resumo.append(AtenasIcone.criar("seta", "seta"),
                    AtenasIcone.criar("ferramenta"), grupoContador);
      grupoCorpo = document.createElement("div");
      grupoCorpo.className = "passos-corpo";
      grupoPassos.append(resumo, grupoCorpo);
      blocoAgente().appendChild(grupoPassos);
    }
    return grupoCorpo;
  }

  function resumir(nome, argumentos) {
    let dados = null;
    try { dados = JSON.parse(argumentos || "{}"); } catch (erroDeJson) { dados = null; }
    let alvo = "";
    if (dados && typeof dados === "object") {
      alvo = [dados.cmd, dados.caminho, dados.dir, dados.nome].filter(Boolean).join(" · ");
    } else {
      alvo = String(argumentos || "");
    }
    const texto = alvo ? (nome || "ferramenta") + "(" + alvo + ")" : (nome || "ferramenta");
    return texto.length > 74 ? texto.slice(0, 73) + "…" : texto;
  }

  // Devolve o <pre> da saída, para o resultado chegar depois.
  function passo(nome, argumentos, saida, ident) {
    vivoLimpar();
    const corpo = grupo();
    const item = document.createElement("details");
    item.className = "passo";
    if (ident) { item.dataset.id = String(ident); }
    const resumo = document.createElement("summary");
    const linha = document.createElement("span");
    linha.textContent = "Executou ";
    const alvo = document.createElement("code");
    alvo.textContent = resumir(nome, argumentos);
    linha.appendChild(alvo);
    resumo.append(AtenasIcone.criar("seta", "seta"),
                  AtenasIcone.criar("ferramenta"), linha);
    const pre = document.createElement("pre");
    pre.className = "passo-saida";
    pre.hidden = true;
    item.append(resumo, pre);
    corpo.appendChild(item);
    const total = corpo.children.length;
    grupoContador.textContent = total === 1 ? "1 execução" : total + " execuções";
    if (saida) {
      pre.hidden = false;
      pre.textContent = saida;
    }
    passoAtual = pre;
    return pre;
  }

  // O resultado entra no passo que o pediu. Com id, casa pelo id; sem id, usa
  // o último passo ainda sem saída — nunca um passo já preenchido.
  function resultado(saida, ident) {
    let alvo = passoAtual;
    if (ident) {
      const achado = lista && lista.querySelector(
        '.passo[data-id="' + String(ident).replace(/"/g, '\\"') + '"]');
      if (achado) { alvo = achado.querySelector(".passo-saida"); }
    }
    if (!alvo) {
      const abertos = lista ? lista.querySelectorAll(".passo .passo-saida[hidden]") : [];
      alvo = abertos.length ? abertos[abertos.length - 1] : null;
    }
    if (!alvo) { return; }
    const texto = String(saida || "");
    alvo.hidden = !texto;
    alvo.textContent = texto;
    if (texto.startsWith('{"erro"')) {
      alvo.parentElement.classList.add("erro");
    }
    if (alvo === passoAtual) { passoAtual = null; }
  }

  function texto(conteudo, manterVivo) {
    if (!manterVivo) { vivoLimpar(); }
    const corpo = document.createElement("div");
    corpo.className = "texto";
    if (typeof window.formatarMarkdown !== "function" || !window.formatarMarkdown(corpo, conteudo)) { corpo.textContent = conteudo; }
    blocoAgente().appendChild(corpo);
    return corpo;
  }

  // ---------- andamento (job) ----------

  function vivoLimpar() {
    for (const chave of Object.keys(vivo)) {
      if (vivo[chave]) {
        vivo[chave].remove();
        vivo[chave] = null;
      }
    }
  }

  function textoVivo() {
    const corpo = texto("", true);
    corpo.classList.add("vivo");
    return corpo;
  }

  function passoVivo(andamento) {
    if (vivo.texto) { vivo.texto.remove(); vivo.texto = null; }
    const item = document.createElement("details");
    item.className = "passo vivo";
    const resumo = document.createElement("summary");
    const linha = document.createElement("span");
    linha.textContent = "Executou ";
    const alvo = document.createElement("code");
    alvo.textContent = resumir(andamento.ferramenta, andamento.args);
    linha.appendChild(alvo);
    resumo.append(AtenasIcone.criar("seta", "seta"),
                  AtenasIcone.criar("ferramenta"), linha);
    const saida = document.createElement("pre");
    saida.className = "passo-saida";
    saida.hidden = true;
    item.append(resumo, saida);
    blocoAgente().appendChild(item);
    return item;
  }

  function vivos(job) {
    const pensado = job.parcial_r || "";
    if (!pensado) {
      if (vivo.raciocinio) { vivo.raciocinio.remove(); vivo.raciocinio = null; }
    } else if (!vivo.raciocinio) {
      vivo.raciocinio = raciocinio(pensado, true);
    } else if (vivo.raciocinio.textContent !== pensado) {
      vivo.raciocinio.textContent = pensado;
    }

    const andamento = job.parcial_p;
    if (!andamento) {
      if (vivo.passo) { vivo.passo.remove(); vivo.passo = null; }
    } else if (!vivo.passo) {
      vivo.passo = passoVivo(andamento);
    } else {
      const alvo = vivo.passo.querySelector("code");
      const rotulo = resumir(andamento.ferramenta, andamento.args);
      if (alvo && alvo.textContent !== rotulo) { alvo.textContent = rotulo; }
    }

    const parcial = job.parcial || "";
    if (!parcial) {
      if (vivo.texto) { vivo.texto.remove(); vivo.texto = null; }
    } else if (!vivo.texto) {
      vivo.texto = textoVivo();
      vivo.texto.textContent = parcial;
    } else if (vivo.texto.textContent !== parcial) {
      vivo.texto.textContent = parcial;
    }
  }

  // ---------- histórico e transcrição ----------

  function mostrar(item) {
    if (!item) { return; }
    if (item.role === "user") {
      usuario(item.content || "", item.anexos);
      return;
    }
    if (item.role === "raciocinio") {
      raciocinio(item.content || "");
      return;
    }
    if (item.role === "rodada") {
      novoGrupo();
      return;
    }
    if (item.role === "passo") {
      passo(item.ferramenta || "ferramenta", item.args || "", "", item.id);
      if (item.content) { resultado(item.content, item.id); }
      return;
    }
    if (item.role === "tool") {
      resultado(item.content || "", item.tool_call_id);
      return;
    }
    if (item.role === "assistant") {
      if (item.erro) { erro(item.erro); return; }
      if (item.content) { texto(item.content); }
      // O tempo do trecho vem do registro: o selo volta ao reabrir a conversa.
      if (item.duracao) { AtenasTempo.selar(blocoAgente(), item.duracao); }
    }
  }

  // O registro guarda a ordem real do turno (raciocínio, passos, falas). Aqui
  // só se abre bloco novo quando o turno do agente começa — nunca a cada
  // mensagem, senão o raciocínio e as execuções se separam do texto.
  function desenhar(mensagens) {
    limpar();
    let dentroDoTurno = false;
    for (const mensagem of mensagens || []) {
      if (mensagem.role === "user") {
        dentroDoTurno = false;
        mostrar(mensagem);
        continue;
      }
      if (!dentroDoTurno) {
        novoBloco();
        dentroDoTurno = true;
      }
      if (mensagem.role === "assistant" && mensagem.raciocinio) {
        raciocinio(mensagem.raciocinio);
      }
      if (mensagem.role === "assistant") {
        for (const chamada of mensagem.tool_calls || []) {
          const funcao = chamada.function || {};
          passo(funcao.name || "ferramenta", funcao.arguments || "", "", chamada.id);
        }
      }
      mostrar(mensagem);
    }
    if (!(mensagens || []).length) { aviso(""); }
  }

  return { usar, limpar, novoBloco, ultimoBloco, usuario, raciocinio,
           passo, resultado, texto, erro, aviso, desenhar, mostrar, vivos,
           vivoLimpar };
})();
