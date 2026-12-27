"use strict";
// Poderes (originais) e partículas. Todos saem do corpo e acompanham as mãos.
FX.Poderes = (() => {
  let parts = [], tiros = [], ondas = [], rastro = [], raio = null;

  // o Sócrates, se estiver na tela
  function socrates() {
    const el = document.querySelector("#mascote");
    if (!el || typeof Mascote === "undefined") return null;
    const r = el.getBoundingClientRect();
    return r.width ? { x: r.left + r.width / 2, y: r.top + r.height / 2, r: r.width / 2 } : null;
  }
  function atingir(vx, vy) {
    if (socrates()) Mascote.empurrar(vx, vy);
  }
  function faiscas(x, y, n, forca, cor) {
    for (let i = 0; i < n; i++) {
      const a = Math.random() * Math.PI * 2, v = FX.sorteio(.3, 1) * forca;
      parts.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, vida: FX.sorteio(.25, .6),
        r: FX.sorteio(.8, 2.2), cor: cor || (Math.random() < .5 ? "#ffd75e" : "#ff8a1e") });
    }
    if (parts.length > 160) parts.splice(0, parts.length - 160);
  }
  function orbe(x, y, alvo) {
    const d = Math.hypot(alvo.x - x, alvo.y - y) || 1;
    tiros.push({ x, y, vx: (alvo.x - x) / d * 430, vy: (alvo.y - y) / d * 430, vida: 2.2 });
    faiscas(x, y, 10, 120);
  }
  function relampago(de, alvo, seg) { raio = { de, alvo, vida: seg, bateu: false }; }
  function onda(x, y) {
    ondas.push({ x, y, r: 6, bateu: false });
    faiscas(x, y, 24, 220);
  }
  function sombra(pts) { rastro.push({ pts: pts.map((p) => ({ x: p.x, y: p.y })), vida: .28 }); }

  function quadro(dt) {
    const g = FX.Desenho.g, W = FX.Mundo.W, H = FX.Mundo.H;
    for (const s of rastro) {
      s.vida -= dt;
      FX.Desenho.boneco(s.pts, { face: 1, alfa: Math.max(0, s.vida), cara: "pisca" });
    }
    rastro = rastro.filter((s) => s.vida > 0);

    for (const t of tiros) {
      t.x += t.vx * dt; t.y += t.vy * dt; t.vida -= dt;
      faiscas(t.x, t.y, 1, 40);
      FX.Desenho.bola(t.x, t.y, 8, "rgba(255,138,30,.35)");
      FX.Desenho.bola(t.x, t.y, 4.5, "#ffd75e");
      FX.Desenho.bola(t.x, t.y, 2, "#fff");
      const s = socrates();
      if (s && Math.hypot(s.x - t.x, s.y - t.y) < s.r + 5) {
        atingir(Math.sign(t.vx || 1) * 700, -520); t.vida = 0;
      }
      if (t.vida <= 0 || t.x < 0 || t.x > W || t.y < 0 || t.y > H) { faiscas(t.x, t.y, 26, 200); t.vida = 0; }
    }
    tiros = tiros.filter((t) => t.vida > 0);

    if (raio) {
      raio.vida -= dt;
      const a = raio.de(), b = socrates() || raio.alvo;
      for (const [larg, cor] of [[6, "rgba(110,190,255,.4)"], [2, "#eaf6ff"]]) {
        g.strokeStyle = cor; g.lineWidth = larg; g.beginPath(); g.moveTo(a.x, a.y);
        for (let i = 1; i < 9; i++) {
          const k = i / 9;
          g.lineTo(a.x + (b.x - a.x) * k + FX.sorteio(-7, 7), a.y + (b.y - a.y) * k + FX.sorteio(-7, 7));
        }
        g.lineTo(b.x, b.y); g.stroke();
      }
      faiscas(b.x, b.y, 2, 150, "#9fd4ff");
      if (!raio.bateu && raio.vida < .25) { raio.bateu = true; atingir(Math.sign(b.x - a.x || 1) * 500, -600); }
      if (raio.vida <= 0) raio = null;
    }

    for (const o of ondas) {
      o.r += 330 * dt;
      g.strokeStyle = "rgba(255,200,70," + Math.max(0, 1 - o.r / 120) + ")";
      g.lineWidth = 4; g.beginPath(); g.ellipse(o.x, o.y, o.r, o.r * .35, 0, Math.PI, Math.PI * 2); g.stroke();
      const s = socrates();
      if (s && !o.bateu && Math.hypot(s.x - o.x, s.y - o.y) < o.r + s.r) {
        o.bateu = true; atingir(Math.sign(s.x - o.x || 1) * 420, -780);
      }
    }
    ondas = ondas.filter((o) => o.r < 120);

    for (const p of parts) {
      p.vida -= dt; p.vy += 260 * dt; p.x += p.vx * dt; p.y += p.vy * dt;
      if (p.vida > 0) FX.Desenho.bola(p.x, p.y, p.r * Math.min(1, p.vida * 3), p.cor);
    }
    parts = parts.filter((p) => p.vida > 0);
  }
  function zerar() { parts = []; tiros = []; ondas = []; rastro = []; raio = null; }
  return { socrates, atingir, faiscas, orbe, relampago, onda, sombra, quadro, zerar };
})();
