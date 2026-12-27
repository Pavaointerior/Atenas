"use strict";
// Pegar, sacudir, arremessar e cutucar com o dedo.
FX.Toque = (() => {
  let alvo = null, preso = null, ini = null, vel = { x: 0, y: 0 }, ult = null, mexe = null, fim = null;

  function criar(e, aoPegar, aoSoltar) {
    alvo = document.createElement("div");
    alvo.className = "faisco-alvo";
    document.body.appendChild(alvo);
    alvo.addEventListener("pointerdown", (ev) => {
      ev.preventDefault();
      try { alvo.setPointerCapture(ev.pointerId); } catch (x) { /* sem captura */ }
      let i = 0, menor = 1e9;
      FX.Boneco.pts.forEach((p, n) => {
        const d = Math.hypot(p.x - ev.clientX, p.y - ev.clientY);
        if (d < menor) { menor = d; i = n; }
      });
      preso = { i, x: ev.clientX, y: ev.clientY };
      ini = { x: ev.clientX, y: ev.clientY, moveu: false };
      ult = { x: ev.clientX, y: ev.clientY, t: ev.timeStamp };
      vel = { x: 0, y: 0 };
    });
    // move e solta escutados na janela: o dedo nunca "escapa" do boneco
    mexe = (ev) => {
      if (!preso) return;
      preso.x = ev.clientX; preso.y = ev.clientY;
      if (!ini.moveu && Math.hypot(ev.clientX - ini.x, ev.clientY - ini.y) > 6) { ini.moveu = true; aoPegar(); }
      const dt = (ev.timeStamp - ult.t) / 1000;
      if (dt > .004) {
        vel = { x: (ev.clientX - ult.x) / dt, y: (ev.clientY - ult.y) / dt };
        ult = { x: ev.clientX, y: ev.clientY, t: ev.timeStamp };
      }
    };
    fim = () => {
      if (!preso) return;
      const moveu = ini.moveu;
      preso = null;
      aoSoltar(moveu, vel);
    };
    addEventListener("pointermove", mexe);
    addEventListener("pointerup", fim);
    addEventListener("pointercancel", fim);
  }
  function seguir(pts) {
    if (preso) return;
    const q = pts[1];
    alvo.style.transform = "translate(" + (q.x - 22) + "px," + (q.y - 24) + "px)";
  }
  function remover() {
    removeEventListener("pointermove", mexe);
    removeEventListener("pointerup", fim);
    removeEventListener("pointercancel", fim);
    if (alvo) alvo.remove(); alvo = preso = null; }
  return { criar, seguir, remover, get preso() { return preso && ini.moveu ? preso : null; } };
})();
