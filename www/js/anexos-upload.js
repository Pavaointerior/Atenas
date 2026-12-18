"use strict";

// Subida e redução dos anexos do chat (usado por anexos.js).
// O arquivo sobe cru para /api/anexo e fica em anexos/; a foto também gera uma
// cópia reduzida (lado maior 1500 px), que é a que vai ao modelo.
const AtenasAnexoUpload = (() => {
  const LIMITE = 12 * 1024 * 1024;
  const LADO = 1500;

  function subir(arquivo) {
    return Atenas.pedir("/api/anexo?nome=" + encodeURIComponent(arquivo.name), {
      method: "POST",
      headers: { "Content-Type": "application/octet-stream" },
      body: arquivo,
    });
  }

  // Cópia JPEG com o lado maior em LADO px; "" se não der (gif, formato estranho).
  async function reduzir(arquivo) {
    if (!/^image\/(jpeg|png|webp)$/.test(arquivo.type)) { return ""; }
    const url = URL.createObjectURL(arquivo);
    try {
      const imagem = await new Promise((ok, falha) => {
        const nova = new Image();
        nova.onload = () => ok(nova);
        nova.onerror = () => falha(new Error("imagem ilegível"));
        nova.src = url;
      });
      const escala = Math.min(1, LADO / Math.max(imagem.naturalWidth, imagem.naturalHeight));
      const tela = document.createElement("canvas");
      tela.width = Math.max(1, Math.round(imagem.naturalWidth * escala));
      tela.height = Math.max(1, Math.round(imagem.naturalHeight * escala));
      const pincel = tela.getContext("2d");
      pincel.fillStyle = "#fff";
      pincel.fillRect(0, 0, tela.width, tela.height);
      pincel.drawImage(imagem, 0, 0, tela.width, tela.height);
      return tela.toDataURL("image/jpeg", 0.85);
    } catch (erro) {
      return "";
    } finally {
      URL.revokeObjectURL(url);
    }
  }

  // Endereço da imagem guardada em anexos/ (miniatura no histórico).
  function urlDe(caminho) {
    return "/api/anexo/ver?caminho=" + encodeURIComponent(caminho);
  }

  return { LIMITE, subir, reduzir, urlDe };
})();
