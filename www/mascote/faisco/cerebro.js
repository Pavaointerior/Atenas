"use strict";
// Vontade própria: quando está parado, sorteia o que fazer.
FX.Cerebro = (() => {
  const C = FX.CFG, S = (a, b) => FX.sorteio(a, b);
  let proximo = 0, ultimoPoder = 0;

  function atacar(e, t) {
    ultimoPoder = t;
    const nomes = ["orbe", "raio", "impacto", "investida"];
    FX.Acoes.ir(e, nomes[Math.floor(Math.random() * nomes.length)]);
  }
  function subir(e) {
    const W = FX.Mundo.W;
    const acima = FX.Mundo.plataformas.filter((p) => p.y < e.y - 20 && p.y > e.y - C.puloMax);
    if (!acima.length) return false;
    const p = acima[Math.floor(Math.random() * acima.length)];
    const x = FX.lim(e.x + S(-90, 90), p.x1 + 10, Math.min(p.x2, W) - 10);
    FX.Acoes.ir(e, "preparar", { x, y: p.y });
    return true;
  }
  function pensar(e, t) {
    if (e.estado !== "parado") { proximo = t + S(C.pensaMin, C.pensaMax); return; }
    if (t < proximo) return;
    const A = FX.Acoes, W = FX.Mundo.W, p = e.apoio || { x1: 0, x2: W };
    const r = Math.random();
    if (r < .2 && t - ultimoPoder > C.poderPausa) atacar(e, t);
    else if (r < .38) A.ir(e, "andar", { x: FX.lim(e.x + S(-110, 110), 12, W - 12) });
    else if (r < .52) A.ir(e, "andar", { x: S(12, W - 12), correr: true });
    else if (r < .66) { if (!subir(e)) A.ir(e, "preparar", { x: FX.lim(e.x + S(-130, 130), 12, W - 12), y: e.y }); }
    else if (r < .76) A.voar(e);
    else if (r < .86) {
      const dir = e.x < W / 2 ? -1 : 1;
      A.ir(e, "andar", { x: dir < 0 ? C.meiaLargura + 2 : W - C.meiaLargura - 2, correr: true,
        depois: () => { e.face = dir; e.apoio = null; A.ir(e, "escalar", { dur: S(1.5, 5) }); } });
    } else if (r < .92) A.ir(e, "sentar", { dur: S(2, 5) });
    else if (r < .95) A.ir(e, "comemorar");
    else if (p.no) A.ir(e, "andar", { x: Math.random() < .5 ? p.x1 - 12 : p.x2 + 12 }); // desce pela beirada
    else A.ir(e, "preparar", { x: e.x, y: e.y });
    proximo = t + S(C.pensaMin, C.pensaMax);
  }
  return { pensar };
})();
