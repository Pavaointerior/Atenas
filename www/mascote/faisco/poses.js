"use strict";
// Poses em radianos. 0 = membro para baixo; positivo = para a frente.
// t tronco, c cabeça, b braço, k cotovelo, p coxa, j joelho, r giro do corpo.
FX.Poses = (() => {
  const base = { t: 0, c: 0, b1: .25, k1: .35, b2: -.25, k2: .35, p1: .16, j1: .08, p2: -.16, j2: .08, r: 0 };
  const P = (o) => Object.assign({}, base, o);
  const { sin, cos, max } = Math;

  return {
    parado: (f) => P({ t: .03 * sin(f * 2), c: .08 * sin(f * .9), b1: .22 + .05 * sin(f * 2), b2: -.22 - .05 * sin(f * 2),
      p1: .2, p2: -.2, j1: .1 + .05 * sin(f * 2), j2: .1 + .05 * sin(f * 2) }),
    andar: (f) => P({ t: .08, b1: -.5 * sin(f), b2: .5 * sin(f), k1: .4, k2: .4,
      p1: .55 * sin(f), p2: -.55 * sin(f), j1: .7 * max(0, cos(f)), j2: .7 * max(0, -cos(f)) }),
    correr: (f) => P({ t: .42, c: -.2, b1: -1.15 * sin(f), b2: 1.15 * sin(f), k1: 1.5, k2: 1.5,
      p1: .25 + 1 * sin(f), p2: .25 - 1 * sin(f), j1: .25 + 1.6 * max(0, cos(f)), j2: .25 + 1.6 * max(0, -cos(f)) }),
    agachar: () => P({ t: .55, c: -.3, b1: -.7, b2: -1, k1: .5, k2: .5, p1: 1.1, j1: 2, p2: .7, j2: 1.9 }),
    subindo: () => P({ t: .1, c: -.15, b1: 2.6, b2: -.5, k1: .3, k2: .9, p1: 1.2, j1: 1.8, p2: -.35, j2: .5 }),
    caindo: (f) => P({ t: -.08, b1: 2.1 + .25 * sin(f * 9), b2: -2 - .25 * sin(f * 9), k1: .5, k2: -.5,
      p1: .6, j1: .9, p2: -.3, j2: .7 }),
    pouso: () => P({ t: .7, c: -.45, b1: .5, k1: .1, b2: -1.7, k2: .4, p1: 1.35, j1: 2.3, p2: -.25, j2: 1.6 }),
    voar: (f) => P({ t: .1, c: -.1, b1: -.55, b2: -.8, k1: .2, k2: .2, p1: -.15 + .08 * sin(f * 7), j1: .5,
      p2: -.4 - .08 * sin(f * 7), j2: .3 }),
    escalar: (f) => P({ t: .12, c: -.3, b1: 2.5 + .5 * sin(f), b2: 2.5 - .5 * sin(f), k1: .5 - .4 * sin(f), k2: .5 + .4 * sin(f),
      p1: .9 - .6 * sin(f), j1: 1.6 - .7 * sin(f), p2: .9 + .6 * sin(f), j2: 1.6 + .7 * sin(f) }),
    pendurado: (f) => P({ t: .05, c: -.2, b1: 3, b2: 2.85, k1: .1, k2: .2, p1: .15 * sin(f * 3), j1: .3,
      p2: -.15 * sin(f * 3), j2: .4 }),
    sentar: (f) => P({ t: -.22, c: .12 * sin(f), b1: -.75, b2: -.9, k1: .25, k2: .25, p1: 1.55, j1: 1.3 + .25 * sin(f * 3),
      p2: 1.4, j2: 1.3 - .25 * sin(f * 3) }),
    comemorar: (f) => P({ c: -.2, b1: 2.7 + .3 * sin(f * 12), b2: -2.7 - .3 * sin(f * 12), k1: .2, k2: -.2,
      p1: .35, p2: -.35, j1: .3 + .3 * sin(f * 12), j2: .3 + .3 * sin(f * 12) }),
    carregar: (f) => P({ t: -.18 + .03 * sin(f * 30), c: .1, b1: -.9, b2: -1.3, k1: 1.7, k2: 1.6, p1: .75, j1: .9, p2: -.55, j2: .5 }),
    disparar: () => P({ t: .35, c: -.15, b1: 1.6, b2: 1.45, k1: .02, k2: .1, p1: .85, j1: 1, p2: -.65, j2: .25 }),
    raio: (f) => P({ t: -.1, c: -.1, b1: 1.75 + .04 * sin(f * 40), k1: 0, b2: -.6, k2: 1.2, p1: .45, j1: .4, p2: -.45, j2: .25 }),
    socoChao: () => P({ t: .95, c: -.6, b1: .35, k1: 0, b2: -2, k2: .3, p1: 1.45, j1: 2.45, p2: -.35, j2: 1.7 })
  };
})();
