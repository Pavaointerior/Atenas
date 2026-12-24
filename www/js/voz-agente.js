"use strict";

// Tela de Agentes: voz do Live, botão Ouvir e jeito de falar de cada agente.
window.AtenasVozAgente = (() => {
  let campos = null, vez = 0, tocando = null;

  function no(tipo, classe, texto) {
    const item = document.createElement(tipo);
    if (classe) { item.className = classe; }
    if (texto) { item.textContent = texto; }
    return item;
  }

  async function tocar(voz) {
    const dados = await Atenas.enviar("/api/voz/amostra", { voz });
    const cru = atob(dados.audio);
    const total = Math.floor(cru.length / 2);
    if (tocando) { tocando.close(); }
    tocando = new (window.AudioContext || window.webkitAudioContext)();
    const buffer = tocando.createBuffer(1, total, 24000);
    const canal = buffer.getChannelData(0);
    for (let i = 0; i < total; i++) {
      const v = cru.charCodeAt(i * 2) | (cru.charCodeAt(i * 2 + 1) << 8);
      canal[i] = (v > 32767 ? v - 65536 : v) / 32768;
    }
    const fonte = tocando.createBufferSource();
    fonte.buffer = buffer;
    fonte.connect(tocando.destination);
    fonte.start();
  }

  async function montar(form, antes, ident) {
    const minha = ++vez;
    campos = null;
    const caixa = no("div", "ag-voz");
    form.insertBefore(caixa, antes);
    let dados;
    try { dados = await Atenas.pedir("/api/voz-agente?id=" + encodeURIComponent(ident)); }
    catch (erro) { caixa.appendChild(no("span", "cfg-dica", erro.message)); return; }
    if (minha !== vez) { return; }

    const rotuloVoz = no("label", "cfg-lin", "Voz no Live");
    const voz = no("select");
    voz.appendChild(new Option("Padrão (" + dados.padrao + ")", ""));
    for (const nome of dados.vozes) { voz.appendChild(new Option(nome, nome)); }
    voz.value = dados.voz;
    rotuloVoz.appendChild(voz);

    const ouvir = no("button", "", "Ouvir");
    ouvir.type = "button";
    const aviso = no("span", "status");
    ouvir.addEventListener("click", async () => {
      ouvir.disabled = true;
      aviso.textContent = "buscando a amostra…";
      try { await tocar(voz.value || dados.padrao); aviso.textContent = ""; }
      catch (erro) { aviso.textContent = erro.message; }
      ouvir.disabled = false;
    });

    const rotuloJeito = no("label", "cfg-lin", "Jeito de falar");
    const jeito = no("textarea");
    jeito.rows = 2;
    jeito.maxLength = 500;
    jeito.placeholder = "Ex.: calmo, frases curtas, bem-humorado";
    jeito.value = dados.jeito;
    rotuloJeito.appendChild(jeito);

    const rotuloChamar = no("label");
    const chamar = no("input");
    chamar.type = "checkbox";
    chamar.checked = dados.chamar;
    rotuloChamar.append(chamar, " Chamar por voz");

    caixa.append(rotuloChamar, rotuloVoz, ouvir, aviso, rotuloJeito,
      no("span", "cfg-dica", "Marcado: diga o nome do agente para abrir uma conversa nova com ele."));
    campos = { voz, jeito, chamar };
  }

  async function salvar(id) {
    if (!campos) { return; }
    await Atenas.enviar("/api/voz-agente", { id, voz: campos.voz.value, jeito: campos.jeito.value,
      chamar: campos.chamar.checked });
  }

  return { montar, salvar };
})();
