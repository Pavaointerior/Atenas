"use strict";

// Ícones em SVG montados pelo JS. Um só lugar para os traços: o chat e as
// configurações desenham daqui, em vez de repetir path em cada arquivo.
// Os mesmos desenhos usados como <img> ficam em /icones/*.svg.
const AtenasIcone = (() => {
  const NS = "http://www.w3.org/2000/svg";
  const DESENHOS = {
    seta: ["M9 6l6 6-6 6"],
    // avião de papel do botão Enviar: o desenho nasce deslocado (o centro da
    // caixa não é o centro visual), então o grupo leva um translate próprio.
    aviao: {
      tracos: ["M21.6 2.4L10.6 13.4", "M21.6 2.4l-6.9 19.2-4.1-8.2-8.2-4.1z"],
      transform: "translate(-1.5 2)",
    },
    // quadrado do "parar": preenchido, não em traço
    parar: { quadrado: { x: 4.89, y: 5.33, lado: 15.4, canto: 0.8 } },
    // duas linhas horizontais com bolinhas, no estilo do menu de ajustes
    ajustes: [
      "M4 9h2.8", "M11.2 9h8.8",
      "M4 15h8.8", "M17.2 15h2.8",
      "M6.8 9a2.2 2.2 0 1 0 4.4 0a2.2 2.2 0 1 0-4.4 0",
      "M12.8 15a2.2 2.2 0 1 0 4.4 0a2.2 2.2 0 1 0-4.4 0",
    ],
    pensar: [
      "M9.5 18h5",
      "M10.5 21h3",
      "M12 3.2a6 6 0 0 0-3.4 10.9c.3.3.4.7.4 1.1v.8h6v-.8c0-.4.1-.8.4-1.1A6 6 0 0 0 12 3.2z",
    ],
    ferramenta: ["M4 17l6-5-6-5", "M12 19h8"],
    certo: ["M5 12.5l4.5 4.5L19 7.5"],
    errado: ["M7 7l10 10", "M17 7L7 17"],
    mais: ["M12 5v14", "M5 12h14"],
    lapis: ["M4 20h4L19 9l-4-4L4 16z", "M13.5 6.5l4 4"],
    lixeira: ["M4 7h16", "M10 11v6", "M14 11v6",
              "M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12", "M9 7V4h6v3"],
    agentes: ["M16 19v-1.5a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4V19",
              "M9 3.8a3.2 3.2 0 1 1 0 6.4 3.2 3.2 0 0 1 0-6.4",
              "M22 19v-1.5a4 4 0 0 0-3-3.8", "M16.5 4.2a3.2 3.2 0 0 1 0 6"],
    arquivo: ["M7 3h7l4 4v14H7z", "M14 3v4h4", "M10 12h5", "M10 16h5"],
    projeto: ["M3 8a2 2 0 0 1 2-2h3.5l2 2H19a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z", "M3 11h18"],
    conversa: ["M20 15a3 3 0 0 1-3 3H8l-4 3V6a3 3 0 0 1 3-3h10a3 3 0 0 1 3 3z"],
  };

  function criar(nome, classe) {
    const desenho = document.createElementNS(NS, "svg");
    desenho.setAttribute("viewBox", "0 0 24 24");
    desenho.setAttribute("fill", "none");
    desenho.setAttribute("stroke", "currentColor");
    desenho.setAttribute("stroke-width", "2");
    desenho.setAttribute("stroke-linecap", "round");
    desenho.setAttribute("stroke-linejoin", "round");
    desenho.setAttribute("aria-hidden", "true");
    if (classe) { desenho.setAttribute("class", classe); }
    const desenho_ = DESENHOS[nome];
    if (desenho_ && desenho_.quadrado) {
      // ícone cheio: um retângulo com cantos, sem traço
      const q = desenho_.quadrado;
      const retangulo = document.createElementNS(NS, "rect");
      retangulo.setAttribute("x", String(q.x));
      retangulo.setAttribute("y", String(q.y));
      retangulo.setAttribute("width", String(q.lado));
      retangulo.setAttribute("height", String(q.lado));
      retangulo.setAttribute("rx", String(q.canto));
      desenho.setAttribute("fill", "currentColor");
      desenho.setAttribute("stroke", "none");
      desenho.appendChild(retangulo);
      return desenho;
    }
    const tracos = (desenho_ && desenho_.tracos) || desenho_ || [];
    const grupo = (desenho_ && desenho_.transform)
      ? document.createElementNS(NS, "g") : desenho;
    if (grupo !== desenho) { grupo.setAttribute("transform", desenho_.transform); }
    for (const caminho of tracos) {
      const traco = document.createElementNS(NS, "path");
      traco.setAttribute("d", caminho);
      grupo.appendChild(traco);
    }
    if (grupo !== desenho) { desenho.appendChild(grupo); }
    return desenho;
  }

  return { criar };
})();