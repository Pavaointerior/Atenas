"use strict";
// O que o Faísco enxerga da tela: chão, paredes e plataformas (topo das coisas).
FX.Mundo = (() => {
  const SELETOR = "#conversa > *, .tela-chat .coluna > header, .escrever .caixa";
  let W = 0, H = 0, plataformas = [], lido = 0;

  function ler(t) {
    const vv = window.visualViewport;
    W = innerWidth; H = vv ? Math.min(innerHeight, vv.height + vv.offsetTop) : innerHeight;
    if (t - lido < 300) return;
    lido = t;
    plataformas = [];
    for (const no of document.querySelectorAll(SELETOR)) {
      const r = no.getBoundingClientRect();
      if (r.width < 30 || r.top < FX.CFG.altura || r.top > H - 8) continue;
      plataformas.push({ no, x1: r.left, x2: r.right, y: r.top });
    }
  }
  // posição atual da plataforma (ela anda quando a conversa rola)
  function atual(p) {
    if (!p.no) return { x1: 0, x2: W, y: H };
    if (!p.no.isConnected) return null;
    const r = p.no.getBoundingClientRect();
    if (r.width < 30 || r.top < 0 || r.top > H) return null;
    return { x1: r.left, x2: r.right, y: r.top };
  }
  // primeira superfície que os pés cruzam ao descer de y0 até y1
  function pouso(x, y0, y1) {
    let achou = null;
    for (const p of plataformas) {
      if (x >= p.x1 && x <= p.x2 && y0 <= p.y + 1 && y1 >= p.y && (!achou || p.y < achou.y)) achou = p;
    }
    if (!achou && y1 >= H) achou = { no: null, x1: 0, x2: W, y: H };
    return achou;
  }
  // quina de plataforma ao alcance das mãos
  function quina(x, maoY) {
    for (const p of plataformas) {
      if (Math.abs(maoY - p.y) > 9) continue;
      if (Math.abs(x - p.x1) < 10 && p.x1 > 12) return { p, x: p.x1, lado: 1 };
      if (Math.abs(x - p.x2) < 10 && p.x2 < W - 12) return { p, x: p.x2, lado: -1 };
    }
    return null;
  }
  return {
    ler, atual, pouso, quina,
    get W() { return W; }, get H() { return H; },
    get plataformas() { return plataformas; }
  };
})();
