"use strict";
// Esqueleto: molas nas juntas (andar, pular, voar) e boneco de pano (pancada, arrasto).
FX.Boneco = (() => {
  const C = FX.CFG;
  // juntas: 0 quadril, 1 peito, 2 cabeça, 3-4 braço 1, 5-6 braço 2, 7-8 perna 1, 9-10 perna 2
  const OSSOS = [[0, 1, C.tronco], [1, 2, C.cabeca + 1], [1, 3, C.braco], [3, 4, C.antebraco], [1, 5, C.braco],
    [5, 6, C.antebraco], [0, 7, C.coxa], [7, 8, C.canela], [0, 9, C.coxa], [9, 10, C.canela]];
  const ang = Object.assign({}, FX.Poses.parado(0)), vel = {};
  for (const k in ang) vel[k] = 0;
  let pts = [];

  // as molas dão o "tranco e volta" dos membros
  function mola(alvo, dt, forca) {
    const n = Math.ceil(dt / 0.008), h = dt / n;
    for (let i = 0; i < n; i++) {
      for (const k in ang) {
        vel[k] += ((alvo[k] - ang[k]) * C.rigidez * forca - vel[k] * C.amortece) * h;
        ang[k] += vel[k] * h;
      }
    }
  }

  // monta os pontos a partir dos ângulos; (x, y) é o chão sob o boneco
  function montar(x, y, face, noChao) {
    const a = ang, P = [];
    const vai = (de, t, L) => ({ x: de.x + Math.sin(t) * L * face, y: de.y + Math.cos(t) * L });
    P[0] = { x: 0, y: 0 };
    P[1] = vai(P[0], Math.PI - a.t, C.tronco);
    P[2] = vai(P[1], Math.PI - a.t - a.c, C.cabeca + 1);
    P[3] = vai(P[1], a.b1, C.braco); P[4] = vai(P[3], a.b1 + a.k1, C.antebraco);
    P[5] = vai(P[1], a.b2, C.braco); P[6] = vai(P[5], a.b2 + a.k2, C.antebraco);
    P[7] = vai(P[0], a.p1, C.coxa); P[8] = vai(P[7], a.p1 - a.j1, C.canela);
    P[9] = vai(P[0], a.p2, C.coxa); P[10] = vai(P[9], a.p2 - a.j2, C.canela);
    // no chão, o ponto mais baixo encosta; no ar, o quadril fica fixo
    const desce = noChao ? Math.max(P[0].y, P[7].y, P[8].y, P[9].y, P[10].y) : C.coxa + C.canela - 1;
    const cx = x, cy = y - C.altura / 2, s = Math.sin(a.r * face), c = Math.cos(a.r * face);
    pts = P.map((p, i) => {
      let px = x + p.x, py = y - desce + p.y;
      if (a.r) {
        const dx = px - cx, dy = py - cy;
        px = cx + dx * c - dy * s; py = cy + dx * s + dy * c;
      }
      const velho = pts[i] || { x: px, y: py };
      return { x: px, y: py, ax: velho.x, ay: velho.y };
    });
    return pts;
  }

  // dá um empurrão nos pontos (o Verlet guarda a velocidade na posição antiga)
  function impulso(vx, vy, giro) {
    const q = pts[0], dt = 1 / 60;
    for (const p of pts) {
      const gx = -(p.y - q.y) * (giro || 0), gy = (p.x - q.x) * (giro || 0);
      p.ax = p.x - (vx + gx) * dt; p.ay = p.y - (vy + gy) * dt;
    }
  }

  // um passo do boneco de pano; devolve o maior impacto do quadro
  function pano(dt, preso) {
    const W = FX.Mundo.W;
    let pancada = 0;
    const passos = 2, h = dt / passos;
    for (let s = 0; s < passos; s++) {
      for (const p of pts) {
        const vx = (p.x - p.ax) * 0.995, vy = (p.y - p.ay) * 0.995;
        p.ax = p.x; p.ay = p.y;
        p.x += vx; p.y += vy + C.gravidade * h * h;
      }
      for (let it = 0; it < 6; it++) {
        if (preso) { const p = pts[preso.i]; p.x = preso.x; p.y = preso.y; }
        for (const [i, j, L] of OSSOS) {
          const a = pts[i], b = pts[j], dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 0.01;
          const m = (d - L) / d / 2;
          a.x += dx * m; a.y += dy * m; b.x -= dx * m; b.y -= dy * m;
        }
      }
      pts.forEach((p, i) => {
        const r = i === 2 ? C.cabeca : 1.5;
        const chao = FX.Mundo.pouso(p.x, p.ay + r, p.y + r);
        if (chao) {
          const vy = (p.y - p.ay) / h;
          pancada = Math.max(pancada, vy);
          const vx = p.x - p.ax;
          p.y = chao.y - r; p.ay = p.y + (vy > 120 ? (p.y - p.ay) * C.quique : 0);
          p.ax = p.x - vx * C.atrito;
        }
        if (p.x < r || p.x > W - r) {
          const vx = (p.x - p.ax) / h;
          pancada = Math.max(pancada, Math.abs(vx));
          p.x = FX.lim(p.x, r, W - r); p.ax = p.x + vx * h * C.quique;
        }
        if (p.y < r) { p.y = r; p.ay = p.y; }
      });
    }
    return pancada;
  }

  // ao levantar, parte da posição em que ficou caído: transição sem salto
  function copiarDoPano(face) {
    const A = (i, j) => Math.atan2((pts[j].x - pts[i].x) * face, pts[j].y - pts[i].y);
    const perto = (a, ref) => a - Math.PI * 2 * Math.round((a - ref) / (Math.PI * 2));
    ang.t = perto(Math.PI - A(0, 1), 0); ang.c = perto(Math.PI - A(1, 2) - ang.t, 0);
    ang.b1 = perto(A(1, 3), 0); ang.k1 = perto(A(3, 4) - ang.b1, 0);
    ang.b2 = perto(A(1, 5), 0); ang.k2 = perto(A(5, 6) - ang.b2, 0);
    ang.p1 = perto(A(0, 7), 0); ang.j1 = perto(ang.p1 - A(7, 8), 0);
    ang.p2 = perto(A(0, 9), 0); ang.j2 = perto(ang.p2 - A(9, 10), 0);
    ang.r = 0;
    for (const k in vel) vel[k] = 0;
  }

  return { ang, mola, montar, impulso, pano, copiarDoPano, get pts() { return pts; } };
})();
