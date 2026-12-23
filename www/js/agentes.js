"use strict";

// Cadastro do agente: nome, identidade (o prompt), projetos, ferramentas e
// regras. O que existe vem do catálogo do código: a tela só marca. Toda
// validação de verdade fica no backend; aqui só se mostra o erro dele.

const q = (id) => document.getElementById(id);
const RISCOS = { leitura: "lê", escrita: "escreve", acao: "age" };

let catalogo = { ferramentas: [], regras: [], identidade_max: 8000 };
let lista = [];
let projetos = [];
let editando = "";        // id do agente aberto; "" = agente novo
let atual = vazio();      // o que está no formulário
let relogio = null;
const recolhidas = new Set();

function vazio() {
  return { nome: "", identidade: "", projetos: [], ferramentas: [], regras: {} };
}

function el(tag, classe, texto) {
  const novo = document.createElement(tag);
  if (classe) { novo.className = classe; }
  if (texto !== undefined) { novo.textContent = texto; }
  return novo;
}

function plural(n, um, varios) { return n + " " + (n === 1 ? um : varios); }
function copiar(valor) { return JSON.parse(JSON.stringify(valor)); }

// O estado é só classe: a cor fica no CSS, nada de style inline.
function aviso(elemento, texto, erro) {
  elemento.textContent = texto || "";
  elemento.className = "status" + (texto ? (erro ? " erro" : " ok") : "");
}

/* ---------------- lista ---------------- */

function renderLista() {
  const caixa = q("agItens");
  caixa.textContent = "";
  for (const agente of lista) {
    const botao = el("button", "cfg-prov" + (agente.id === editando ? " ativo" : ""));
    botao.type = "button";
    const info = plural(agente.ferramentas.length, "ferramenta", "ferramentas") + " · "
      + plural(Object.keys(agente.regras).length, "regra", "regras");
    botao.append(el("span", "cfg-prov-nome", agente.nome), el("span", "cfg-prov-info", info));
    botao.addEventListener("click", () => abrir(agente.id));
    caixa.appendChild(botao);
  }
}

async function carregarLista() {
  const dados = await Atenas.pedir("/api/agentes");
  lista = dados.agentes || [];
  renderLista();
}

/* ---------------- seções do formulário ---------------- */

function secao(titulo, dica) {
  const caixa = el("section", "ag-secao");
  caixa.appendChild(el("h2", "", titulo));
  if (dica) { caixa.appendChild(el("span", "cfg-dica", dica)); }
  const corpo = el("div", "ag-corpo");
  caixa.appendChild(corpo);
  return { caixa, corpo };
}

function secaoIdentidade() {
  const { caixa, corpo } = secao("Identidade",
    "O nome e o prompt do agente: este texto vai em toda mensagem e gasta token.");
  const linhaNome = el("label", "cfg-lin", "Nome");
  const nome = document.createElement("input");
  nome.id = "aNome";
  nome.autocomplete = "off";
  nome.value = atual.nome;
  nome.addEventListener("input", () => { atual.nome = nome.value; });
  linhaNome.appendChild(nome);

  const linhaTexto = el("label", "cfg-lin", "Prompt do agente");
  const area = document.createElement("textarea");
  area.id = "aIdentidade";
  area.rows = 8;
  area.spellcheck = false;
  area.value = atual.identidade;
  const contagem = el("span", "cfg-dica", "");
  const contar = () => {
    contagem.textContent = area.value.length + " de " + catalogo.identidade_max + " caracteres";
  };
  area.addEventListener("input", () => { atual.identidade = area.value; contar(); });
  contar();
  linhaTexto.append(area, contagem);
  corpo.append(linhaNome, linhaTexto);
  return caixa;
}

function secaoProjetos() {
  const { caixa, corpo } = secao("Projetos",
    "Pastas do Workspace que o agente enxerga. Sem nenhuma marcada, ele só vê os anexos da conversa; \"raiz\" libera o app inteiro.");
  const marcas = el("div", "cfg-ag-projs");
  if (!projetos.length) { marcas.appendChild(el("span", "cfg-dica", "Nenhum projeto no Workspace.")); }
  for (const nome of projetos) {
    const rotulo = el("label");
    const marca = document.createElement("input");
    marca.type = "checkbox";
    marca.value = nome;
    marca.checked = atual.projetos.includes(nome);
    marca.addEventListener("change", () => {
      atual.projetos = projetos.filter((p) => (p === nome ? marca.checked : atual.projetos.includes(p)));
    });
    rotulo.append(marca, el("span", "", nome === "raiz" ? "raiz (todo o app)" : nome));
    marcas.appendChild(rotulo);
  }
  corpo.appendChild(marcas);
  return caixa;
}

/* ---------------- ferramentas ---------------- */

function definirFerramenta(nome, ligado) {
  const resto = atual.ferramentas.filter((item) => item !== nome);
  atual.ferramentas = ligado ? resto.concat([nome]) : resto;
}

function linhaFerramenta(ferramenta, caixas, aoMudar) {
  const linha = el("label", "ag-ferr");
  linha.title = ferramenta.descricao || "";
  const marca = document.createElement("input");
  marca.type = "checkbox";
  marca.checked = atual.ferramentas.includes(ferramenta.nome);
  caixas.push(marca);
  const topo = el("span", "ag-ferr-topo");
  topo.append(el("span", "ag-ferr-nome", ferramenta.nome),
              el("span", "ag-selo ag-risco-" + ferramenta.risco, RISCOS[ferramenta.risco] || ferramenta.risco));
  if (ferramenta.paralela) { topo.appendChild(el("span", "ag-selo", "paralela")); }
  linha.append(marca, topo, el("span", "ag-ferr-desc", ferramenta.descricao));
  marca.addEventListener("change", () => {
    definirFerramenta(ferramenta.nome, marca.checked);
    aoMudar();
    agendarAvisos();
  });
  return linha;
}

function categoria(nome, itens) {
  const caixa = el("div", "ag-cat");
  const cabeca = el("div", "ag-cat-cab");
  const mestre = document.createElement("input");
  mestre.type = "checkbox";
  mestre.title = "Marcar a categoria inteira";
  const titulo = el("button", "ag-cat-nome", nome);
  titulo.type = "button";
  const contagem = el("span", "ag-cat-cont", "");
  cabeca.append(mestre, titulo, contagem);

  const corpo = el("div", "ag-cat-corpo");
  corpo.hidden = recolhidas.has(nome);
  const caixas = [];
  const atualizar = () => {
    const marcadas = itens.filter((f) => atual.ferramentas.includes(f.nome)).length;
    mestre.checked = marcadas === itens.length;
    mestre.indeterminate = marcadas > 0 && marcadas < itens.length;
    contagem.textContent = marcadas + "/" + itens.length;
  };
  for (const ferramenta of itens) { corpo.appendChild(linhaFerramenta(ferramenta, caixas, atualizar)); }
  mestre.addEventListener("change", () => {
    for (const ferramenta of itens) { definirFerramenta(ferramenta.nome, mestre.checked); }
    for (const marca of caixas) { marca.checked = mestre.checked; }
    atualizar();
    agendarAvisos();
  });
  titulo.addEventListener("click", () => {
    corpo.hidden = !corpo.hidden;
    if (corpo.hidden) { recolhidas.add(nome); } else { recolhidas.delete(nome); }
  });
  atualizar();
  caixa.append(cabeca, corpo);
  return caixa;
}

function secaoFerramentas() {
  const { caixa, corpo } = secao("Ferramentas",
    "O agente só tem o que estiver marcado aqui. Marque a categoria inteira ou escolha uma a uma.");
  const grupos = new Map();
  for (const ferramenta of catalogo.ferramentas) {
    if (!grupos.has(ferramenta.categoria)) { grupos.set(ferramenta.categoria, []); }
    grupos.get(ferramenta.categoria).push(ferramenta);
  }
  for (const [nome, itens] of grupos) { corpo.appendChild(categoria(nome, itens)); }
  return caixa;
}

/* ---------------- regras ---------------- */

function formatar(valor) { return Number(valor).toLocaleString("pt-BR"); }

function opcao(valor, rotulo) {
  const item = document.createElement("option");
  item.value = String(valor);
  item.textContent = rotulo;
  return item;
}

function padrao(regra) {
  const params = {};
  for (const campo of regra.campos) { params[campo.nome] = (campo.opcoes || [campo.min])[0]; }
  return params;
}

function controleCampo(regra, campo) {
  const params = atual.regras[regra.tipo];
  const linha = el("label", "cfg-lin", campo.rotulo);
  const seletor = document.createElement("select");
  if (campo.tipo === "inteiro") {
    const sugeridos = campo.opcoes || [];
    for (const valor of sugeridos) { seletor.appendChild(opcao(valor, formatar(valor))); }
    seletor.appendChild(opcao("outro", "outro valor…"));
    const livre = document.createElement("input");
    livre.type = "number";
    livre.min = String(campo.min);
    livre.max = String(campo.max);
    const naLista = sugeridos.includes(Number(params[campo.nome]));
    seletor.value = naLista ? String(params[campo.nome]) : "outro";
    livre.value = String(params[campo.nome]);
    livre.hidden = naLista;
    seletor.addEventListener("change", () => {
      if (seletor.value === "outro") {
        livre.hidden = false;
        params[campo.nome] = Number(livre.value) || campo.min;
        livre.value = String(params[campo.nome]);
      } else {
        livre.hidden = true;
        params[campo.nome] = Number(seletor.value);
      }
      agendarAvisos();
    });
    livre.addEventListener("input", () => { params[campo.nome] = Number(livre.value); agendarAvisos(); });
    linha.append(seletor, livre);
  } else {
    for (const valor of campo.opcoes || []) {
      seletor.appendChild(opcao(valor, (campo.rotulos || {})[valor] || valor));
    }
    seletor.value = params[campo.nome];
    seletor.addEventListener("change", () => { params[campo.nome] = seletor.value; agendarAvisos(); });
    linha.appendChild(seletor);
  }
  return linha;
}

function cartaoRegra(regra) {
  const caixa = el("div", "ag-regra");
  const topo = el("label", "ag-regra-topo");
  const marca = document.createElement("input");
  marca.type = "checkbox";
  marca.checked = Object.prototype.hasOwnProperty.call(atual.regras, regra.tipo);
  topo.append(marca, el("span", "", regra.rotulo));
  const campos = el("div", "ag-regra-campos");
  const desenharCampos = () => {
    campos.textContent = "";
    campos.hidden = !marca.checked;
    if (!marca.checked) { return; }
    for (const campo of regra.campos) { campos.appendChild(controleCampo(regra, campo)); }
  };
  marca.addEventListener("change", () => {
    if (marca.checked) { atual.regras[regra.tipo] = padrao(regra); } else { delete atual.regras[regra.tipo]; }
    desenharCampos();
    agendarAvisos();
  });
  desenharCampos();
  caixa.append(topo, el("span", "cfg-dica", regra.ajuda), campos);
  return caixa;
}

function secaoRegras() {
  const { caixa, corpo } = secao("Regras",
    "Uma de cada tipo, para não haver conflito. Sem regra, sem limite: só o botão parar interrompe o agente.");
  for (const regra of catalogo.regras) { corpo.appendChild(cartaoRegra(regra)); }
  return caixa;
}

/* ---------------- avisos ---------------- */

function pintarAvisos(itens) {
  const caixa = q("agAvisos");
  if (!caixa) { return; }
  caixa.textContent = "";
  for (const texto of itens) { caixa.appendChild(el("div", "ag-aviso", texto)); }
}

async function verAvisos() {
  try {
    const dados = await Atenas.enviar("/api/agentes/avisos",
      { ferramentas: atual.ferramentas, regras: atual.regras });
    pintarAvisos(dados.avisos || []);
  } catch (erro) {
    pintarAvisos([]);
  }
}

function agendarAvisos() {
  clearTimeout(relogio);
  relogio = setTimeout(verAvisos, 250);
}

/* ---------------- ações ---------------- */

function secaoAcoes() {
  const caixa = el("div", "cfg-acoes");
  const salvarBotao = el("button", "primario", "Salvar");
  salvarBotao.type = "button";
  salvarBotao.addEventListener("click", salvar);
  caixa.appendChild(salvarBotao);
  if (editando) {
    const duplicar = el("button", "", "Duplicar");
    duplicar.type = "button";
    duplicar.addEventListener("click", () => {
      const copia = copiar(atual);
      copia.nome = (atual.nome || "agente") + " (cópia)";
      novo(copia);
    });
    const remover = el("button", "perigo", "Remover");
    remover.type = "button";
    remover.addEventListener("click", removerAgente);
    caixa.append(duplicar, remover);
  }
  const estado = el("span", "status");
  estado.id = "aStatus";
  caixa.appendChild(estado);
  return caixa;
}

function desenhar() {
  const form = q("agForm");
  form.textContent = "";
  form.append(secaoIdentidade(), secaoProjetos(), secaoFerramentas(), secaoRegras());
  const avisos = el("div", "ag-avisos");
  avisos.id = "agAvisos";
  form.appendChild(avisos);
  if (editando) {
    form.appendChild(el("span", "cfg-dica",
      "Casa do agente: workspace/agentes/" + editando + "/ (agente.json, identidade.md e notas.md)"));
  }
  form.appendChild(secaoAcoes());
  if (window.AtenasVozAgente) { AtenasVozAgente.montar(form, avisos, editando); }
  form.hidden = false;
  q("agVazio").hidden = true;
  renderLista();
  verAvisos();
}

async function abrir(ident) {
  try {
    const dados = await Atenas.pedir("/api/agentes/obter?id=" + encodeURIComponent(ident));
    editando = dados.id;
    atual = {
      nome: dados.nome, identidade: dados.identidade || "",
      projetos: dados.projetos.slice(), ferramentas: dados.ferramentas.slice(),
      regras: copiar(dados.regras),
    };
    desenhar();
  } catch (erro) {
    aviso(q("status"), erro.message, true);
  }
}

function novo(base) {
  editando = "";
  atual = base || vazio();
  desenhar();
  q("aNome").focus();
}

async function salvar() {
  const estado = q("aStatus");
  aviso(estado, "salvando…");
  try {
    const dados = await Atenas.enviar("/api/agentes/salvar", {
      id: editando, nome: atual.nome, identidade: atual.identidade,
      projetos: atual.projetos, ferramentas: atual.ferramentas, regras: atual.regras,
    });
    if (window.AtenasVozAgente) { await AtenasVozAgente.salvar(dados.agente.id); }
    await carregarLista();
    await abrir(dados.agente.id);
    aviso(q("aStatus"), "salvo");
  } catch (erro) {
    aviso(estado, erro.message, true);
  }
}

async function removerAgente() {
  if (!editando) { return; }
  const confirmado = await AtenasDialogo.confirmar("Remover agente",
    "Remover \"" + atual.nome + "\" e a casa dele (identidade e notas)? Não tem volta.");
  if (!confirmado) { return; }
  try {
    await Atenas.enviar("/api/agentes/apagar", { id: editando });
    editando = "";
    atual = vazio();
    await carregarLista();
    if (lista.length) {
      await abrir(lista[0].id);
    } else {
      q("agForm").hidden = true;
      q("agVazio").hidden = false;
    }
    aviso(q("status"), "agente removido");
  } catch (erro) {
    aviso(q("aStatus"), erro.message, true);
  }
}

q("agNovo").addEventListener("click", () => novo());

(async () => {
  try {
    const [cat, proj] = await Promise.all([
      Atenas.pedir("/api/agentes/catalogo"),
      Atenas.pedir("/api/projetos"),
    ]);
    catalogo = cat;
    projetos = proj.projetos || [];
    await carregarLista();
    if (lista.length) { await abrir(lista[0].id); } else { q("agVazio").hidden = false; }
  } catch (erro) {
    aviso(q("status"), erro.message, true);
  }
})();
