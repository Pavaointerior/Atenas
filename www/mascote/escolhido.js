"use strict";

// O Escolhido — segundo mascote do Atenas.
// Stickman preto com contorno branco. Sem fala e sem autonomia: só faz o que
// o usuário manda (arrastar, arremessar, tocar) e reage a pancada.
// Física e animação dos membros aqui; o desenho em /mascote/escolhido.svg.
const Escolhido = (() => {
  const CFG = {
    // física
    gravidade: 1500, restituicao: 0.72, atritoAr: 0.42, atritoChao: 2.6,
    quicarMin: 140, arrastarMin: 4, lancaMin: 380, velMax: 3200,
    giroPorImpacto: 2.8, giroAr: 2.6, giroMax: 4200, rolagem: 1.7,
    repouso: 0.45, alinharVel: 7,
    // corpo
    alturaAvatar: 400, larguraAvatar: 240,
    // andar
    passoVel: 190, passoMin: 700, passoMax: 2000, passoFreq: 7.2,
    // voo
    vooGravidade: 0.06, vooAtrito: 0.9, vooImpulso: 620,
    vooTempoMin: 1500, vooTempoMax: 3000, vooFlutua: 0.3,
    // poderes
    poderCooldown: 1800, fogoTempo: 1400, geloTempo: 1600,
    laserTempo: 700, auraTempo: 1100, anelTempo: 600,
    // reação
    reacaoCooldown: 280, caraDor: 320,
    tontoImpacto: 1300, tontoDuplo: 900, tontoDuploImp: 500,
    tontoDuracao: 1900,
    // interação
    empurrao: 380, baterPoder: 150, baterPoderP: 0.85, toqueSalto: 420,
    // animação (graus)
    an: { braco: 16, quadril: 20, joelho: 34, suavidade: 11 }
  };

  let el, giro, esc, svg;
  let gGeral, gCabeca, gBracoE, gBracoD, gPernaE, gPernaD, gJoelhoE, gJoelhoD;
  let gChamaE, gChamaD, gLaser, gGelo, gAura, gAnel;
  let x = 0, y = 0, vx = 0, vy = 0, ang = 0, vAng = 0;
  let w = 64, h = 107, W = 0, H = 0;
  let estado = 'parado', arrastando = false, moveu = false;
  let inicio = null, ultimo = null;
  let tAnt = 0, tReacao = 0, tUltImp = 0, tGirado = 0;
  let tontoAte = 0, quieto = 0, lado = 1;
  let tVoo = 0, tPasso = 0, tPoder = 0, tCooldown = 0, poderAtual = '';
  let fase = 0, forcaAnim = 0;
  let aBE = 0, aBD = 0, aQE = 0, aQD = 0, aJE = 0, aJD = 0, aCab = 0;
  let raf = 0, ativo = false, alvoColisao = null, tToque = 0;

  const lim = (v, a, b) => Math.max(a, Math.min(b, v));
  const agora = () => performance.now();
  const norm = (g) => ((g + 180) % 360 + 360) % 360 - 180;
  const q = (sel) => (svg ? svg.querySelector(sel) : null);

  function mostrar(no, sim) {
    if (!no) return;
    no.style.display = sim ? '' : 'none';
    no.setAttribute('opacity', sim ? '1' : '0');
  }
  function piscar(no, ms) {
    if (!no) return;
    mostrar(no, true);
    clearTimeout(no._t);
    no._t = setTimeout(() => mostrar(no, false), ms);
  }
  function medir() {
    W = innerWidth; H = innerHeight;
    w = el.offsetWidth || 64; h = el.offsetHeight || 107;
  }
  function pinta() {
    el.style.setProperty('--x', x + 'px');
    el.style.setProperty('--y', y + 'px');
  }
  function dentro() { x = lim(x, 0, Math.max(0, W - w)); y = lim(y, 0, Math.max(0, H - h)); }
  function estado_(v) { estado = v; el.dataset.estado = v; }

  // ---------- poderes (sem fala) ----------
  function poder(nome, ms) {
    if (agora() < tCooldown) return;
    tCooldown = agora() + CFG.poderCooldown;
    poderAtual = nome;
    el.dataset.poder = nome;
    tPoder = agora() + ms;
    if (nome === 'fogo') { piscar(gChamaE, ms); piscar(gChamaD, ms); }
    else if (nome === 'gelo') piscar(gGelo, ms);
    else if (nome === 'laser') piscar(gLaser, ms);
    else if (nome === 'aura') piscar(gAura, ms);
    else if (nome === 'anel') piscar(gAnel, ms);
  }
  function fimPoder() {
    poderAtual = '';
    el.dataset.poder = '';
    mostrar(gChamaE, false); mostrar(gChamaD, false);
    mostrar(gGelo, false); mostrar(gLaser, false);
    mostrar(gAura, false); mostrar(gAnel, false);
  }
  function poderAleatorio() {
    const r = Math.random();
    if (r < 0.34) poder('fogo', CFG.fogoTempo);
    else if (r < 0.58) poder('gelo', CFG.geloTempo);
    else if (r < 0.83) poder('laser', CFG.laserTempo);
    else poder('aura', CFG.auraTempo);
  }

  // ---------- reação ----------
  function cara(nova, ms) {
    el.dataset.cara = nova;
    clearTimeout(el._tcara);
    if (nova !== 'tonto' && ms)
      el._tcara = setTimeout(() => { if (el.dataset.cara === nova) el.dataset.cara = 'normal'; }, ms);
  }
  function tonto() { tontoAte = agora() + CFG.tontoDuracao; cara('tonto'); }
  function saiTonto() {
    tontoAte = 0;
    if (el.dataset.cara === 'tonto') el.dataset.cara = 'normal';
  }
  function bater(l, imp) {
    const t = agora();
    if (t - tReacao < CFG.reacaoCooldown && imp < 420) return;
    tReacao = t;
    el.dataset.lado = l;
    if (esc) {
      esc.classList.remove('bateu'); void esc.offsetWidth; esc.classList.add('bateu');
      setTimeout(() => esc && esc.classList.remove('bateu'), 250);
    }
    if (el.dataset.cara !== 'tonto') cara('dor', CFG.caraDor);
    const forte = imp > CFG.tontoImpacto ||
      (imp > CFG.tontoDuploImp && t - tUltImp < CFG.tontoDuplo);
    tUltImp = t;
    if (imp > CFG.baterPoder && imp <= CFG.tontoImpacto && Math.random() < CFG.baterPoderP)
      poderAleatorio();
    if (forte) tonto();
  }

  // ---------- colisão ----------
  function colidir(maxX, maxY) {
    if (x < 0) { const i = Math.abs(vx); x = 0; vx = i * CFG.restituicao; vAng -= i * CFG.giroPorImpacto; bater('esquerda', i); }
    if (x > maxX) { const i = Math.abs(vx); x = maxX; vx = -i * CFG.restituicao; vAng += i * CFG.giroPorImpacto; bater('direita', i); }
    if (y < 0) { const i = Math.abs(vy); y = 0; vy = i * CFG.restituicao; vAng += (vx >= 0 ? 1 : -1) * i * CFG.giroPorImpacto * 0.6; bater('topo', i); }
    if (y > maxY) {
      y = maxY; const i = Math.abs(vy);
      if (i > CFG.quicarMin) {
        vy = -i * CFG.restituicao;
        vAng += (Math.abs(vx) > 40 ? Math.sign(vx) : (Math.random() < .5 ? -1 : 1)) * i * CFG.giroPorImpacto;
        bater('base', i);
      } else { vy = 0; vx *= 0.985; }
    }
    vAng = lim(vAng, -CFG.giroMax, CFG.giroMax);
  }

  function colidirMascote() {
    if (!alvoColisao) return;
    const r = alvoColisao.getBoundingClientRect();
    if (!r.width) return;
    const meu = { x, y, w, h };
    const dele = { x: r.left, y: r.top, w: r.width, h: r.height };
    if (meu.x + meu.w <= dele.x || meu.x >= dele.x + dele.w ||
        meu.y + meu.h <= dele.y || meu.y >= dele.y + dele.h) return;
    const cx = (meu.x + meu.w / 2) - (dele.x + dele.w / 2);
    const cy = (meu.y + meu.h / 2) - (dele.y + dele.h / 2);
    const ox = (meu.w + dele.w) / 2 - Math.abs(cx);
    const oy = (meu.h + dele.h) / 2 - Math.abs(cy);
    if (ox < oy) {
      x += (cx < 0 ? -ox : ox);
      vx = (cx < 0 ? -1 : 1) * Math.max(Math.abs(vx), CFG.empurrao);
      if (window.Mascote && Mascote.empurrar) Mascote.empurrar((cx < 0 ? 1 : -1) * 320, -140);
    } else {
      y += (cy < 0 ? -oy : oy);
      vy = (cy < 0 ? -1 : 1) * Math.max(Math.abs(vy), CFG.empurrao * 0.6);
      if (window.Mascote && Mascote.empurrar) Mascote.empurrar((Math.random() < .5 ? -1 : 1) * 260, -240);
    }
    vAng += (Math.random() < .5 ? -1 : 1) * CFG.empurrao * 0.8;
  }

  // ---------- ações (só por comando) ----------
  function voar() {
    if (estado === 'voando') return;
    ang = 0; vAng = 0;
    estado_('voando');
    tVoo = agora() + CFG.vooTempoMin + Math.random() * (CFG.vooTempoMax - CFG.vooTempoMin);
    vy = -CFG.vooImpulso * (0.8 + Math.random() * 0.5);
    vx = (Math.random() < .5 ? -1 : 1) * (200 + Math.random() * 260);
    poder('aura', CFG.vooTempoMin);
  }
  function teleportar() {
    if (giro) giro.style.transform = 'rotate(0deg)';
    x = 40 + Math.random() * Math.max(0, W - w - 80);
    y = 40 + Math.random() * Math.max(0, H - h - 80);
    vx = vy = vAng = 0; ang = 0;
    dentro(); pinta();
    poder('anel', CFG.anelTempo);
  }
  function andar(dir) {
    if (estado !== 'parado') return;
    estado_('andando');
    tPasso = agora() + CFG.passoMin + Math.random() * (CFG.passoMax - CFG.passoMin);
    lado = dir || (Math.random() < .5 ? -1 : 1);
    vx = lado * CFG.passoVel;
  }

  // ---------- animação ----------
  function alvos() {
    const s = Math.sin(fase), s2 = Math.sin(fase + Math.PI);
    let bE = 0, bD = 0, qE = 0, qD = 0, jE = 0, jD = 0, cab = 0, cor = 0;

    if (estado === 'andando') {
      bE = CFG.an.braco * s; bD = -CFG.an.braco * s;
      qE = CFG.an.quadril * s2; qD = -CFG.an.quadril * s2;
      jE = CFG.an.joelho * Math.max(0, Math.sin(fase + 1.1));
      jD = CFG.an.joelho * Math.max(0, Math.sin(fase + 1.1 + Math.PI));
      cab = Math.sin(fase * 0.5) * 2;
      return { bE, bD, qE, qD, jE, jD, cab, cor };
    }
    if (estado === 'voando') {
      return { bE: 104, bD: -104, qE: -10, qD: 10, jE: 12, jD: 12,
               cab: -5, cor: (vx >= 0 ? 1 : -1) * 10 };
    }
    if (poderAtual === 'fogo') {
      return { bE: 92 + s * 3, bD: -92 - s * 3, qE: 0, qD: 0,
               jE: 0, jD: 0, cab: 0, cor: 0 };
    }
    if (poderAtual === 'gelo') {
      return { bE: -14, bD: 14, qE: -6, qD: 6, jE: 22, jD: 22, cab: 0, cor: 0 };
    }
    if (poderAtual === 'laser') {
      return { bE: 8, bD: -8, qE: 0, qD: 0, jE: 0, jD: 0, cab: -4, cor: 0 };
    }
    if (poderAtual === 'anel') {
      return { bE: 58, bD: -58, qE: 0, qD: 0, jE: 0, jD: 0, cab: 0, cor: 0 };
    }
    if (el.dataset.cara === 'tonto') {
      return { bE: 44 + s * 14, bD: -44 - s * 14, qE: s * 5, qD: s2 * 5,
               jE: 8, jD: 8, cab: s * 8, cor: s * 4 };
    }
    return { bE: 0, bD: 0, qE: 0, qD: 0, jE: 0, jD: 0,
             cab: s * 1.2, cor: 0 };
  }

  function animar(dt) {
    let alvoForca = 0;
    if (estado === 'andando' || estado === 'voando') alvoForca = 1;
    else if (estado === 'fisica') alvoForca = Math.min(1, Math.hypot(vx, vy) / 1200);
    forcaAnim += (alvoForca - forcaAnim) * Math.min(1, 6 * dt);
    fase += dt * (estado === 'andando' ? CFG.passoFreq : estado === 'voando' ? 2.6 : 1.5);

    const a = alvos();
    const k = Math.min(1, CFG.an.suavidade * dt);
    aBE += (a.bE - aBE) * k; aBD += (a.bD - aBD) * k;
    aQE += (a.qE - aQE) * k; aQD += (a.qD - aQD) * k;
    aJE += (a.jE - aJE) * k; aJD += (a.jD - aJD) * k;
    aCab += (a.cab - aCab) * k;

    if (gBracoE) gBracoE.style.transform = 'rotate(' + aBE.toFixed(1) + 'deg)';
    if (gBracoD) gBracoD.style.transform = 'rotate(' + aBD.toFixed(1) + 'deg)';
    if (gPernaE) gPernaE.style.transform = 'rotate(' + aQE.toFixed(1) + 'deg)';
    if (gPernaD) gPernaD.style.transform = 'rotate(' + aQD.toFixed(1) + 'deg)';
    if (gJoelhoE) gJoelhoE.style.transform = 'rotate(' + aJE.toFixed(1) + 'deg)';
    if (gJoelhoD) gJoelhoD.style.transform = 'rotate(' + (-aJD).toFixed(1) + 'deg)';
    if (gCabeca) gCabeca.style.transform = 'rotate(' + aCab.toFixed(1) + 'deg)';
    if (gGeral) {
      const esc2 = 1 + Math.sin(fase) * 0.008 * (1 - forcaAnim);
      gGeral.style.transform = 'rotate(' + a.cor.toFixed(1) + 'deg) scale(' + esc2.toFixed(4) + ')';
    }
    if (poderAtual === 'fogo' && gChamaE && gChamaD) {
      const kk = 1 + Math.sin(fase * 3) * 0.05;
      gChamaE.style.transform = 'scale(' + kk.toFixed(3) + ')';
      gChamaD.style.transform = 'scale(' + (2 - kk).toFixed(3) + ')';
    }
  }

  // ---------- laço ----------
  function passo(t) {
    raf = requestAnimationFrame(passo);
    const dt = Math.min((t - tAnt) / 1000 || 0, 0.05);
    tAnt = t;

    if (tontoAte && t > tontoAte) saiTonto();
    if (tPoder && t > tPoder) { tPoder = 0; fimPoder(); }
    if (arrastando) { animar(dt); return; }

    const maxX = Math.max(0, W - w), maxY = Math.max(0, H - h);

    if (estado === 'voando') {
      vy += CFG.gravidade * CFG.vooGravidade * dt;
      vy += Math.sin(t / 260) * CFG.vooFlutua * dt * 90;
      vx *= Math.max(0, 1 - CFG.vooAtrito * dt);
      x += vx * dt; y += vy * dt;
      if (x < 0) { x = 0; vx = Math.abs(vx); }
      if (x > maxX) { x = maxX; vx = -Math.abs(vx); }
      if (y < 0) { y = 0; vy = Math.abs(vy) * 0.5; }
      if (y > maxY) { y = maxY; vy = -Math.abs(vy) * 0.6; }
      if (t > tVoo) { estado_('parado'); vy = 0; vx *= 0.6; }
      if (giro) giro.style.transform = 'rotate(0deg)';
      pinta(); colidirMascote(); animar(dt);
      return;
    }

    if (estado === 'andando') {
      x += vx * dt;
      if (x < 0) { x = 0; vx = -vx; lado = -lado; }
      if (x > maxX) { x = maxX; vx = -vx; lado = -lado; }
      if (y < maxY) { vy += CFG.gravidade * dt; y = Math.min(maxY, y + vy * dt); }
      else { vy = 0; }
      pinta(); colidirMascote(); animar(dt);
      if (t > tPasso) { estado_('parado'); vx = 0; }
      return;
    }

    if (estado === 'fisica') {
      vy += CFG.gravidade * dt;
      vx *= Math.max(0, 1 - CFG.atritoAr * dt);
      x += vx * dt; y += vy * dt;
      colidir(maxX, maxY);
      if (y >= maxY - 0.5) {
        const alvo2 = (vx / (w / 2)) * 57.2958 * CFG.rolagem;
        vAng += (alvo2 - vAng) * Math.min(1, 9 * dt);
        quieto = Math.abs(vx) < 16 ? quieto + dt : 0;
        if (quieto >= CFG.repouso) { estado_('parado'); quieto = 0; vx = vy = 0; }
      } else {
        quieto = 0;
        vAng *= Math.max(0, 1 - CFG.giroAr * dt);
      }
      ang = norm(ang + vAng * dt);
    } else {
      ang += (0 - ang) * Math.min(1, CFG.alinharVel * dt);
      if (Math.abs(ang) < 0.3) ang = 0;
      vAng = 0;
    }

    if (giro) giro.style.transform = 'rotate(' + ang.toFixed(1) + 'deg)';
    pinta(); colidirMascote(); animar(dt);
  }

  // ---------- arrasto ----------
  function iniciar(ev) {
    arrastando = true; moveu = false;
    inicio = { px: ev.clientX, py: ev.clientY, x, y };
    ultimo = { px: ev.clientX, py: ev.clientY, t: ev.timeStamp };
    vx = vy = vAng = 0; quieto = 0;
    el.dataset.pausa = '1';
    try { ev.currentTarget.setPointerCapture(ev.pointerId); } catch (e) {}
  }
  function mover(ev) {
    if (!arrastando) return;
    const dx = ev.clientX - inicio.px, dy = ev.clientY - inicio.py;
    if (Math.abs(dx) > CFG.arrastarMin || Math.abs(dy) > CFG.arrastarMin) moveu = true;
    x = inicio.x + dx; y = inicio.y + dy;
    dentro(); pinta();
    const dt = (ev.timeStamp - ultimo.t) / 1000;
    if (dt > 0.001) {
      const dvx = (ev.clientX - ultimo.px) / dt;
      vx = dvx * 0.7 + vx * 0.3;
      vy = (ev.clientY - ultimo.py) / dt * 0.7 + vy * 0.3;
      vAng = lim(dvx * 1.6 + vAng * 0.2, -CFG.giroMax, CFG.giroMax);
    }
    ultimo = { px: ev.clientX, py: ev.clientY, t: ev.timeStamp };
  }
  function soltar() {
    if (!arrastando) return;
    arrastando = false; el.dataset.pausa = '0'; tAnt = agora();
    const v = Math.hypot(vx, vy);
    if (v >= CFG.lancaMin) {
      vx = lim(vx, -CFG.velMax, CFG.velMax);
      vy = lim(vy, -CFG.velMax, CFG.velMax);
      estado_('fisica');
      if (v > 1400) poder('fogo', CFG.fogoTempo);
      return;
    }
    vx = vy = vAng = 0;
    if (moveu) { estado_('parado'); return; }
    // toque: um = voa, dois seguidos = teleporta
    const t = agora();
    if (t - tToque < 340) { tToque = 0; teleportar(); }
    else { tToque = t; if (estado !== 'voando') vAng = 0; estado_('parado'); voar(); }
  }

  // ---------- montar / desmontar ----------
  function pegarNos() {
    svg = el.querySelector('svg');
    gGeral = q('#tco-geral'); gCabeca = q('#tco-cabeca');
    gBracoE = q('#tco-braco-e'); gBracoD = q('#tco-braco-d');
    gPernaE = q('#tco-perna-e'); gPernaD = q('#tco-perna-d');
    gJoelhoE = q('#tco-joelho-e'); gJoelhoD = q('#tco-joelho-d');
    gChamaE = q('#tco-chama-e'); gChamaD = q('#tco-chama-d');
    gLaser = q('#tco-laser'); gGelo = q('#tco-gelo');
    gAura = q('#tco-aura'); gAnel = q('#tco-anel');
    ligarPonteiro();
  }
  function ligarPonteiro() {
    if (!svg || svg._ligado) return;
    svg._ligado = true;
    svg.addEventListener('pointerdown', iniciar);
    svg.addEventListener('pointermove', mover);
    svg.addEventListener('pointerup', soltar);
    svg.addEventListener('pointercancel', soltar);
  }
  function ligarSVG() {
    const pend = el.querySelector('.mascote-pend');
    if (!pend || pend.querySelector('svg')) { pegarNos(); return Promise.resolve(); }
    return fetch('/mascote/escolhido.svg', { credentials: 'same-origin' })
      .then((r) => r.text())
      .then((t) => {
        pend.innerHTML = t;
        const sv = pend.querySelector('svg');
        if (sv) { sv.classList.add('mascote-svg'); sv.setAttribute('aria-label', 'O Escolhido'); }
        pegarNos(); medir();
      })
      .catch(() => {});
  }

  function montar(seletor) {
    el = document.querySelector(seletor || '#mascote-escolhido');
    if (!el) return null;
    giro = el.querySelector('.mascote-giro');
    esc = el.querySelector('.mascote-esc');
    ligarSVG();
    W = innerWidth; H = innerHeight; medir();
    x = Math.max(8, W - w - 120); y = Math.max(8, H - h - 140);
    dentro(); pinta(); estado_('parado');
    tAnt = agora();
    alvoColisao = document.querySelector('#mascote');
    raf = requestAnimationFrame(passo);
    ativo = true;
    return Escolhido;
  }
  function desmontar() {
    ativo = false; cancelAnimationFrame(raf); raf = 0;
    if (el && el.parentNode) el.parentNode.removeChild(el);
    el = null;
  }

  return {
    montar, desmontar,
    get estado() { return estado; },
    get ativo() { return ativo; },
    voar, teleportar, andar,
    empurrar(nvx, nvy) {
      if (!ativo) return Escolhido;
      vx = nvx || 600; vy = nvy || -760;
      vAng = lim(vx * 1.6, -CFG.giroMax, CFG.giroMax);
      quieto = 0; estado_('fisica');
      return Escolhido;
    },
    poder,
    config: CFG
  };
})();

// ---- arranque: só se a chave estiver ligada em Ajustes > Mascotes ----
(function () {
  function ligado() {
    try { const c = JSON.parse(localStorage.getItem('atenas-mascotes') || '{}');
      return c.escolhido !== false && c.escolhido !== 0; } catch (e) { return true; }
  }
  function arrancar() {
    if (!ligado()) return;
    if (document.querySelector('#mascote-escolhido')) { Escolhido.montar('#mascote-escolhido'); return; }
    const area = document.querySelector('.tela-chat .coluna') || document.body;
    fetch('/mascote/escolhido.html', { credentials: 'same-origin' })
      .then((r) => r.text())
      .then((t) => { area.insertAdjacentHTML('beforeend', t); Escolhido.montar('#mascote-escolhido'); })
      .catch(() => {});
  }
  addEventListener('atenas:mascotes', function () {
    let c = {};
    try { c = JSON.parse(localStorage.getItem('atenas-mascotes') || '{}'); } catch (e) {}
    if (c.escolhido === false || c.escolhido === 0) {
      Escolhido.desmontar();
      const velho = document.querySelector('#mascote-escolhido');
      if (velho) velho.remove();
    } else if (!document.querySelector('#mascote-escolhido')) {
      arrancar();
    }
  });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', arrancar);
  else arrancar();
})();
