"use strict";

const elDados = document.getElementById("dados");
const elStatus = document.getElementById("status");
const elRecursos = document.getElementById("recursos");

// A chave casa com o campo `<chave>_pct` de /api/recursos. `inativo` é a
// barra que fica cinza e parada: hoje só a CPU, que não tem fonte real.
const MEDIDORES = [
  { chave: "cpu", nome: "CPU", inativo: true },
  { chave: "memoria", nome: "Memória" },
  { chave: "disco", nome: "Armazenamento" },
];

const INTERVALO = 2000;
const MEMORIA = "atenas.recursos";

// Ao voltar para a tela, as barras entram no último valor visto em vez de
// deslizar do zero; o guardado é só a pintura, quem manda é a API.
function lerGuardado() {
  try { return JSON.parse(localStorage.getItem(MEMORIA)) || {}; }
  catch (erro) { return {}; }
}

function guardar(valores) {
  try { localStorage.setItem(MEMORIA, JSON.stringify(valores)); }
  catch (erro) { /* sem localStorage: apenas não persiste */ }
}

/* ---------------- painel Sistema ---------------- */

// O painel é um <dl>: rótulo em <dt>, valor em <dd>, dentro de um <div>
// (o HTML permite agrupar cada par em um div dentro do dl).
function linha(rotulo, valor) {
  const par = document.createElement("div");
  const termo = document.createElement("dt");
  const definicao = document.createElement("dd");
  termo.textContent = rotulo;
  definicao.textContent = valor;
  par.append(termo, definicao);
  return par;
}

async function carregarSistema() {
  try {
    const [sistema, ping] = await Promise.all([
      Atenas.pedir("/api/sistema"),
      Atenas.pedir("/api/ping"),
    ]);
    elDados.textContent = "";
    elDados.append(
      linha("versão", sistema.versao),
      linha("modo", sistema.modo),
      linha("python", sistema.python),
      linha("porta", String(ping.porta)),
      linha("arquitetura", sistema.arch),
      linha("uptime", sistema.uptime_s + " s"),
      linha("disco livre", sistema.livre_mb + " MB"),
    );
    Atenas.status(elStatus, "vivo", "ok");
  } catch (erro) {
    elDados.textContent = "não consegui ler o estado: " + erro.message;
    Atenas.status(elStatus, "erro", "erro");
  }
}

/* ---------------- barras do aparelho ---------------- */

function criarMedidor({ chave, nome, inativo = false }) {
  const caixa = document.createElement("div");
  caixa.className = "medidor" + (inativo ? " medidor-inativo" : "");

  const rotulo = document.createElement("span");
  rotulo.className = "medidor-nome";
  rotulo.textContent = nome;

  const barra = document.createElement("span");
  barra.className = "medidor-barra";
  barra.setAttribute("role", "progressbar");
  barra.setAttribute("aria-label", nome);
  barra.setAttribute("aria-valuemin", "0");
  barra.setAttribute("aria-valuemax", "100");

  const cheio = document.createElement("span");
  cheio.className = "medidor-cheio";
  barra.appendChild(cheio);

  const pct = document.createElement("span");
  pct.className = "medidor-pct";

  caixa.append(rotulo, barra, pct);
  elRecursos.appendChild(caixa);

  const medidor = { chave, barra, cheio, pct, inativo };
  ajustar(medidor, inativo ? null : guardados[chave], true);
  return medidor;
}

function ajustar(medidor, valor, primeiro = false) {
  const numero = typeof valor === "number" ? Math.min(100, Math.max(0, valor)) : null;
  if (primeiro) { medidor.cheio.classList.add("parado"); }
  medidor.cheio.style.width = (numero === null ? 0 : numero) + "%";
  medidor.pct.textContent = numero === null ? "—" : Math.round(numero) + "%";
  if (numero === null) {
    medidor.barra.removeAttribute("aria-valuenow");
  } else {
    medidor.barra.setAttribute("aria-valuenow", String(Math.round(numero)));
  }
  if (primeiro) {
    requestAnimationFrame(() => medidor.cheio.classList.remove("parado"));
  }
}

async function carregarRecursos() {
  const valores = {};
  try {
    const dados = await Atenas.pedir("/api/recursos");
    for (const medidor of medidores) {
      if (medidor.inativo) { continue; }
      valores[medidor.chave] = dados[medidor.chave + "_pct"];
      ajustar(medidor, valores[medidor.chave]);
    }
  } catch (erro) {
    for (const medidor of medidores) {
      if (!medidor.inativo) { ajustar(medidor, null); }
    }
    return;
  }
  guardar(valores);
}

const guardados = lerGuardado();
const medidores = MEDIDORES.map(criarMedidor);

/* ---------------- início ---------------- */

carregarSistema();
carregarRecursos();
setInterval(carregarSistema, 30000);
setInterval(() => { if (!document.hidden) { carregarRecursos(); } }, INTERVALO);
