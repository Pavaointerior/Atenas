"use strict";

// Janela discreta de falha de conexão com o PROVEDOR (não o servidor local —
// disso cuida reconectar.js). O job traz `reconexao` enquanto a tarefa espera
// a rede voltar: 20 tentativas, uma a cada 10s. O host vem do provedor do
// turno, então serve para qualquer um que esteja ativo.
const AtenasReconexao = (() => {
  let caixa = null;
  let relogio = null;
  let ultimo = "";
  let aoEncerrar = null;

  function montar() {
    if (caixa) { return caixa; }
    caixa = document.createElement("div");
    caixa.id = "janela-reconexao";
    caixa.className = "reconexao";
    caixa.hidden = true;
    caixa.innerHTML = `
      <div class="reconexao-alca"></div>
      <div class="reconexao-topo">
        <div class="reconexao-icone" id="reconexao-icone">!</div>
        <div>
          <p class="reconexao-titulo" id="reconexao-titulo">Falha na conexão com o provedor</p>
          <p class="reconexao-detalhe" id="reconexao-detalhe"></p>
        </div>
      </div>
      <div class="reconexao-contador">
        <span class="reconexao-num" id="reconexao-num"></span>
        <span class="reconexao-barra"><i id="reconexao-barra"></i></span>
        <span class="reconexao-prox" id="reconexao-prox"></span>
      </div>
      <div class="reconexao-rodape">
        <button class="reconexao-botao" id="reconexao-encerrar" type="button">Encerrar turno</button>
      </div>`;
    document.body.appendChild(caixa);
    caixa.querySelector("#reconexao-encerrar").addEventListener("click", () => {
      if (typeof aoEncerrar === "function") { aoEncerrar(); }
      esconder();
    });
    return caixa;
  }

  function esconder() {
    if (relogio) { clearInterval(relogio); relogio = null; }
    ultimo = "";
    if (caixa) { caixa.hidden = true; }
  }

  function pintar(estado) {
    const dados = estado || {};
    const total = Number(dados.total) || 20;
    const tentativa = Number(dados.tentativa) || 0;
    const host = dados.host || "";
    const motivo = dados.motivo || "falha de rede";
    const icone = caixa.querySelector("#reconexao-icone");
    const titulo = caixa.querySelector("#reconexao-titulo");
    const detalhe = caixa.querySelector("#reconexao-detalhe");
    const num = caixa.querySelector("#reconexao-num");
    const prox = caixa.querySelector("#reconexao-prox");
    const barra = caixa.querySelector("#reconexao-barra");

    if (dados.estado === "reconexao_esgotada") {
      caixa.classList.add("reconexao--fim");
      icone.textContent = "x";
      titulo.textContent = "Não foi possível reconectar";
      detalhe.textContent = "As " + total + " tentativas se esgotaram. "
        + "Verifique sua rede e envie de novo.";
      num.textContent = "Tentativas esgotadas";
      prox.textContent = "turno encerrado";
      barra.style.width = "100%";
      return;
    }

    caixa.classList.remove("reconexao--fim");
    icone.textContent = "!";
    titulo.textContent = "Falha na conexão com o provedor";
    detalhe.textContent = (host ? "Não foi possível falar com " + host + ": " : "")
      + motivo + ". Uma nova tentativa será feita automaticamente a cada 10 segundos.";
    num.innerHTML = "Tentativa <b>" + tentativa + "</b> de " + total;
    prox.textContent = "aguardando…";

    let restante = 10;
    barra.style.width = "0%";
    if (relogio) { clearInterval(relogio); }
    relogio = setInterval(() => {
      restante -= 1;
      barra.style.width = ((10 - restante) / 10 * 100) + "%";
      prox.textContent = restante > 0 ? "próxima em " + restante + "s" : "tentando…";
      if (restante <= 0) { clearInterval(relogio); relogio = null; }
    }, 1000);
  }

  // Chamado a cada leitura do job. `estado` é job.reconexao (ou null).
  function ver(estado, encerrar) {
    aoEncerrar = encerrar || aoEncerrar;
    if (!estado) { if (ultimo) { esconder(); } return; }
    montar().hidden = false;
    const chave = [estado.estado, estado.tentativa, estado.host].join("|");
    if (chave === ultimo) { return; }
    ultimo = chave;
    pintar(estado);
  }

  return { ver, esconder };
})();
