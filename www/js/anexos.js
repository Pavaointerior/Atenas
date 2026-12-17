"use strict";

// Anexos da mensagem: foto ou arquivo até 8 MB.
// A prévia fica dentro da caixa; o envio leva nome, tipo e conteúdo, e o
// servidor decide o que vira imagem para o modelo.
const AtenasAnexos = (() => {
  const LIMITE = 8 * 1024 * 1024;
  const previa = document.getElementById("anexo-previa");
  const botao = document.getElementById("anexar");
  const campoFoto = document.getElementById("inp-foto");
  const campoArquivo = document.getElementById("inp-arquivo");
  const status = document.getElementById("status");
  let pendentes = [];

  function avisar(texto) {
    Atenas.status(status, texto, "erro");
  }

  function ehImagem(anexo) {
    return String(anexo.tipo || "").indexOf("image/") === 0;
  }

  function ler(arquivo) {
    return new Promise((ok, falha) => {
      const leitor = new FileReader();
      leitor.onload = () => ok(leitor.result);
      leitor.onerror = () => falha(new Error("Não consegui ler " + arquivo.name));
      leitor.readAsDataURL(arquivo);
    });
  }

  async function adicionar(arquivo) {
    if (!arquivo) { return; }
    if (arquivo.size > LIMITE) {
      avisar("Arquivo grande demais (máx. 8 MB): " + arquivo.name);
      return;
    }
    try {
      pendentes.push({
        nome: arquivo.name,
        tipo: arquivo.type || "application/octet-stream",
        dataUrl: await ler(arquivo),
      });
      desenhar();
    } catch (erro) {
      avisar(erro.message);
    }
  }

  function item(anexo) {
    const caixa = document.createElement("div");
    caixa.className = "anexo-item";
    if (ehImagem(anexo)) {
      const imagem = document.createElement("img");
      imagem.src = anexo.dataUrl;
      imagem.alt = anexo.nome;
      caixa.appendChild(imagem);
    } else {
      const nome = document.createElement("span");
      nome.className = "anexo-nome";
      nome.textContent = "📄 " + anexo.nome;
      caixa.appendChild(nome);
    }
    const remover = document.createElement("button");
    remover.type = "button";
    remover.className = "anexo-remover";
    remover.textContent = "✕";
    remover.title = "Remover " + anexo.nome;
    remover.addEventListener("click", () => {
      pendentes = pendentes.filter((outro) => outro !== anexo);
      desenhar();
    });
    caixa.appendChild(remover);
    return caixa;
  }

  function desenhar() {
    if (!previa) { return; }
    previa.textContent = "";
    previa.hidden = !pendentes.length;
    for (const anexo of pendentes) { previa.appendChild(item(anexo)); }
  }

  function limpar() {
    pendentes = [];
    desenhar();
  }

  function getPendentes() {
    return pendentes.slice();
  }

  function desenharNaFala(pai, anexos) {
    if (!pai || !anexos || !anexos.length) { return; }
    const caixa = document.createElement("div");
    caixa.className = "anexo-fala";
    for (const anexo of anexos) {
      if (ehImagem(anexo) && anexo.dataUrl) {
        const imagem = document.createElement("img");
        imagem.src = anexo.dataUrl;
        imagem.alt = anexo.nome || "imagem";
        caixa.appendChild(imagem);
      } else if (anexo.nome) {
        const nome = document.createElement("span");
        nome.textContent = "📄 " + anexo.nome;
        caixa.appendChild(nome);
      }
    }
    pai.appendChild(caixa);
  }

  function escolher(campo) {
    if (!campo) { return; }
    try {
      campo.click();
      // DIAGNOSTICO: se o WebChromeClient falhar, o click() nao avisa nada.
      setTimeout(() => {
        const total = (campo.files || []).length;
        console.log("[ATENAS-ANEXO] 1.5s apos o click: " + total + " arquivo(s)");
        if (!total) {
          console.log("[ATENAS-ANEXO] seletor sem retorno (ainda aberto, cancelado ou falha no Java)");
        }
      }, 1500);
    } catch (erro) {
      console.log("[ATENAS-ANEXO] erro no click: " + erro.message);
      avisar("Não consegui abrir o seletor de arquivos: " + erro.message);
    }
  }

  if (botao) {
    botao.addEventListener("click", () => {
      AtenasMenus.abrir(botao, [
        { nome: "Fotos", dica: "imagem", ao: () => escolher(campoFoto) },
        { nome: "Arquivos", dica: "qualquer arquivo", ao: () => escolher(campoArquivo) },
      ]);
    });
  }

  for (const campo of [campoFoto, campoArquivo]) {
    if (!campo) { continue; }
    campo.addEventListener("change", async () => {
      const arquivos = Array.from(campo.files || []);
      // DIAGNOSTICO: mostra o que o WebView devolveu no retorno do seletor.
      console.log("[ATENAS-ANEXO] change: " + arquivos.length + " arquivo(s)");
      if (!arquivos.length) {
        avisar("O seletor voltou sem arquivo (cancelado ou bloqueado pelo WebView).");
      }
      campo.value = "";
      for (const arquivo of arquivos) {
        console.log("[ATENAS-ANEXO] recebido: " + arquivo.name + " | " + arquivo.type + " | " + arquivo.size);
        await adicionar(arquivo);
      }
    });
  }

  return { getPendentes, limpar, desenharNaFala };
})();