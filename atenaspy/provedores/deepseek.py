"""DeepSeek: `thinking` + `reasoning_effort`; com ferramentas, o
`reasoning_content` de todos os turnos anteriores precisa voltar.

https://api-docs.deepseek.com/guides/thinking_mode
"""

from atenaspy.provedores import _comum

NOME = "deepseek"
ROTULO = "DeepSeek"
HOSTS = ("api.deepseek.com",)


def niveis(modelo):
    # A API não tem médio: ela o trata como alto.
    return ["desligado", "baixo", "alto", "maximo"]


def aplicar(corpo, modelo, nivel):
    if nivel == "desligado":
        corpo["thinking"] = {"type": "disabled"}
    elif nivel:
        corpo["thinking"] = {"type": "enabled"}
        corpo["reasoning_effort"] = _comum.NOMES_API[nivel]


def preparar(mensagens, corpo):
    saida = []
    for mensagem in mensagens:
        item = _comum.limpar(mensagem)
        if corpo.get("tools") and item.get("role") == "assistant":
            extras = mensagem.get("extras") or {}
            item["reasoning_content"] = extras.get("reasoning_content", "")
        saida.append(item)
    return saida


def guardar(extras, bloco):
    _comum.somar_texto(extras, bloco)
