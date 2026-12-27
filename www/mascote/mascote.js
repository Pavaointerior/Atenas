"use strict";

// Mascote (Sócrates) da tela de chat. Motor do shimeji: física, quique,
// rotação, colisão, arrasto, sono, tonto e balão. O markup vive em
// /mascote/mascote.html e o desenho em /mascote/mascote.svg.
const Mascote = (() => {
  const CONFIG = {
    gravidade: 1500, restituicao: 0.72, atritoAr: 0.45, atritoChao: 2.6, quicarMin: 140,
    arrastarMin: 4, lancaMin: 380, velMax: 3200,
    giroPorImpacto: 2.8, giroAr: 2.6, giroMax: 4200, rolagem: 1.7,
    balaoTempo: 2200, reacaoCooldown: 280, caraDor: 320, caraSusto: 900,
    tontoImpacto: 1300, tontoDuplo: 900, tontoDuploImp: 500, tontoDuracao: 1900,
    repouso: 0.45, alinharVel: 7, ociosidade: 30000, fraseIntervalo: 2600, frases: 2
  };
  const SAUDACAO = ['Olá! O que você chama de virtude?', 'Saudações. Como sabes que sabes?',
    'Bom te ver. Uma pergunta: o que é a justiça?', 'Olá, viajante — examinemos algo?'];
  const FILO = ['Conhece-te a ti mesmo.', 'Só sei que nada sei.', 'Uma vida sem exame não vale a pena.',
    'A sabedoria começa na dúvida.', 'O espanto é o princípio da filosofia.', 'Pensa comigo, e não por mim.'];
  const IMPACTO = {
    base: ['Ai! O chão também filosofa.', 'Ouço o solo a me interrogar.'],
    topo: ['O teto me questiona.', 'Limites, como tudo.'],
    esquerda: ['O muro respondeu.', 'Aqui, o fim da ágora.'],
    direita: ['Parede: também sei que nada sei.', 'Chegamos à borda.'],
    giro: ['Girei o olhar, não a razão.']
  };
  const TONTO = ['Que tontura… o mundo gira, e eu duvido.', 'Perdi o norte; restou a dúvida.'];
  const OCIO = ['O silêncio também pergunta.', 'Fico aqui, meditando sem resposta.'];
  const ACORDA = ['Ah! Eu… não estava dormindo, estava meditando!', 'Susto! O cachimbo caiu.'];

  let el, area, alvo, balao, giro, esc, estrelas, zzz;
  let x = 0, y = 0, vx = 0, vy = 0, ang = 0, vAng = 0, w = 48, h = 48, W = 0, H = 0;
  let estado = 'parado', arrastando = false, moveu = false, inicio = null, ultimo = null;
  let tAnt = 0, tReacao = 0, tUltImp = 0, tBalao = 0, tCara = 0, tOcio = 0, tGirado = 0;
  let tontoAte = 0, quieto = 0, seq = [], seqAtiva = false, raf = 0;

  const lim = (v, a, b) => Math.max(a, Math.min(b, v));
  const agora = () => performance.now();
  const sort = (a) => a[(Math.random() * a.length) | 0];
  const norm = (g) => ((g + 180) % 360 + 360) % 360 - 180;

  function alvoAtivo() {
    return el.querySelector('.mascote-svg');
  }
  function ligarAlvo() {
    const a = alvoAtivo();
    if (!a || a === alvo) return;
    alvo = a;
    a.addEventListener('pointerdown', iniciar);
    a.addEventListener('pointermove', mover);
    a.addEventListener('pointerup', soltar);
    a.addEventListener('pointercancel', soltar);
  }

  function medir() {
    W = innerWidth; H = innerHeight;
    w = el.offsetWidth || 48; h = el.offsetHeight || 48;
  }
  function pinta() {
    el.style.setProperty('--x', x + 'px');
    el.style.setProperty('--y', y + 'px');
  }
  function dentro() { x = lim(x, 0, Math.max(0, W - w)); y = lim(y, 0, Math.max(0, H - h)); }
  function estado_(v) { estado = v; el.dataset.estado = v; }
  function toca() { tOcio = agora(); }

  function falar(t) {
    balao.textContent = t || sort(FILO);
    balao.dataset.visivel = '1';
    clearTimeout(tBalao);
    tBalao = setTimeout(() => { balao.dataset.visivel = '0'; }, CONFIG.balaoTempo);
  }
  function cara(nova, ms) {
    el.dataset.cara = nova;
    clearTimeout(tCara);
    if (nova !== 'tonto' && nova !== 'sono' && ms)
      tCara = setTimeout(() => { if (el.dataset.cara === nova) el.dataset.cara = 'normal'; }, ms);
  }
  function tonto() {
    tontoAte = agora() + CONFIG.tontoDuracao;
    cara('tonto'); estrelas.hidden = false; falar(sort(TONTO));
  }
  function saiTonto() {
    tontoAte = 0; estrelas.hidden = true;
    if (el.dataset.cara === 'tonto') el.dataset.cara = 'normal';
  }
  function bater(lado, imp) {
    const t = agora();
    if (t - tReacao < CONFIG.reacaoCooldown && imp < 420) return;
    tReacao = t;
    el.dataset.lado = lado;
    esc.classList.remove('bateu'); void esc.offsetWidth; esc.classList.add('bateu');
    setTimeout(() => esc.classList.remove('bateu'), 250);
    if (el.dataset.cara !== 'tonto' && el.dataset.cara !== 'sono') cara('dor', CONFIG.caraDor);
    const forte = imp > CONFIG.tontoImpacto || (imp > CONFIG.tontoDuploImp && t - tUltImp < CONFIG.tontoDuplo);
    tUltImp = t;
    if (forte) { tonto(); return; }
    if (Math.random() < 0.75) falar(sort(IMPACTO[lado] || FILO));
  }
  function colidir(maxX, maxY) {
    if (x < 0) { const i = Math.abs(vx); x = 0; vx = i * CONFIG.restituicao; vAng -= i * CONFIG.giroPorImpacto; bater('esquerda', i); }
    if (x > maxX) { const i = Math.abs(vx); x = maxX; vx = -i * CONFIG.restituicao; vAng += i * CONFIG.giroPorImpacto; bater('direita', i); }
    if (y < 0) { const i = Math.abs(vy); y = 0; vy = i * CONFIG.restituicao; vAng += (vx >= 0 ? 1 : -1) * i * CONFIG.giroPorImpacto * 0.6; bater('topo', i); }
    if (y > maxY) {
      y = maxY; const i = Math.abs(vy);
      if (i > CONFIG.quicarMin) {
        vy = -i * CONFIG.restituicao;
        vAng += (Math.abs(vx) > 40 ? Math.sign(vx) : (Math.random() < .5 ? -1 : 1)) * i * CONFIG.giroPorImpacto;
        bater('base', i);
      } else { vy = 0; vx *= 0.985; }
    }
    vAng = lim(vAng, -CONFIG.giroMax, CONFIG.giroMax);
  }
  function cancela() { seq.forEach(clearTimeout); seq = []; seqAtiva = false; }
  function dorme() { cancela(); estado_('dormindo'); cara('sono'); zzz.hidden = false; vx = vy = vAng = 0; }
  function seqSono() {
    if (seqAtiva || estado === 'dormindo') return;
    seqAtiva = true;
    for (let i = 0; i < CONFIG.frases; i++)
      seq.push(setTimeout(() => falar(sort(OCIO)), i * CONFIG.fraseIntervalo));
    seq.push(setTimeout(dorme, CONFIG.frases * CONFIG.fraseIntervalo));
  }
  function acorda() {
    if (estado !== 'dormindo') { cancela(); return; }
    cancela(); zzz.hidden = true; estrelas.hidden = true;
    cara('susto', CONFIG.caraSusto); estado_('parado');
    falar(sort(ACORDA));
    esc.classList.remove('bateu'); void esc.offsetWidth; esc.classList.add('bateu');
    setTimeout(() => esc.classList.remove('bateu'), 250);
  }

  function passo(t) {
    raf = requestAnimationFrame(passo);
    const dt = Math.min((t - tAnt) / 1000 || 0, 0.05);
    tAnt = t;
    if (tontoAte && t > tontoAte) saiTonto();
    if (!seqAtiva && estado !== 'dormindo' && !arrastando && t - tOcio >= CONFIG.ociosidade) seqSono();
    if (arrastando) return;

    const maxX = Math.max(0, W - w), maxY = Math.max(0, H - h);

    if (estado === 'fisica') {
      vy += CONFIG.gravidade * dt;
      vx *= Math.max(0, 1 - CONFIG.atritoAr * dt);
      x += vx * dt; y += vy * dt;
      colidir(maxX, maxY);
      if (y >= maxY - 0.5) {
        const alvo2 = (vx / (w / 2)) * 57.2958 * CONFIG.rolagem;
        vAng += (alvo2 - vAng) * Math.min(1, 9 * dt);
        quieto = Math.abs(vx) < 16 ? quieto + dt : 0;
        if (quieto >= CONFIG.repouso) { estado_('parado'); quieto = 0; vx = vy = 0; }
      } else {
        quieto = 0;
        vAng *= Math.max(0, 1 - CONFIG.giroAr * dt);
      }
      ang = norm(ang + vAng * dt);
    } else if (Math.abs(ang) > 0.3) {
      ang += (0 - ang) * Math.min(1, CONFIG.alinharVel * dt);
      if (Math.abs(ang) < 0.3) ang = 0;
    }
    giro.style.transform = 'rotate(' + ang.toFixed(1) + 'deg)';
    pinta();

    if (estado === 'fisica' && Math.abs(vAng) > 500 && t - tGirado > 900) {
      tGirado = t;
      if (el.dataset.cara === 'normal' && Math.random() < 0.5) falar(sort(IMPACTO.giro));
    }
  }

  function iniciar(ev) {
    toca();
    if (estado === 'dormindo') acorda();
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
    if (Math.abs(dx) > CONFIG.arrastarMin || Math.abs(dy) > CONFIG.arrastarMin) moveu = true;
    x = inicio.x + dx; y = inicio.y + dy;
    dentro(); pinta();
    const dt = (ev.timeStamp - ultimo.t) / 1000;
    if (dt > 0.001) {
      const dvx = (ev.clientX - ultimo.px) / dt;
      vx = dvx * 0.7 + vx * 0.3;
      vy = (ev.clientY - ultimo.py) / dt * 0.7 + vy * 0.3;
      vAng = lim(dvx * 1.6 + vAng * 0.2, -CONFIG.giroMax, CONFIG.giroMax);
    }
    ultimo = { px: ev.clientX, py: ev.clientY, t: ev.timeStamp };
  }
  function soltar() {
    if (!arrastando) return;
    arrastando = false; el.dataset.pausa = '0'; tAnt = agora(); toca();
    if (Math.hypot(vx, vy) >= CONFIG.lancaMin) {
      vx = lim(vx, -CONFIG.velMax, CONFIG.velMax);
      vy = lim(vy, -CONFIG.velMax, CONFIG.velMax);
      estado_('fisica');
    } else {
      vx = vy = vAng = 0; estado_('parado');
      if (!moveu) falar(sort(SAUDACAO));
    }
  }

  function montar(op) {
    el = document.querySelector((op && op.seletor) || '#mascote');
    if (!el) throw new Error('Mascote: elemento não encontrado');
    area = el.parentElement;
    balao = el.querySelector('.mascote-balao');
    giro = el.querySelector('.mascote-giro');
    esc = el.querySelector('.mascote-esc');
    estrelas = el.querySelector('.mascote-estrelas');
    zzz = el.querySelector('.mascote-zzz');
    for (let i = 0; i < 5; i++) {
      const s = document.createElement('span');
      s.className = 'mc-estrela'; s.textContent = '★';
      s.style.setProperty('--i', i); estrelas.appendChild(s);
    }
    // o desenho vive em /mascote/mascote.svg: vai para dentro do pend
    const pend = el.querySelector('.mascote-pend');
    if (pend && !pend.querySelector('svg')) {
      fetch('/mascote/mascote.svg', { credentials: 'same-origin' })
        .then((r) => r.text())
        .then((t) => {
          pend.innerHTML = t;
          const sv = pend.querySelector('svg');
          if (sv) { sv.classList.add('mascote-svg'); sv.setAttribute('aria-label', 'Sócrates'); }
          ligarAlvo(); medir();
        })
        .catch(() => {});
    }
    ligarAlvo();
    medir();
    x = W - w - 8; y = H - h - 96; dentro(); pinta();
    estado_('parado');
    const rf=()=>{medir();dentro();pinta();};addEventListener('resize',rf);if(window.visualViewport){visualViewport.onresize=rf;visualViewport.onscroll=rf;}
    tOcio = agora(); tAnt = agora();
    raf = requestAnimationFrame(passo);
    return Mascote;
  }

  return {
    montar, falar, tonto, acordar: acorda,
    get modo() { return el.dataset.modo; },
    set modo(v) {
      el.dataset.modo = (v === 'svg') ? 'svg' : 'foto';
      ligarAlvo(); medir(); dentro(); pinta();
    },
    empurrar(nvx, nvy) {
      cancela(); if (estado === 'dormindo') acorda();
      vx = nvx || 600; vy = nvy || -760;
      vAng = lim(vx * 1.6, -CONFIG.giroMax, CONFIG.giroMax);
      quieto = 0; toca(); estado_('fisica');
      return Mascote;
    },
    dormir() { toca(); seqSono(); return Mascote; },
    config: CONFIG,
    get estado() { return estado; }
  };
})();


// ---- arranque na tela de chat -------------------------------------------
// A tela de chat é a única que mostra o mascote: injeta o markup em
// /mascote/mascote.html dentro de .coluna e sobe o motor.
(function () {
  function arrancar() {
    try { var c = JSON.parse(localStorage.getItem('atenas-mascotes') || '{}');
      if (c.socrates === false || c.socrates === 0) { return; } } catch (e) {}
    if (document.querySelector('.mascote')) { Mascote.montar({ seletor: '#mascote' }); return; }
    const area = document.querySelector('.tela-chat .coluna') || document.body;
    if (getComputedStyle(area).position === 'static') { area.style.position = 'relative'; }
    fetch('/mascote/mascote.html', { credentials: 'same-origin' })
      .then((r) => r.text())
      .then((t) => {
        area.insertAdjacentHTML('beforeend', t);
        Mascote.montar({ seletor: '#mascote' });
      })
      .catch(function () {});
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', arrancar);
  } else {
    arrancar();
  }
})();
