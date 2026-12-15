"use strict";

// Tela de Configurações com as duas abas do UruChat (sem Vozes).
// Toda validação de verdade fica no backend; aqui só se mostra o erro dele.

const q = (id) => document.getElementById(id);
let provedores = [];
let editandoProv = "";
let listaAgentes = [];
let editandoAg = "";
let listaProjetos = [];
let listaRegras = [];
let catalogoRegras = [];
let catalogoFerramentas = [];
let editandoReg = "";

// O estado é só classe: a cor fica no CSS, nada de style inline.
function aviso(elemento, texto, erro) {
  elemento.textContent = texto || "";
  elemento.className = "status" + (texto ? (erro ? " erro" : " ok") : "");
}

/* ---------------- abas ---------------- */

document.querySelectorAll(".cfg-aba").forEach((botao) => {
  botao.addEventListener("click", () => {
    document.querySelectorAll(".cfg-aba").forEach((outro) => {
      outro.classList.toggle("ativo", outro === botao);
    });
    const alvo = botao.dataset.aba;
    q("painel-provedores").hidden = alvo !== "provedores";
    q("painel-agentes").hidden = alvo !== "agentes";
    q("painel-regras").hidden = alvo !== "regras";
    q("painel-prompt").hidden = alvo !== "prompt";
    if (alvo === "agentes") { carregarAgentes(); }
    if (alvo === "regras") { carregarRegras(); }
    if (alvo === "prompt") { carregarPrompt(); }
  });
});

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

/* ---------------- agentes ---------------- */

function renderModelos() {
  const select = q("aModelo");
  select.textContent = "";
  const itens = [];
  for (const provedor of provedores) {
    for (const modelo of modeloDe(provedor)) {
      itens.push({ valor: provedor.id + "/" + modelo, rotulo: provedor.nome + " · " + modelo });
    }
  }
  if (!itens.length) {
    const vazia = document.createElement("option");
    vazia.value = "";
    vazia.textContent = "Nenhum modelo — salve um provedor com modelos";
    select.appendChild(vazia);
    return;
  }
  for (const item of itens) {
    const opcao = document.createElement("option");
    opcao.value = item.valor;
    opcao.textContent = item.rotulo;
    select.appendChild(opcao);
  }
}

function renderProjetos(marcados) {
  const caixa = q("aProjetos");
  caixa.textContent = "";
  if (!listaProjetos.length) {
    const dica = document.createElement("span");
    dica.className = "cfg-dica";
    dica.textContent = "Nenhum projeto no Workspace (crie uma pasta em workspace/).";
    caixa.appendChild(dica);
    return;
  }
  for (const nome of listaProjetos) {
    const rotulo = document.createElement("label");
    const caixa_ = document.createElement("input");
    caixa_.type = "checkbox";
    caixa_.value = nome;
    caixa_.checked = marcados.indexOf(nome) >= 0;
    const texto = document.createElement("span");
    texto.textContent = nome === "raiz" ? "raiz (todo o app)" : nome;
    rotulo.append(caixa_, texto);
    caixa.appendChild(rotulo);
  }
}

function renderAgentes() {
  // Sem agente, quem avisa é o #agVazio da faixa.
  const caixa = q("agItens");
  caixa.textContent = "";
  for (const agente of listaAgentes) {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "cfg-prov" + (agente.id === editandoAg ? " ativo" : "");
    const nome = document.createElement("span");
    nome.className = "cfg-prov-nome";
    nome.textContent = agente.nome;
    const info = document.createElement("span");
    info.className = "cfg-prov-info";
    const quantidade = (agente.projetos || []).length;
    info.textContent = "Modo " + agente.modo + " · " + quantidade +
      (quantidade === 1 ? " projeto" : " projetos");
    botao.append(nome, info);
    botao.addEventListener("click", () => editarAgente(agente.id));
    caixa.appendChild(botao);
  }
}

function contarIdentidade() {
  q("aContagem").textContent = q("aIdentidade").value.length + " caracteres";
}

function editarAgente(ident) {
  editandoAg = ident;
  const agente = listaAgentes.find((a) => a.id === ident) || null;
  renderModelos();
  q("aNome").value = agente ? agente.nome : "";
  q("aIdentidade").value = agente ? agente.identidade || "" : "";
  if (agente && agente.modelo) { q("aModelo").value = agente.modelo; }
  q("aModo").value = agente ? agente.modo : "minimo";
  renderProjetos(agente ? agente.projetos || [] : []);
  renderRegrasDoAgente(agente ? agente.regras || [] : []);
  q("aRemover").hidden = !agente;
  q("agCampos").hidden = false;
  q("agVazio").hidden = true;
  contarIdentidade();
  aviso(q("aStatus"), "");
  renderAgentes();
}

async function carregarAgentes() {
  try {
    const [dados, projetos] = await Promise.all([
      Atenas.pedir("/api/agentes"),
      Atenas.pedir("/api/ws/projetos"),
    ]);
    listaAgentes = dados.agentes || [];
    listaProjetos = projetos.projetos || [];
    renderModelos();
    if (editandoAg && !listaAgentes.some((a) => a.id === editandoAg)) { editandoAg = ""; }
    renderAgentes();
    if (editandoAg) { editarAgente(editandoAg); }
    else if (listaAgentes.length) { editarAgente(listaAgentes[0].id); }
    else { q("agVazio").hidden = false; q("agCampos").hidden = true; }
  } catch (erro) {
    aviso(q("aStatus"), erro.message, true);
  }
}

async function salvarAgente() {
  const marcados = [];
  q("aProjetos").querySelectorAll("input").forEach((caixa) => {
    if (caixa.checked) { marcados.push(caixa.value); }
  });
  const regrasMarcadas = [];
  q("aRegras").querySelectorAll("input").forEach((caixa) => {
    if (caixa.checked) { regrasMarcadas.push(caixa.value); }
  });
  const corpo = {
    id: editandoAg || "",
    nome: q("aNome").value,
    identidade: q("aIdentidade").value,
    modelo: q("aModelo").value,
    modo: q("aModo").value,
    projetos: marcados,
    regras: regrasMarcadas,
  };
  aviso(q("aStatus"), "salvando…");
  try {
    const dados = await Atenas.enviar("/api/agentes/salvar", corpo);
    editandoAg = dados.agente.id;
    await carregarAgentes();
    editarAgente(editandoAg);
    aviso(q("aStatus"), "salvo");
  } catch (erro) {
    aviso(q("aStatus"), erro.message, true);
  }
}

async function removerAgente() {
  const agente = listaAgentes.find((a) => a.id === editandoAg);
  if (!agente) { return; }
  try {
    await Atenas.enviar("/api/agentes/apagar", { id: agente.id });
    editandoAg = "";
    q("agCampos").hidden = true;
    q("agVazio").hidden = false;
    await carregarAgentes();
    aviso(q("aStatus"), "");
  } catch (erro) {
    aviso(q("aStatus"), erro.message, true);
  }
}

q("agNovo").addEventListener("click", () => { editarAgente(""); q("aNome").focus(); });
q("aSalvar").addEventListener("click", salvarAgente);
q("aRemover").addEventListener("click", removerAgente);
q("aIdentidade").addEventListener("input", contarIdentidade);


/* ---------------- regras ---------------- */

// O tipo vem do catálogo do código: a tela não inventa comportamento, só
// escolhe um tipo e preenche os parâmetros. Toda validação é do backend.

function tipoRotulo(tipo) {
  const item = catalogoRegras.find((t) => t.tipo === tipo);
  return item ? item.rotulo : tipo;
}

function renderRegras() {
  const caixa = q("rgItens");
  caixa.textContent = "";
  for (const regra of listaRegras) {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "cfg-prov" + (regra.id === editandoReg ? " ativo" : "");
    const nome = document.createElement("span");
    nome.className = "cfg-prov-nome";
    nome.textContent = regra.nome;
    const info = document.createElement("span");
    info.className = "cfg-prov-info";
    info.textContent = tipoRotulo(regra.tipo) + (regra.ativa ? "" : " · inativa");
    botao.append(nome, info);
    botao.addEventListener("click", () => editarRegra(regra.id));
    caixa.appendChild(botao);
  }
}

function renderTipos() {
  const select = q("rTipo");
  const escolhido = select.value;
  select.textContent = "";
  for (const item of catalogoRegras) {
    const opcao = document.createElement("option");
    opcao.value = item.tipo;
    opcao.textContent = item.rotulo;
    select.appendChild(opcao);
  }
  if (escolhido) { select.value = escolhido; }
}

function campoNumero(id, rotulo, valor, minimo, maximo) {
  const linha = document.createElement("label");
  linha.className = "cfg-lin";
  linha.textContent = rotulo;
  const entrada = document.createElement("input");
  entrada.id = id;
  entrada.type = "number";
  entrada.min = String(minimo);
  entrada.max = String(maximo);
  entrada.value = String(valor);
  linha.appendChild(entrada);
  return linha;
}

// As ferramentas vêm do catálogo do código: nada de digitar nome à mão, e
// ferramenta nova no app aparece aqui sozinha.
function campoFerramentas(marcadas) {
  const escolhidas = marcadas || [];
  const linha = document.createElement("div");
  linha.className = "cfg-lin";
  linha.textContent = "Ferramentas";
  const caixa = document.createElement("div");
  caixa.id = "rFerramentas";
  caixa.className = "cfg-ag-projs";
  for (const ferramenta of catalogoFerramentas) {
    const rotulo = document.createElement("label");
    rotulo.title = ferramenta.descricao || "";
    const caixa_ = document.createElement("input");
    caixa_.type = "checkbox";
    caixa_.value = ferramenta.nome;
    caixa_.checked = escolhidas.indexOf(ferramenta.nome) >= 0;
    const texto = document.createElement("span");
    texto.textContent = ferramenta.nome;
    rotulo.append(caixa_, texto);
    caixa.appendChild(rotulo);
  }
  linha.appendChild(caixa);
  const dica = document.createElement("span");
  dica.className = "cfg-dica";
  dica.textContent = "A lista sai do código do app: ferramenta nova aparece aqui sozinha.";
  linha.appendChild(dica);
  return linha;
}

function renderParams(tipo, params) {
  const caixa = q("rParams");
  const dados = params || {};
  caixa.textContent = "";
  const item = catalogoRegras.find((t) => t.tipo === tipo);
  q("rAjuda").textContent = item && item.ajuda ? item.ajuda : "";
  if (tipo === "limite_passos") {
    caixa.appendChild(campoNumero("rPassos", "Passos no turno",
      dados.passos || 8, 2, 40));
  } else if (tipo === "limite_chamadas") {
    caixa.appendChild(campoNumero("rChamadas", "Chamadas de ferramenta",
      dados.chamadas || 40, 1, 200));
  } else if (tipo === "limite_resposta") {
    caixa.appendChild(campoNumero("rCaracteres", "Caracteres na resposta",
      dados.caracteres || 300, 80, 20000));
  } else if (tipo === "bloquear" || tipo === "permitir") {
    caixa.appendChild(campoFerramentas(dados.ferramentas));
  }
}

function paramsDoFormulario() {
  const tipo = q("rTipo").value;
  if (tipo === "limite_passos") { return { passos: Number(q("rPassos").value) }; }
  if (tipo === "limite_chamadas") { return { chamadas: Number(q("rChamadas").value) }; }
  if (tipo === "limite_resposta") { return { caracteres: Number(q("rCaracteres").value) }; }
  if (tipo === "bloquear" || tipo === "permitir") {
    const marcadas = [];
    q("rFerramentas").querySelectorAll("input").forEach((caixa) => {
      if (caixa.checked) { marcadas.push(caixa.value); }
    });
    return { ferramentas: marcadas };
  }
  return {};
}

function renderRegrasDoAgente(marcados) {
  const caixa = q("aRegras");
  caixa.textContent = "";
  if (!listaRegras.length) {
    const dica = document.createElement("span");
    dica.className = "cfg-dica";
    dica.textContent = "Nenhuma regra criada (aba Regras).";
    caixa.appendChild(dica);
    return;
  }
  for (const regra of listaRegras) {
    const rotulo = document.createElement("label");
    const caixa_ = document.createElement("input");
    caixa_.type = "checkbox";
    caixa_.value = regra.id;
    caixa_.checked = marcados.indexOf(regra.id) >= 0;
    const texto = document.createElement("span");
    texto.textContent = regra.nome;
    rotulo.append(caixa_, texto);
    caixa.appendChild(rotulo);
  }
}

function renderAgentesDaRegra(regraId) {
  const caixa = q("rAgentes");
  caixa.textContent = "";
  if (!listaAgentes.length) {
    const dica = document.createElement("span");
    dica.className = "cfg-dica";
    dica.textContent = "Nenhum agente criado ainda.";
    caixa.appendChild(dica);
    return;
  }
  for (const agente of listaAgentes) {
    const rotulo = document.createElement("label");
    const caixa_ = document.createElement("input");
    caixa_.type = "checkbox";
    caixa_.value = agente.id;
    caixa_.checked = (agente.regras || []).indexOf(regraId) >= 0;
    caixa_.addEventListener("change", async () => {
      try {
        await Atenas.enviar("/api/regras/vincular", {
          regra: regraId, agentes: [agente.id], ligado: caixa_.checked,
        });
        aviso(q("rStatus"), "vínculo atualizado");
        await carregarAgentes();
      } catch (erro) {
        aviso(q("rStatus"), erro.message, true);
      }
    });
    const texto = document.createElement("span");
    texto.textContent = agente.nome;
    rotulo.append(caixa_, texto);
    caixa.appendChild(rotulo);
  }
}

function editarRegra(ident) {
  editandoReg = ident;
  const regra = listaRegras.find((item) => item.id === ident) || null;
  renderTipos();
  q("rTipo").value = regra ? regra.tipo : (catalogoRegras[0] || {}).tipo || "";
  q("rTipo").disabled = Boolean(regra);
  q("rNome").value = regra ? regra.nome : "";
  renderParams(q("rTipo").value, regra ? regra.params : {});
  q("rTexto").value = regra ? regra.texto || "" : "";
  q("rAtiva").checked = regra ? regra.ativa !== false : true;
  renderAgentesDaRegra(ident);
  q("rRemover").hidden = !regra;
  q("rgCampos").hidden = false;
  q("rgVazio").hidden = true;
  aviso(q("rStatus"), "");
  renderRegras();
}

async function carregarRegras() {
  try {
    const dados = await Atenas.pedir("/api/regras");
    catalogoRegras = dados.tipos || [];
    catalogoFerramentas = dados.ferramentas || [];
    listaRegras = dados.regras || [];
    if (editandoReg && !listaRegras.some((item) => item.id === editandoReg)) {
      editandoReg = "";
    }
    renderRegras();
    if (editandoReg) { editarRegra(editandoReg); }
    else if (listaRegras.length) { editarRegra(listaRegras[0].id); }
    else { q("rgVazio").hidden = false; q("rgCampos").hidden = true; }
  } catch (erro) {
    aviso(q("rStatus"), erro.message, true);
  }
}

async function salvarRegra() {
  const corpo = {
    id: editandoReg || "",
    nome: q("rNome").value,
    tipo: q("rTipo").value,
    params: paramsDoFormulario(),
    texto: q("rTexto").value,
    ativa: q("rAtiva").checked,
  };
  aviso(q("rStatus"), "salvando…");
  try {
    const dados = await Atenas.enviar("/api/regras/salvar", corpo);
    editandoReg = dados.regra.id;
    await carregarRegras();
    editarRegra(editandoReg);
    aviso(q("rStatus"), "salvo");
  } catch (erro) {
    aviso(q("rStatus"), erro.message, true);
  }
}

async function removerRegra() {
  if (!editandoReg) { return; }
  try {
    await Atenas.enviar("/api/regras/apagar", { id: editandoReg });
    editandoReg = "";
    q("rgCampos").hidden = true;
    q("rgVazio").hidden = false;
    await carregarRegras();
    aviso(q("rStatus"), "");
  } catch (erro) {
    aviso(q("rStatus"), erro.message, true);
  }
}

q("rgNovo").addEventListener("click", () => { editarRegra(""); q("rNome").focus(); });
q("rSalvar").addEventListener("click", salvarRegra);
q("rRemover").addEventListener("click", removerRegra);
q("rTipo").addEventListener("change", () => renderParams(q("rTipo").value, {}));


/* ---------------- prompt geral ---------------- */

// Os textos que valem para todos os agentes. Ficam em dados/prompts/*.md e o
// turno lê o arquivo a cada mensagem: salvar aqui vale na hora.

let listaPrompts = [];
let promptAtual = "sistema";

function contarPrompt() {
  q("prContagem").textContent = q("prTexto").value.length + " caracteres";
}

function mostrarPrompt(nome) {
  promptAtual = nome;
  const item = listaPrompts.find((p) => p.nome === nome) || null;
  q("prSistema").classList.toggle("ativo", nome === "sistema");
  q("prEconomia").classList.toggle("ativo", nome === "economia");
  q("prTexto").value = item ? item.texto : "";
  contarPrompt();
  aviso(q("prStatus"), "");
}

async function carregarPrompt() {
  try {
    const dados = await Atenas.pedir("/api/prompt");
    listaPrompts = dados.prompts || [];
    mostrarPrompt(promptAtual);
  } catch (erro) {
    aviso(q("prStatus"), erro.message, true);
  }
}

async function salvarPrompt(restaurar) {
  const corpo = { nome: promptAtual, restaurar: Boolean(restaurar) };
  if (!restaurar) { corpo.texto = q("prTexto").value; }
  aviso(q("prStatus"), "salvando…");
  try {
    const dados = await Atenas.enviar("/api/prompt/salvar", corpo);
    await carregarPrompt();
    mostrarPrompt(dados.nome);
    aviso(q("prStatus"), restaurar ? "padrão restaurado" : "salvo");
  } catch (erro) {
    aviso(q("prStatus"), erro.message, true);
  }
}

q("prSistema").addEventListener("click", () => mostrarPrompt("sistema"));
q("prEconomia").addEventListener("click", () => mostrarPrompt("economia"));
q("prSalvar").addEventListener("click", () => salvarPrompt(false));
q("prRestaurar").addEventListener("click", () => salvarPrompt(true));
q("prTexto").addEventListener("input", contarPrompt);

/* ---------------- início ---------------- */

(async () => {
  await carregarProvedores();
  await carregarAgentes();
  await carregarRegras();
  await carregarPrompt();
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
