"use strict";

const elSessoes = document.getElementById("sessoes");
const elAgentes = document.getElementById("agentes");
const elConversa = document.getElementById("conversa");
const elMensagem = document.getElementById("mensagem");
const elEnviar = document.getElementById("enviar");
const elStatus = document.getElementById("status");
let sessaoAtual = "";
let enviando = false;

function bolha(papel, texto) {
  const caixa = document.createElement("div");
  caixa.className = "msg " + papel;
  const corpo = document.createElement("div");
  corpo.className = "texto";
  corpo.textContent = texto;
  caixa.appendChild(corpo);
  elConversa.appendChild(caixa);
  elConversa.scrollTop = elConversa.scrollHeight;
  return caixa;
}

function nota(rotulo, texto) {
  const caixa = document.createElement("div");
  caixa.className = "msg ferramenta";
  const corpo = document.createElement("div");
  corpo.className = "texto";
  corpo.textContent = rotulo + (texto ? " · " + texto : "");
  caixa.appendChild(corpo);
  elConversa.appendChild(caixa);
  elConversa.scrollTop = elConversa.scrollHeight;
  return caixa;
}

function limparConversa() {
  elConversa.textContent = "";
}

function desenhar(mensagens) {
  limparConversa();
  for (const m of mensagens) {
    if (m.role === "user") { bolha("user", m.content || ""); }
    else if (m.role === "assistant") { bolha("assistant", m.content || "(sem texto)"); }
    else if (m.role === "tool") { nota("ferramenta", String(m.content || "").slice(0, 160)); }
  }
  if (!mensagens.length) {
    const aviso = document.createElement("p");
    aviso.className = "aviso";
    aviso.textContent = "Sem mensagens nesta conversa.";
    elConversa.appendChild(aviso);
  }
}

async function carregarSessoes(selecionar) {
  let lista = await Atenas.pedir("/api/sessoes");
  if (!lista.sessoes.length) {
    const criada = await Atenas.enviar("/api/sessoes", {});
    lista = { sessoes: [criada] };
  }
  elSessoes.textContent = "";
  for (const s of lista.sessoes) {
    const opcao = document.createElement("option");
    opcao.value = s.id;
    opcao.textContent = s.titulo || s.id;
    elSessoes.appendChild(opcao);
  }
  const alvo = selecionar || (lista.sessoes[0] && lista.sessoes[0].id);
  if (alvo) { elSessoes.value = alvo; sessaoAtual = alvo; await abrirSessao(alvo); }
  return lista.sessoes;
}

async function abrirSessao(id) {
  sessaoAtual = id;
  try {
    const dados = await Atenas.pedir("/api/sessao?id=" + encodeURIComponent(id));
    desenhar(dados.mensagens);
  } catch (erro) {
    Atenas.status(elStatus, erro.message, "erro");
  }
}

async function nova() {
  try {
    const dados = await Atenas.enviar("/api/sessoes", {});
    sessaoAtual = dados.id;
    await carregarSessoes(dados.id);
    elMensagem.focus();
  } catch (erro) { Atenas.status(elStatus, erro.message, "erro"); }
}

function lerEventos(bloco, aoEvento) {
  for (const linha of bloco.split("\n")) {
    if (!linha.startsWith("data: ")) { continue; }
    try { aoEvento(JSON.parse(linha.slice(6))); } catch (e) { /* ignora */ }
  }
}

async function enviar() {
  const texto = elMensagem.value.trim();
  if (!texto || enviando) { return; }
  if (!sessaoAtual) { await nova(); }
  enviando = true;
  elEnviar.disabled = true;
  elMensagem.value = "";
  bolha("user", texto);
  const resposta = bolha("assistant", "");
  const corpo = resposta.querySelector(".texto");
  let acumulado = "";
  let erroRecebido = "";

  try {
    const pedido = await fetch("/api/chat", {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mensagem: texto, sessao: sessaoAtual,
                             agente: elAgentes.value || "" }),
    });
    if (!pedido.ok) { throw new Error("HTTP " + pedido.status); }
    const leitor = pedido.body.getReader();
    const decodificador = new TextDecoder();
    let restante = "";
    while (true) {
      const { value, done } = await leitor.read();
      if (done) { break; }
      restante += decodificador.decode(value, { stream: true });
      const blocos = restante.split("\n\n");
      restante = blocos.pop();
      for (const bloco of blocos) {
        lerEventos(bloco, (evento) => {
          if (evento.tipo === "delta") {
            acumulado += evento.texto;
            corpo.textContent = acumulado;
            elConversa.scrollTop = elConversa.scrollHeight;
          } else if (evento.tipo === "chamada") {
            nota("chamando " + evento.nome, evento.argumentos);
          } else if (evento.tipo === "resultado") {
            nota("resultado de " + evento.nome, evento.resultado);
          } else if (evento.tipo === "erro") {
            erroRecebido = evento.mensagem;
            Atenas.status(elStatus, evento.mensagem, "erro");
            nota("erro do provedor", evento.mensagem);
          }
        });
      }
    }
    if (erroRecebido) {
      corpo.textContent = "erro: " + erroRecebido;
      resposta.className = "msg assistente erro";
    } else if (!acumulado) {
      corpo.textContent = "(o provedor respondeu sem texto)";
    }
    Atenas.status(elStatus, "pronto", "ok");
  } catch (erro) {
    Atenas.status(elStatus, erro.message, "erro");
    corpo.textContent = acumulado || "(falhou)";
  } finally {
    enviando = false;
    elEnviar.disabled = false;
    elMensagem.focus();
  }
}

document.getElementById("nova").addEventListener("click", nova);
document.getElementById("limpar").addEventListener("click", async () => {
  try { await Atenas.enviar("/api/sessao", { id: sessaoAtual, acao: "limpar" }); await abrirSessao(sessaoAtual); }
  catch (erro) { Atenas.status(elStatus, erro.message, "erro"); }
});
document.getElementById("apagar").addEventListener("click", async () => {
  try { await Atenas.enviar("/api/sessao/apagar", { id: sessaoAtual }); await carregarSessoes(); }
  catch (erro) { Atenas.status(elStatus, erro.message, "erro"); }
});
elSessoes.addEventListener("change", () => abrirSessao(elSessoes.value));
elEnviar.addEventListener("click", enviar);
elMensagem.addEventListener("keydown", (evento) => {
  if (evento.key === "Enter" && !evento.shiftKey) { evento.preventDefault(); enviar(); }
});

async function carregarAgentesLista() {
  try {
    const dados = await Atenas.pedir("/api/agentes");
    elAgentes.textContent = "";
    const semAgente = document.createElement("option");
    semAgente.value = "";
    semAgente.textContent = "sem agente";
    elAgentes.appendChild(semAgente);
    for (const agente of dados.agentes || []) {
      const opcao = document.createElement("option");
      opcao.value = agente.id;
      opcao.textContent = agente.nome;
      elAgentes.appendChild(opcao);
    }
  } catch (erro) { Atenas.status(elStatus, erro.message, "erro"); }
}

carregarAgentesLista().then(carregarSessoes)
  .catch((erro) => Atenas.status(elStatus, erro.message, "erro"));
