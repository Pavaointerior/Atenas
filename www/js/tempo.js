"use strict";

// Cronômetro do turno, em duas vidas:
//   ao vivo — na linha acima da caixa, "Afinando" até o primeiro pedaço de
//             resposta chegar e "cantando" depois;
//   registro — ao terminar, o tempo vira um selo discreto no fim da resposta,
//             e é salvo junto da mensagem pelo servidor.
const AtenasTempo = (() => {
  const caixa = document.getElementById("tempo");
  const rotulo = document.getElementById("tempo-rotulo");
  const relogio = document.getElementById("tempo-relogio");
  let tique = null;
  let inicio = 0;
  let ativo = false;
  let fase = 0;

  function doisDigitos(numero) {
    return (numero < 10 ? "0" : "") + numero;
  }

  // Aceita segundos (13) ou o valor já gravado ("00:13") e devolve "00:13".
  function texto(valor) {
    const bruto = String(valor);
    if (/^\d{1,3}:[0-5]\d$/.test(bruto)) { return bruto; }
    let segundos = Number(bruto);
    if (!isFinite(segundos) || segundos < 0) { segundos = 0; }
    segundos = Math.floor(segundos);
    return doisDigitos(Math.floor(segundos / 60)) + ":" + doisDigitos(segundos % 60);
  }

  function decorrido() {
    return ativo ? Math.floor((Date.now() - inicio) / 1000) : 0;
  }

  function pintar() {
    if (relogio) { relogio.textContent = texto(decorrido()); }
  }

  function pararTique() {
    if (tique) { clearInterval(tique); }
    tique = null;
  }

  function limpar() {
    pararTique();
    ativo = false;
    fase = 0;
    if (!caixa) { return; }
    caixa.hidden = true;
    caixa.dataset.fase = "";
    if (rotulo) { rotulo.textContent = "Afinando"; }
    if (relogio) { relogio.textContent = "00:00"; }
  }

  function ligar() {
    if (!caixa) { return; }
    pararTique();
    inicio = Date.now();
    ativo = true;
    fase = 1;
    caixa.dataset.fase = "1";
    caixa.hidden = false;
    if (rotulo) { rotulo.textContent = "Afinando"; }
    if (relogio) { relogio.textContent = "00:00"; }
    tique = setInterval(pintar, 250);
  }

  function primeiro() {
    if (!ativo || fase > 1 || !caixa) { return; }
    fase = 2;
    caixa.dataset.fase = "2";
    if (rotulo) { rotulo.textContent = "cantando"; }
  }

  // Selo do fim do turno: só o tempo, no fim da resposta.
  function selar(bloco, valor) {
    if (!bloco) { return; }
    let selo = bloco.querySelector(".turno-tempo");
    if (!selo) {
      selo = document.createElement("span");
      selo.className = "turno-tempo";
      bloco.appendChild(selo);
    }
    selo.textContent = texto(valor);
    selo.setAttribute("aria-label", "Duração do turno: " + texto(valor));
  }

  function terminar(bloco) {
    const houve = ativo;
    const segundos = decorrido();
    limpar();
    if (!houve) { return 0; }
    if (bloco) { selar(bloco, segundos); }
    return segundos;
  }

  return { ligar, primeiro, terminar, selar, texto, limpar,
           ativo: () => ativo, segundos: decorrido };
})();