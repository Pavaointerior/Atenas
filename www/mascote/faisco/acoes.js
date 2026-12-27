"use strict";
// O que ele faz em cada estado. `e` é o corpo do Faísco (ver faisco.js).
FX.Acoes = (() => {
  const C = FX.CFG, M = () => FX.Mundo, S = () => FX.sorteio;

  function ir(e, estado, dados) {
    e.estado = estado; e.t = 0; e.d = dados || {};
  }
  function pular(e, vx, vy, mortal) {
    e.vx = vx; e.vy = vy; e.apoio = null;
    if (vx) e.face = Math.sign(vx);
    ir(e, "ar", { mortal: mortal ? Math.PI * 2 : 0, dur: -2 * vy / C.gravidade });
  }
  // calcula o pulo que termina em (x, y)
  function pularPara(e, x, y) {
    const topo = Math.min(y, e.y) - 24, g = C.gravidade;
    const vy = -Math.sqrt(2 * g * (e.y - topo));
    const tempo = -vy / g + Math.sqrt(2 * (y - topo) / g);
    pular(e, (x - e.x) / tempo, vy, Math.random() < .35);
  }

  // cada estado: atualiza o corpo e devolve [pose, rigidez]
  const estados = {
    parado(e) {
      e.vx = 0;
      return [FX.Poses.parado(e.f), 1];
    },
    andar(e, dt) {
      const falta = e.d.x - e.x, v = e.d.correr ? C.correr : C.andar;
      e.face = Math.sign(falta) || e.face;
      e.vx += (e.face * v - e.vx) * Math.min(1, 8 * dt);
      e.x += e.vx * dt;
      e.f += dt * (e.d.correr ? 15 : 8.5);
      if (Math.abs(falta) < 5) {
        const depois = e.d.depois;
        ir(e, "parado");
        if (depois) depois();
      }
      return [e.d.correr || e.estado !== "andar" ? FX.Poses.correr(e.f) : FX.Poses.andar(e.f), 1.6];
    },
    preparar(e) {
      if (e.t > .13) pularPara(e, e.d.x, e.d.y);
      return [FX.Poses.agachar(), 2.4];
    },
    ar(e, dt) {
      const y0 = e.y;
      e.vy += C.gravidade * dt;
      e.x += e.vx * dt; e.y += e.vy * dt;
      const q = e.t > .1 && e.vy > -60 && M().quina(e.x, e.y - C.altura);
      if (q) {
        e.apoio = q.p; e.face = q.lado; e.vx = e.vy = 0;
        ir(e, "pendurado", { x: q.x });
      }
      const chao = e.vy > 0 && M().pouso(e.x, y0, e.y);
      if (chao) {
        const forte = e.vy > 520;
        e.y = chao.y; e.apoio = chao; e.vy = 0;
        if (forte) FX.Poderes.faiscas(e.x, e.y, 8, 90, "#cfc8ff");
        ir(e, "pouso", { dur: forte ? .3 : .12 });
      }
      const pose = e.vy < 0 ? FX.Poses.subindo() : FX.Poses.caindo(e.f);
      if (e.d.mortal) {
        pose.r = e.d.mortal * FX.lim(e.t / (e.d.dur * .85), 0, 1);
        if (e.t < e.d.dur * .75) Object.assign(pose, FX.Poses.agachar(), { r: pose.r });
        return [pose, 2.5];
      }
      return [pose, 1.2];
    },
    pouso(e, dt) {
      e.vx *= Math.max(0, 1 - 10 * dt); e.x += e.vx * dt;
      if (e.t > e.d.dur) ir(e, "parado");
      return [FX.Poses.pouso(), 2.2];
    },
    voar(e, dt) {
      const dx = e.d.x - e.x, dy = e.d.y - e.y, d = Math.hypot(dx, dy) || 1;
      const v = Math.min(C.voo, d * 3);
      e.vx += (dx / d * v - e.vx) * Math.min(1, 3 * dt);
      e.vy += (dy / d * v - e.vy) * Math.min(1, 3 * dt);
      e.x += e.vx * dt; e.y += e.vy * dt;
      if (Math.abs(e.vx) > 20) e.face = Math.sign(e.vx);
      if (Math.random() < .5) FX.Poderes.faiscas(e.x - e.vx * .03, e.y - 6, 1, 25);
      if (d < 16 || e.t > 4) {
        if (e.d.voltas-- > 0) { e.d.x = S()(20, M().W - 20); e.d.y = S()(80, M().H * .75); e.t = 0; }
        else ir(e, "ar", {});
      }
      const pose = FX.Poses.voar(e.f);
      // deita o corpo na direção do voo
      const rapidez = Math.hypot(e.vx, e.vy) / C.voo;
      pose.r = FX.lim(Math.atan2(Math.abs(e.vx), -e.vy), 0, 2.4) * FX.lim(rapidez, 0, 1) * .85;
      return [pose, .9];
    },
    escalar(e, dt) {
      e.x = e.face > 0 ? M().W - C.meiaLargura : C.meiaLargura;
      e.y -= C.escalar * dt;
      e.f += dt * 9;
      if (e.t > e.d.dur || e.y < C.altura + 30) {
        const r = Math.random();
        if (r < .5) pular(e, -e.face * S()(150, 260), -S()(250, 420), true);
        else if (r < .8) voar(e);
        else ir(e, "ar", {});
      }
      return [FX.Poses.escalar(e.f), 1.3];
    },
    pendurado(e) {
      const p = e.apoio && M().atual(e.apoio);
      if (!p) { ir(e, "ar", {}); return [FX.Poses.caindo(e.f), 1]; }
      e.x = e.d.x - e.face * 4; e.y = p.y + C.altura - 3;
      if (e.t > .7) {
        e.y = p.y; e.x = e.d.x + e.face * 12;
        ir(e, "pouso", { dur: .28 });
      }
      return [FX.Poses.pendurado(e.f), 1.4];
    },
    sentar(e) {
      if (e.t > e.d.dur) ir(e, "parado");
      return [FX.Poses.sentar(e.f), .7];
    },
    comemorar(e) {
      if (e.t > 1.1) ir(e, "parado");
      return [FX.Poses.comemorar(e.f), 1.5];
    }
  };

  function voar(e) {
    e.apoio = null; e.vy = -160;
    ir(e, "voar", { x: S()(20, M().W - 20), y: S()(80, M().H * .7), voltas: Math.floor(S()(0, 3)) });
    FX.Poderes.faiscas(e.x, e.y, 14, 130);
  }

  return { estados, ir, pular, pularPara, voar };
})();
