"""Google (Gemini, formato compatível com OpenAI): `reasoning_effort`.

Gemini 3 em diante não desliga o raciocínio e exige de volta a assinatura
(`extra_content.google.thought_signature`) que veio em cada uso de ferramenta.
https://ai.google.dev/gemini-api/docs/openai
"""

import re

from atenaspy.provedores import _comum

NOME = "google"
ROTULO = "Google (Gemini)"
HOSTS = ("generativelanguage.googleapis.com", "aiplatform.googleapis.com")
# Valor que o Google aceita quando a ferramenta veio de outro modelo.
SEM_ASSINATURA = "skip_thought_signature_validator"


def _versao(modelo):
    achado = re.search(r"gemini-(\d+(?:\.\d+)?)", str(modelo or "").lower())
    return float(achado.group(1)) if achado else 0.0


def niveis(modelo):
    versao = _versao(modelo)
    if versao >= 3:
        return list(_comum.TRES)
    if versao >= 2.5:
        return ([] if "pro" in modelo else ["desligado"]) + _comum.TRES
    return []


def aplicar(corpo, modelo, nivel):
    if nivel:
        corpo["reasoning_effort"] = "none" if nivel == "desligado" else _comum.NOMES_API[nivel]


def assinar(mensagem, modelo):
    """Mensagem limpa com as assinaturas que o Gemini exige."""
    item = _comum.limpar(mensagem)
    originais = mensagem.get("tool_calls") or []
    if not originais:
        return item
    chamadas = item["tool_calls"]
    for nova, antiga in zip(chamadas, originais):
        if antiga.get("extra_content"):
            nova["extra_content"] = antiga["extra_content"]
    # Só a primeira chamada de um passo paralelo leva assinatura.
    if _versao(modelo) >= 3 and not any(c.get("extra_content") for c in chamadas):
        chamadas[0]["extra_content"] = {"google": {"thought_signature": SEM_ASSINATURA}}
    return item


def preparar(mensagens, corpo):
    return [assinar(m, corpo["model"]) for m in mensagens]


def guardar(extras, bloco):
    pass  # a assinatura vem presa à própria chamada de ferramenta
