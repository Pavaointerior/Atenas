"use strict";

// Tela de Voz: diz o jeito de cada voz e toca uma amostra ao escolher.
(function () {
  const JEITOS = {
    Zephyr: "brilhante", Puck: "animada", Charon: "informativa", Kore: "firme",
    Fenrir: "empolgada", Leda: "jovem", Orus: "firme", Aoede: "leve",
    Callirrhoe: "tranquila", Autonoe: "brilhante", Enceladus: "soprada",
    Iapetus: "clara", Umbriel: "tranquila", Algieba: "suave", Despina: "suave",
    Erinome: "clara", Algenib: "rouca", Rasalgethi: "informativa",
    Laomedeia: "animada", Achernar: "macia", Alnilam: "firme", Schedar: "equilibrada",
    Gacrux: "madura", Pulcherrima: "direta", Achird: "amigável",
    Zubenelgenubi: "casual", Vindemiatrix: "gentil", Sadachbia: "vivaz",
    Sadaltager: "sábia", Sulafat: "calorosa",
  };
  const lista = document.getElementById("vVoz");
  const botao = document.getElementById("vOuvir");
  const nota = document.getElementById("vOuvirStatus");
  let contexto = null, fonte = null, pedido = 0;

  document.addEventListener("atenas:voz-carregada", (evento) => {
    for (const opcao of lista.options) {
      const jeito = JEITOS[opcao.value];
      opcao.textContent = jeito ? opcao.value + " — " + jeito : opcao.value;
    }
    if (evento.detail) { document.getElementById("vJeito").value = evento.detail.jeito || ""; }
  });

  function tocar(texto) {
    const cru = atob(texto);
    const total = Math.floor(cru.length / 2);
    const som = contexto.createBuffer(1, total, 24000);
    const canal = som.getChannelData(0);
    for (let i = 0; i < total; i++) {
      let v = cru.charCodeAt(2 * i) | (cru.charCodeAt(2 * i + 1) << 8);
      if (v >= 0x8000) { v -= 0x10000; }
      canal[i] = v / 0x8000;
    }
    fonte = contexto.createBufferSource();
    fonte.buffer = som;
    fonte.connect(contexto.destination);
    fonte.start();
  }

  async function ouvir() {
    const meu = ++pedido;  // só a última escolha toca
    // o áudio precisa ser liberado dentro do toque
    contexto = contexto || new (window.AudioContext || window.webkitAudioContext)();
    contexto.resume();
    if (fonte) { try { fonte.stop(); } catch (e) {} fonte = null; }
    nota.className = "status ok";
    nota.textContent = "Preparando…";
    try {
      const dados = await Atenas.enviar("/api/voz/amostra",
        { voz: lista.value, idioma: document.getElementById("vIdioma").value.trim() });
      if (meu !== pedido) { return; }
      tocar(dados.audio);
      nota.textContent = "";
    } catch (erro) {
      if (meu !== pedido) { return; }
      nota.className = "status erro";
      nota.textContent = erro.message;
    }
  }

  lista.addEventListener("change", ouvir);
  botao.addEventListener("click", ouvir);
})();
