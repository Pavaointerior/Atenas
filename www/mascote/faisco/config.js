"use strict";
// Faísco: medidas e ajustes. Mexa aqui para afinar o jeito dele.
window.FX = window.FX || {};
FX.CFG = {
  // corpo (px)
  cabeca: 7.5, tronco: 12, braco: 7, antebraco: 7, coxa: 8.5, canela: 8.5,
  meiaLargura: 7, altura: 46,
  // movimento (px/s)
  gravidade: 1300, andar: 55, correr: 165, voo: 290, escalar: 46,
  puloMax: 130,            // altura máxima de um pulo
  // mola das juntas: rigidez alta = seco; amortecimento baixo = balança mais
  rigidez: 260, amortece: 23,
  // boneco de pano
  lancaDuro: 850,          // acima disso, ao ser solto, voa desmontado
  quique: 0.35, atrito: 0.82,
  // vontade própria
  pensaMin: 500, pensaMax: 2200, poderPausa: 4500
};
FX.lim = (v, a, b) => Math.max(a, Math.min(b, v));
FX.sorteio = (a, b) => a + Math.random() * (b - a);
