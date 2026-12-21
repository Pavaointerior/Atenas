"use strict";

// Tela de Configurações: provedores. Agentes e regras ficam em agentes.html.
// Toda validação de verdade fica no backend; aqui só se mostra o erro dele.

const q = (id) => document.getElementById(id);
let provedores = [];
let editandoProv = "";

// O estado é só classe: a cor fica no CSS, nada de style inline.
function aviso(elemento, texto, erro) {
  elemento.textContent = texto || "";
  elemento.className = "status" + (texto ? (erro ? " erro" : " ok") : "");
}

/* ---------------- provedores ---------------- */

function modeloDe(provedor) {
  return provedor.modelos || [];
}

function renderProvedores() {
  // Sem provedor, quem avisa é o #provVazio da faixa (o hidden é dele).
  const caixa = q("provItens");
  caixa.textContent = "";
  for (const provedor of provedores) {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "cfg-prov" + (provedor.id === editandoProv ? " ativo" : "");
    const nome = document.createElement("span");
    nome.className = "cfg-prov-nome";
    nome.textContent = provedor.nome;
    const info = document.createElement("span");
    info.className = "cfg-prov-info";
    const quantidade = modeloDe(provedor).length;
    info.textContent = (provedor.tipo === "anthropic" ? "Anthropic" : "Compatível com OpenAI")
      + " · " + quantidade + (quantidade === 1 ? " modelo" : " modelos")
      + (provedor.tem_chave ? "" : " · sem chave");
    botao.append(nome, info);
    botao.addEventListener("click", () => editarProvedor(provedor.id));
    caixa.appendChild(botao);
  }
}

function ajustarTipo() {
  const anthropic = q("pTipo").value === "anthropic";
  q("linPensamento").querySelector("label") || null;
  q("linPensamento").firstChild.textContent = anthropic ? "Mostrar raciocínio (Claude)" : "Raciocínio";
  q("pPensamento").options[0].text = anthropic ? "Mostrar" : "Ligado";
  q("pPensamento").options[1].text = anthropic ? "Esconder" : "Desligado";
  q("linFormato").hidden = anthropic;
  q("linTemperatura").hidden = anthropic;
  q("pUrl").placeholder = anthropic
    ? "Vazio usa o padrão da Anthropic"
    : "Endereço base da API";
}

function editarProvedor(ident) {
  editandoProv = ident;
  const provedor = provedores.find((p) => p.id === ident) || null;
  q("pNome").value = provedor ? provedor.nome : "";
  q("pTipo").value = provedor ? provedor.tipo : "openai";
  q("pUrl").value = provedor ? provedor.url || "" : "";
  q("pChave").value = "";
  q("pChave").placeholder = provedor && provedor.tem_chave ? "Chave guardada" : "Cole a chave da API";
  q("pModelos").value = provedor ? modeloDe(provedor).join("\n") : "";
  q("pMaxTokens").value = provedor ? provedor.max_tokens : 8192;
  q("pContexto").value = provedor ? provedor.contexto : 128000;
  q("pPensamento").value = provedor && provedor.pensamento === false ? "0" : "1";
  q("pFormato").value = provedor && provedor.formato_pensamento ? provedor.formato_pensamento : "nenhum";
  q("pTemperatura").value =
    provedor && provedor.temperatura !== null && provedor.temperatura !== undefined
      ? provedor.temperatura : "";
  q("pStream").value = provedor && provedor.stream === true ? "1"
    : (provedor && provedor.stream === false ? "0" : "");
  q("pRemover").hidden = !provedor;
  q("provCampos").hidden = false;
  q("provVazio").hidden = true;
  ajustarTipo();
  aviso(q("pStatus"), "");
  renderProvedores();
}

async function carregarProvedores() {
  try {
    const dados = await Atenas.pedir("/api/provedores");
    provedores = dados.provedores || [];
    if (editandoProv && !provedores.some((p) => p.id === editandoProv)) { editandoProv = ""; }
    renderProvedores();
    if (editandoProv) { editarProvedor(editandoProv); }
    else if (provedores.length) { editarProvedor(provedores[0].id); }
    return dados;
  } catch (erro) {
    aviso(q("pStatus"), erro.message, true);
    return { provedores: [] };
  }
}

async function salvarProvedor() {
  const corpo = {
    acao: "salvar",
    id: editandoProv || "",
    nome: q("pNome").value,
    tipo: q("pTipo").value,
    url: q("pUrl").value,
    modelos: q("pModelos").value,
    max_tokens: q("pMaxTokens").value,
    contexto: q("pContexto").value,
    pensamento: q("pPensamento").value === "1",
    formato_pensamento: q("pFormato").value,
    temperatura: q("pTemperatura").value,
    stream: q("pStream").value === "" ? null : q("pStream").value === "1",
  };
  const chave = q("pChave").value.trim();
  if (chave) { corpo.chave = chave; }
  aviso(q("pStatus"), "salvando…");
  try {
    const dados = await Atenas.enviar("/api/provedores", corpo);
    provedores = dados.provedores || [];
    if (!editandoProv) {
      const achado = provedores.filter((p) => p.nome === corpo.nome.trim());
      editandoProv = achado.length ? achado[achado.length - 1].id : "";
    }
    if (editandoProv) { editarProvedor(editandoProv); }
    aviso(q("pStatus"), "salvo");
    renderProvedores();
  } catch (erro) {
    aviso(q("pStatus"), erro.message, true);
  }
}

async function removerProvedor() {
  const provedor = provedores.find((p) => p.id === editandoProv);
  if (!provedor) { return; }
  try {
    const dados = await Atenas.enviar("/api/provedores", { acao: "remover", id: provedor.id });
    provedores = dados.provedores || [];
    editandoProv = "";
    q("provCampos").hidden = true;
    q("provVazio").hidden = false;
    renderProvedores();
    aviso(q("pStatus"), "");
  } catch (erro) {
    aviso(q("pStatus"), erro.message, true);
  }
}

async function descobrirModelos() {
  if (!editandoProv) {
    aviso(q("pStatus"), "salve o provedor antes de descobrir modelos", true);
    return;
  }
  aviso(q("pStatus"), "consultando o provedor…");
  try {
    const dados = await Atenas.enviar("/api/provedores/descobrir", { id: editandoProv });
    if (!dados.ok) { aviso(q("pStatus"), dados.mensagem, true); return; }
    q("pModelos").value = dados.modelos.join("\n");
    aviso(q("pStatus"), dados.modelos.length + " modelos — clique em Salvar");
  } catch (erro) {
    aviso(q("pStatus"), erro.message, true);
  }
}

q("pTipo").addEventListener("change", ajustarTipo);
q("provNovo").addEventListener("click", () => { editarProvedor(""); q("pNome").focus(); });
q("pSalvar").addEventListener("click", salvarProvedor);
q("pRemover").addEventListener("click", removerProvedor);
q("pDescobrir").addEventListener("click", descobrirModelos);

/* ---------------- início ---------------- */

(async () => {
  await carregarProvedores();
})();


/* ---------------- teste real do provedor ---------------- */

// Cada etapa do teste vira uma linha com ícone; a sugestão, uma dica no pé.
function linhaEtapa(ok, titulo, detalhe) {
  const linha = document.createElement("div");
  linha.className = "etapa" + (ok ? "" : " falhou");
  const texto = document.createElement("div");
  const nome = document.createElement("b");
  nome.textContent = titulo;
  texto.appendChild(nome);
  if (detalhe) {
    const resto = document.createElement("span");
    resto.className = "etapa-detalhe";
    resto.textContent = " — " + detalhe;
    texto.appendChild(resto);
  }
  linha.append(AtenasIcone.criar(ok ? "certo" : "errado"), texto);
  return linha;
}

function mostrarTeste(dados) {
  const caixa = q("pTeste");
  const corpo = q("pTesteCorpo");
  const etapas = dados.etapas || [];
  caixa.hidden = false;
  caixa.open = true;
  caixa.className = "cfg-teste" + (dados.ok ? "" : " erro");
  corpo.textContent = "";
  for (const etapa of etapas) {
    corpo.appendChild(linhaEtapa(etapa.ok, etapa.etapa, etapa.detalhe));
  }
  if (dados.sugestao) {
    const dica = document.createElement("p");
    dica.className = "etapa-dica";
    dica.textContent = dados.sugestao;
    corpo.appendChild(dica);
  }
  if (!etapas.length) {
    corpo.appendChild(linhaEtapa(dados.ok, dados.ok ? "teste ok" : "o teste falhou", ""));
  }
}

async function testarProvedor() {
  if (!editandoProv) {
    aviso(q("pStatus"), "salve o provedor antes de testar", true);
    return;
  }
  aviso(q("pStatus"), "testando…");
  q("pTeste").hidden = true;
  try {
    const dados = await Atenas.enviar("/api/provedores/testar", {
      id: editandoProv, modelo: "",
    });
    mostrarTeste(dados);
    aviso(q("pStatus"), dados.ok ? "teste ok" : "o teste falhou — veja o detalhe", !dados.ok);
  } catch (erro) {
    const caixa = q("pTeste");
    const corpo = q("pTesteCorpo");
    caixa.hidden = false;
    caixa.open = true;
    caixa.className = "cfg-teste erro";
    corpo.textContent = "";
    corpo.appendChild(linhaEtapa(false, "falhou ao testar", erro.message));
    aviso(q("pStatus"), "erro", true);
  }
}

q("pTestar").addEventListener("click", testarProvedor);
