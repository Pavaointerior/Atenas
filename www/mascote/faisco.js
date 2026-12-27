"use strict";
// Faísco — junta as peças de /mascote/faisco/ e roda o laço.
(() => {
  const C = FX.CFG;
  const e = { x: 0, y: 0, vx: 0, vy: 0, face: -1, estado: "ar", t: 0, f: 0, d: {}, apoio: null };
  let raf = 0, ativo = false, antes = 0, parado = 0, tonto = 0, piscaEm = 2, hora = 0;

  // vira boneco de pano (arrasto, arremesso, pancada)
  function desmontar_(vx, vy) {
    if (e.estado !== "pano") FX.Boneco.impulso(vx, vy, vx * .012);
    e.apoio = null; parado = 0;
    FX.Acoes.ir(e, "pano", {});
  }
  function pegar() {
    e.apoio = null; parado = 0;
    FX.Acoes.ir(e, "pano", {});
  }
  function soltar(moveu, vel) {
    if (!moveu) {
      // cutucada: leva um susto e pula
      if (e.estado === "parado" || e.estado === "andar" || e.estado === "sentar")
        FX.Acoes.pular(e, FX.sorteio(-90, 90), -430, true);
      else if (e.estado !== "pano") FX.Acoes.voar(e);
      return;
    }
    const v = Math.hypot(vel.x, vel.y);
    if (v > C.lancaDuro) {
      const k = Math.min(1, 2200 / v);
      FX.Boneco.impulso(vel.x * k, vel.y * k, vel.x * k * .008);
    } else {
      // solto devagar: se recompõe no ar e cai em pé
      const q = FX.Boneco.pts[0];
      FX.Boneco.copiarDoPano(e.face);
      e.x = q.x; e.y = q.y + C.coxa + C.canela; e.vx = vel.x * .5; e.vy = vel.y * .5;
      FX.Acoes.ir(e, "ar", {});
    }
  }

  function quadroPano(dt) {
    const pancada = FX.Boneco.pano(dt, FX.Toque.preso);
    const pts = FX.Boneco.pts, q = pts[0];
    if (pancada > 900) { tonto = hora + 1.6; FX.Poderes.faiscas(q.x, q.y, 10, 140, "#cfc8ff"); }
    const quieto = !FX.Toque.preso && pts.every((p) => Math.hypot(p.x - p.ax, p.y - p.ay) < .5);
    parado = quieto ? parado + dt : 0;
    e.t += dt;
    if (parado > .5 || (!FX.Toque.preso && e.t > 6)) {
      FX.Boneco.copiarDoPano(e.face);
      const baixo = Math.max(...pts.map((p) => p.y));
      e.x = q.x; e.y = baixo + 1.5; e.vx = e.vy = 0;
      e.apoio = FX.Mundo.pouso(e.x, e.y - 8, e.y + 3);
      if (e.apoio) { e.y = e.apoio.y; FX.Acoes.ir(e, "pouso", { dur: .7 }); }
      else FX.Acoes.ir(e, "ar", {});
    }
  }

  function quadroMola(dt, t) {
    const noChao = ["parado", "andar", "preparar", "pouso", "sentar", "comemorar", "orbe", "raio"].includes(e.estado);
    // o chão some ou anda quando a conversa rola
    if (noChao || (e.estado === "impacto" && !e.d.foi)) {
      const p = e.apoio && FX.Mundo.atual(e.apoio);
      if (!p || e.x < p.x1 - 2 || e.x > p.x2 + 2) { e.apoio = null; e.vy = 0; FX.Acoes.ir(e, "ar", {}); }
      else e.y = p.y;
    }
    e.t += dt;
    const [pose, forca] = FX.Acoes.estados[e.estado](e, dt);
    FX.Boneco.mola(pose, dt, forca);
    if (e.estado !== "ar" && e.estado !== "voar" && Math.abs(FX.Boneco.ang.r) > 3) FX.Boneco.ang.r = 0;

    const m = C.meiaLargura, W = FX.Mundo.W;
    if (e.x < m || e.x > W - m) {
      e.x = FX.lim(e.x, m, W - m);
      if (e.estado === "ar" || e.estado === "voar") e.vx = -e.vx * .5;
      else if (e.estado === "andar") e.d.x = e.x;
    }
    if (e.y < C.altura) { e.y = C.altura; e.vy = Math.abs(e.vy) * .3; }
    if (e.y > FX.Mundo.H) { e.y = FX.Mundo.H; e.vy = 0; }
    const chao = noChao || e.estado === "impacto" && e.d.no;
    FX.Boneco.montar(e.x, e.y, e.face, chao);
  }

  // Sócrates arremessado derruba o Faísco
  function trombada() {
    if (e.estado === "pano" || e.estado === "investida" || typeof Mascote === "undefined") return;
    const s = FX.Poderes.socrates();
    if (!s || Mascote.estado !== "fisica") return;
    const q = FX.Boneco.pts[1];
    if (Math.hypot(s.x - q.x, s.y - q.y) < s.r + 8) {
      tonto = hora + 1.4;
      desmontar_(Math.sign(q.x - s.x || 1) * 420, -380);
    }
  }

  function laco(t) {
    raf = requestAnimationFrame(laco);
    const dt = Math.min((t - antes) / 1000 || 0, 1 / 30);
    antes = t;
    if (!dt) return;
    FX.Mundo.ler(t);
    FX.Desenho.limpar();
    e.f += dt; hora += dt;
    if (e.estado === "pano") quadroPano(dt);
    else {
      FX.Cerebro.pensar(e, t);
      quadroMola(dt, t);
      trombada();
    }
    let cara = "";
    if (hora < tonto) cara = "tonto";
    else if (e.estado === "pano") cara = "susto";
    else if (["orbe", "raio", "impacto", "investida"].includes(e.estado)) cara = "bravo";
    else if (hora > piscaEm) { cara = "pisca"; if (hora > piscaEm + .12) piscaEm = hora + FX.sorteio(1.5, 4); }
    FX.Desenho.boneco(FX.Boneco.pts, { face: e.face, cara });
    FX.Poderes.quadro(dt);
    FX.Toque.seguir(FX.Boneco.pts);
  }

  function montar() {
    if (ativo) return;
    ativo = true;
    FX.Desenho.criar();
    FX.Toque.criar(e, pegar, soltar);
    FX.Mundo.ler(performance.now());
    e.x = FX.Mundo.W * .7; e.y = FX.Mundo.H * .35; e.vx = e.vy = 0; e.apoio = null;
    FX.Acoes.ir(e, "ar", {});
    FX.Boneco.montar(e.x, e.y, e.face, false);
    antes = performance.now();
    raf = requestAnimationFrame(laco);
  }
  function desmontar() {
    if (!ativo) return;
    ativo = false;
    cancelAnimationFrame(raf);
    FX.Poderes.zerar(); FX.Toque.remover(); FX.Desenho.remover();
  }
  function ajustar() {
    let ligado = true;
    try {
      const c = JSON.parse(localStorage.getItem("atenas-mascotes") || "{}");
      ligado = c.faisco !== false && c.faisco !== 0;
    } catch (x) { /* sem armazenamento */ }
    if (ligado) montar(); else desmontar();
  }
  addEventListener("atenas:mascotes", ajustar);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ajustar);
  else ajustar();
})();
