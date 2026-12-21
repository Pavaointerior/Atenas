"""Ferramenta anotar: notas do próprio agente, guardadas entre conversas."""

import os

from atenaspy.modulos.ferramentas import _notas

NOME = "anotar"
CATEGORIA = "Anotações"
DESCRICAO = ("Guarda uma nota sua para as próximas conversas (acrescenta ao fim). Com "
             "substituir=true, troca todas as notas por este texto. Limite: 20 mil caracteres.")
PARAMETROS = {"type": "object", "properties": {
    "texto": {"type": "string"},
    "substituir": {"type": "boolean"}},
    "required": ["texto"]}
PARALELA = False
RISCO = "escrita"


def executar(args, ctx):
    texto = str(args.get("texto") or "").strip()
    if not texto:
        raise ValueError("campo 'texto' obrigatorio")
    alvo = _notas.caminho(ctx)
    atual = ""
    if not args.get("substituir") and os.path.exists(alvo):
        with open(alvo, encoding="utf-8") as arquivo:
            atual = arquivo.read()
    base = atual.rstrip("\n") + "\n" if atual.strip() else ""
    final = base + texto + "\n"
    if len(final) > _notas.LIMITE:
        raise ValueError("notas cheias (%d de %d caracteres): reescreva mais enxutas com substituir=true"
                         % (len(final), _notas.LIMITE))
    os.makedirs(os.path.dirname(alvo), exist_ok=True)
    with open(alvo, "w", encoding="utf-8") as arquivo:
        arquivo.write(final)
    return {"ok": True, "caracteres": len(final)}
