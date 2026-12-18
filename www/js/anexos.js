"use strict";

// Anexos da mensagem: foto ou arquivo até 12 MB.
// A prévia fica dentro da caixa. Ao escolher, o arquivo sobe na hora
// (anexos-upload.js) e a prévia mostra um círculo até terminar; só anexo pronto
// segue na mensagem.
const AtenasAnexos = (() => {
  const LIMITE = AtenasAnexoUpload.LIMITE;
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

  function soltar(anexo) {
    if (anexo.previaUrl) { URL.revokeObjectURL(anexo.previaUrl); }
  }

  async function adicionar(arquivo) {
    if (!arquivo) { return; }
    if (arquivo.size > LIMITE) {
      avisar("Arquivo grande demais (máx. 12 MB): " + arquivo.name);
      return;
    }
    const anexo = {
      nome: arquivo.name,
      tipo: arquivo.type || "application/octet-stream",
      tamanho: arquivo.size,
      dataUrl: "",
      caminho: "",
      estado: "carregando",
      previaUrl: String(arquivo.type || "").indexOf("image/") === 0
        ? URL.createObjectURL(arquivo) : "",
    };
    pendentes.push(anexo);
    desenhar();
    try {
      const [dados, reduzida] = await Promise.all([
        AtenasAnexoUpload.subir(arquivo), AtenasAnexoUpload.reduzir(arquivo)]);
      anexo.caminho = dados.caminho;
      anexo.dataUrl = reduzida;
      anexo.estado = "pronto";
    } catch (erro) {
      pendentes = pendentes.filter((outro) => outro !== anexo);
      soltar(anexo);
      avisar("Falha ao enviar " + arquivo.name + ": " + erro.message);
    }
    desenhar();
  }

  function item(anexo) {
    const caixa = document.createElement("div");
    caixa.className = "anexo-item" + (anexo.estado === "carregando" ? " carregando" : "");
    if (anexo.previaUrl || (ehImagem(anexo) && anexo.dataUrl)) {
      const imagem = document.createElement("img");
      imagem.src = anexo.previaUrl || anexo.dataUrl;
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
      soltar(anexo);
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
    document.dispatchEvent(new CustomEvent("anexos:estado"));
  }

  function limpar() {
    pendentes.forEach(soltar);
    pendentes = [];
    desenhar();
  }

  // Só os anexos que terminaram de subir seguem na mensagem.
  function getPendentes() {
    return pendentes.filter((anexo) => anexo.estado === "pronto");
  }

  function ocupado() {
    return pendentes.some((anexo) => anexo.estado === "carregando");
  }

  function desenharNaFala(pai, anexos) {
    if (!pai || !anexos || !anexos.length) { return; }
    const caixa = document.createElement("div");
    caixa.className = "anexo-fala";
    for (const anexo of anexos) {
      if (ehImagem(anexo) && (anexo.dataUrl || anexo.caminho)) {
        const imagem = document.createElement("img");
        // Na conversa recém-enviada vem da memória; no histórico, da pasta anexos/.
        imagem.src = anexo.dataUrl || AtenasAnexoUpload.urlDe(anexo.caminho);
        imagem.loading = "lazy";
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

  return { getPendentes, limpar, ocupado, desenharNaFala };
})();