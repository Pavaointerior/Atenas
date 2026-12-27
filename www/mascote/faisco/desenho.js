"use strict";
// Aparência do Faísco (original): cabeça de faísca, olhos vivos, membros escuros
// com contorno claro. Tudo num canvas por cima da tela.
FX.Desenho = (() => {
  const C = FX.CFG;
  let tela = null, g = null, dpr = 1;

  function criar() {
    tela = document.createElement("canvas");
    tela.className = "faisco-tela";
    document.body.appendChild(tela);
    g = tela.getContext("2d");
    return g;
  }
  function limpar() {
    dpr = window.devicePixelRatio || 1;
    const w = Math.round(innerWidth * dpr), h = Math.round(innerHeight * dpr);
    if (tela.width !== w || tela.height !== h) { tela.width = w; tela.height = h; }
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, innerWidth, innerHeight);
  }
  function linha(P, ids, larg, cor) {
    g.strokeStyle = cor; g.lineWidth = larg; g.lineCap = g.lineJoin = "round";
    g.beginPath();
    g.moveTo(P[ids[0]].x, P[ids[0]].y);
    for (let i = 1; i < ids.length; i++) g.lineTo(P[ids[i]].x, P[ids[i]].y);
    g.stroke();
  }
  function bola(x, y, r, cor) {
    g.fillStyle = cor; g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill();
  }
  function estrela(x, y, r, giro) {
    g.beginPath();
    for (let i = 0; i <= 4; i++) {
      const a = giro + i * Math.PI / 2 - Math.PI / 2, m = a - Math.PI / 4;
      const px = x + Math.cos(a) * r * 1.7, py = y + Math.sin(a) * r * 1.7;
      if (!i) g.moveTo(px, py);
      else g.quadraticCurveTo(x + Math.cos(m) * r * .5, y + Math.sin(m) * r * .5, px, py);
    }
    g.closePath();
  }
  function boneco(P, o) {
    const TRAS = [[1, 5, 6], [0, 9, 10]], FRENTE = [[0, 1], [0, 7, 8], [1, 3, 4]];
    g.globalAlpha = o.alfa == null ? 1 : o.alfa;
    for (const m of TRAS.concat(FRENTE)) linha(P, m, 6, "#f3f0ff");
    for (const m of TRAS) linha(P, m, 3.4, "#4a3f8f");
    for (const m of FRENTE) linha(P, m, 3.6, "#241c52");
    for (const i of [4, 6]) bola(P[i].x, P[i].y, 2.4, "#ffb21a");

    // cabeça: a ponta de cima acompanha a inclinação do pescoço
    const h = P[2], c = P[1];
    const giro = Math.atan2(h.x - c.x, c.y - h.y);
    estrela(h.x, h.y, C.cabeca, giro);
    g.lineWidth = 2.6; g.strokeStyle = "#f3f0ff"; g.stroke();
    g.fillStyle = o.cor || "#ffb21a"; g.fill();
    bola(h.x, h.y + .5, C.cabeca * .66, "#ffd75e");

    // olhos
    const ex = h.x + o.face * 1.8, ey = h.y - .5;
    g.strokeStyle = "#241c52"; g.lineWidth = 1.3;
    for (const d of [-2.3, 2.3]) {
      if (o.cara === "tonto") {
        g.beginPath(); g.moveTo(ex + d - 1.3, ey - 1.3); g.lineTo(ex + d + 1.3, ey + 1.3);
        g.moveTo(ex + d + 1.3, ey - 1.3); g.lineTo(ex + d - 1.3, ey + 1.3); g.stroke();
      } else if (o.cara === "pisca") {
        g.beginPath(); g.moveTo(ex + d - 1.3, ey); g.lineTo(ex + d + 1.3, ey); g.stroke();
      } else if (o.cara === "bravo") {
        bola(ex + d, ey + .3, 1.3, "#241c52");
        g.beginPath(); g.moveTo(ex + d * 1.8, ey - 3); g.lineTo(ex + d * .3, ey - 1.4); g.stroke();
      } else bola(ex + d, ey, o.cara === "susto" ? 1.9 : 1.4, "#241c52");
    }
    g.globalAlpha = 1;
  }
  function remover() { if (tela) tela.remove(); tela = g = null; }
  return { criar, limpar, boneco, bola, remover, get g() { return g; } };
})();
