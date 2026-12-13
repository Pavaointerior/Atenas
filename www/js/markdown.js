"use strict";

// Markdown da resposta: marked monta, o DOMPurify limpa e o highlight colore
// os blocos de código. Sem as bibliotecas na pasta, o texto aparece como veio
// — a resposta nunca deixa de ser mostrada.
const AtenasMarkdown = (() => {
  const ALIAS = {
    js: "javascript", mjs: "javascript", jsx: "javascript", ts: "typescript",
    py: "python", sh: "bash", zsh: "bash", shell: "bash", console: "bash",
    html: "xml", htm: "xml", svg: "xml", yml: "yaml",
  };
  let analisador = null;

  function parser() {
    if (analisador) { return analisador; }
    if (!window.marked) { return null; }
    analisador = window.marked.Marked
      ? new window.marked.Marked({ gfm: true, breaks: true })
      : window.marked;
    return analisador;
  }

  function lingua(nome) {
    const bruta = String(nome || "").toLowerCase();
    const limpa = ALIAS[bruta] || bruta;
    if (!window.hljs || !hljs.getLanguage(limpa)) { return ""; }
    return limpa;
  }

  function copiar(texto, botao) {
    function marcar(ok) {
      if (!ok || !botao) { return; }
      botao.classList.add("copiado");
      setTimeout(() => botao.classList.remove("copiado"), 1200);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(texto)
        .then(() => marcar(true))
        .catch(() => marcar(false));
      return;
    }
    const area = document.createElement("textarea");
    area.value = texto;
    area.style.position = "fixed";
    area.style.top = "0";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    let ok = false;
    try { ok = document.execCommand("copy"); } catch (erro) { ok = false; }
    area.remove();
    marcar(ok);
  }

  function cartaoCodigo(codigo, nomeLingua) {
    const caixa = document.createElement("div");
    caixa.className = "cod";
    const cabecalho = document.createElement("div");
    cabecalho.className = "cod-cab";
    const rotulo = document.createElement("span");
    rotulo.className = "cod-lang";
    rotulo.textContent = nomeLingua || "texto";
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "cod-copiar";
    botao.textContent = "Copiar";
    botao.addEventListener("click", () => copiar(codigo, botao));
    cabecalho.append(rotulo, botao);

    const pre = document.createElement("pre");
    const corpo = document.createElement("code");
    if (nomeLingua && window.hljs) {
      try {
        corpo.innerHTML = hljs.highlight(codigo, { language: nomeLingua }).value;
      } catch (erro) {
        corpo.textContent = codigo;
      }
    } else {
      corpo.textContent = codigo;
    }
    pre.appendChild(corpo);
    caixa.append(cabecalho, pre);
    return caixa;
  }

  function formatar(elemento, texto) {
    const montador = parser();
    if (!elemento || !montador || !window.DOMPurify) { return false; }
    const limpo = DOMPurify.sanitize(montador.parse(String(texto || "")));
    const caixa = document.createElement("div");
    caixa.className = "md";
    caixa.innerHTML = limpo;
    for (const corpo of Array.from(caixa.querySelectorAll("pre > code"))) {
      const pre = corpo.parentNode;
      const achado = (corpo.className || "").match(/language-([a-z0-9+#-]+)/i);
      const cartao = cartaoCodigo(corpo.textContent, achado ? lingua(achado[1]) : "");
      if (pre && pre.parentNode) { pre.parentNode.replaceChild(cartao, pre); }
    }
    elemento.classList.add("md");
    elemento.textContent = "";
    while (caixa.firstChild) { elemento.appendChild(caixa.firstChild); }
    return true;
  }

  return { formatar };
})();

// contrato publico: um unico nome estavel para o resto do app
window.AtenasMarkdown = AtenasMarkdown;
window.formatarMarkdown = function (elemento, texto) {
  return AtenasMarkdown.formatar(elemento, texto);
};
