"""Ferramenta ver_imagem: abre uma imagem do app e a entrega ao modelo."""

import base64
import os

from atenaspy.modulos.ferramentas import _acesso

NOME = "ver_imagem"
CATEGORIA = "Imagem"
DESCRICAO = "Abre uma imagem do app (jpg, png, webp, gif) e a entrega ao modelo na chamada seguinte."
PARAMETROS = {"type": "object", "properties": {"caminho": {"type": "string"}},
              "required": ["caminho"]}
PARALELA = True
RISCO = "leitura"
LIMITE = 12 * 1024 * 1024
TIPOS = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
         ".webp": "image/webp", ".gif": "image/gif"}


def executar(args, ctx):
    from atenaspy.nucleo import caminhos
    pedido = str(args.get("caminho") or "")
    _acesso.exigir(pedido, ctx.get("projetos"))
    alvo = caminhos.resolver(pedido)
    if not os.path.isfile(alvo):
        raise ValueError("imagem inexistente: " + pedido)
    ext = os.path.splitext(alvo)[1].lower()
    if ext not in TIPOS:
        raise ValueError("formato nao suportado para visao: " + (ext or "sem extensao"))
    tamanho = os.path.getsize(alvo)
    if tamanho > LIMITE:
        raise ValueError("imagem grande demais (%d KB); limite %d KB" % (tamanho // 1024, LIMITE // 1024))
    with open(alvo, "rb") as arquivo:
        bruto = arquivo.read()
    return {"ok": True, "imagem": True, "tipo": TIPOS[ext], "tamanho": tamanho,
            "caminho": caminhos.relativo(alvo),
            "_dataUrl": "data:%s;base64,%s" % (TIPOS[ext], base64.b64encode(bruto).decode("ascii"))}
