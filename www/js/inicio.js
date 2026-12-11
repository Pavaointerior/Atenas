"use strict";

const elDados = document.getElementById("dados");
const elStatus = document.getElementById("status");

function linha(rotulo, valor) {
  const div = document.createElement("div");
  const forte = document.createElement("b");
  forte.textContent = valor;
  div.append(rotulo, forte);
  return div;
}

async function carregar() {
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
      linha("pid", String(sistema.pid)),
      linha("raiz", sistema.raiz),
      linha("tls", sistema.tls && sistema.tls.raizes
        ? sistema.tls.raizes + " certificados"
        : "sem CA — HTTPS vai falhar"),
    );
    Atenas.status(elStatus, "vivo", "ok");
  } catch (erro) {
    elDados.textContent = "não consegui ler o estado: " + erro.message;
    Atenas.status(elStatus, "erro", "erro");
  }
}

carregar();
setInterval(carregar, 30000);
