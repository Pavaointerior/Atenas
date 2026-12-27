"use strict";
// Ataques como estados: carregar, soltar, recuperar.
(() => {
  const C = FX.CFG, A = FX.Acoes, E = A.estados;
  const mao = (i) => () => FX.Boneco.pts[i];

  // mira no Sócrates; sem ele, num ponto à frente
  function mira(e) {
    const s = FX.Poderes.socrates();
    const alvo = s || { x: FX.lim(e.x + e.face * 160, 0, FX.Mundo.W), y: e.y - 30 - Math.random() * 60 };
    e.face = Math.sign(alvo.x - e.x) || e.face;
    return alvo;
  }

  E.orbe = (e) => {
    const m = mao(4)();
    if (e.t < .55) {
      mira(e);
      FX.Desenho.bola(m.x + e.face * 4, m.y, 1 + e.t * 9, "rgba(255,170,40,.8)");
      if (Math.random() < .6) FX.Poderes.faiscas(m.x, m.y, 1, 70);
      return [FX.Poses.carregar(e.f), 1.6];
    }
    if (!e.d.foi) { e.d.foi = true; FX.Poderes.orbe(m.x + e.face * 5, m.y, mira(e)); }
    if (e.t > .95) A.ir(e, "parado");
    return [FX.Poses.disparar(), 2.8];
  };
  E.raio = (e) => {
    if (!e.d.foi && e.t > .25) { e.d.foi = true; FX.Poderes.relampago(mao(4), mira(e), .6); }
    if (e.t > 1) A.ir(e, "parado");
    return [FX.Poses.raio(e.f), 2];
  };
  // pula e soca o chão: onda de choque
  E.impacto = (e, dt) => {
    if (e.t < .12) return [FX.Poses.agachar(), 2.4];
    if (!e.d.no) {
      if (!e.d.foi) { e.d.foi = true; e.d.chao = e.y; e.vy = -470; }
      e.vy += C.gravidade * dt * (e.vy > 0 ? 2.6 : 1);
      e.y += e.vy * dt;
      if (e.y >= e.d.chao) {
        e.y = e.d.chao; e.d.no = e.t;
        FX.Poderes.onda(e.x, e.y);
      }
      return [e.vy < 0 ? FX.Poses.subindo() : FX.Poses.socoChao(), 2];
    }
    if (e.t - e.d.no > .45) A.ir(e, "parado");
    return [FX.Poses.socoChao(), 3];
  };
  // arrancada: atravessa o alvo deixando sombras
  E.investida = (e, dt) => {
    if (e.t < .3) { e.d.alvo = mira(e); return [FX.Poses.carregar(e.f), 2]; }
    if (!e.d.dir) {
      const dx = e.d.alvo.x - e.x, dy = e.d.alvo.y + C.altura / 2 - e.y, d = Math.hypot(dx, dy) || 1;
      e.d.dir = { x: dx / d, y: dy / d, falta: d + 50 };
      e.apoio = null;
    }
    const v = 900, k = e.d.dir;
    e.x += k.x * v * dt; e.y = Math.min(FX.Mundo.H, e.y + k.y * v * dt); k.falta -= v * dt;
    FX.Poderes.sombra(FX.Boneco.pts);
    const s = FX.Poderes.socrates();
    if (!e.d.bateu && s && Math.hypot(s.x - e.x, s.y - (e.y - C.altura / 2)) < s.r + 14) {
      e.d.bateu = true;
      FX.Poderes.atingir(k.x * 900 || 600, -500);
      FX.Poderes.faiscas(s.x, s.y, 30, 260);
    }
    if (k.falta <= 0) { e.vx = k.x * 180; e.vy = k.y * 120; A.ir(e, "ar", {}); }
    const pose = FX.Poses.disparar();
    pose.r = .7;
    return [pose, 3];
  };
})();
