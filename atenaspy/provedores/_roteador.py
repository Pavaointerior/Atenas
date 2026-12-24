"""Roteadores que repassam vários fabricantes no formato OpenAI.

O campo depende da família do modelo. Modelo de família desconhecida não
recebe nada de raciocínio (só o padrão da API).
"""

from atenaspy.provedores import _comum, deepseek, google


def familia(modelo):
    nome = str(modelo or "").lower().split("/")[-1]
    for chave in ("deepseek", "gemini", "claude", "gpt", "kimi"):
        if nome.startswith(chave):
            return chave
    return ""


def niveis(modelo):
    tipo = familia(modelo)
    if tipo == "deepseek":
        return deepseek.niveis(modelo)
    if tipo == "gemini":
        return google.niveis(modelo.lower())
    if tipo == "kimi":
        return ["baixo", "alto", "maximo"]
    return list(_comum.TRES) if tipo in ("claude", "gpt") else []


def aplicar(corpo, modelo, nivel):
    if familia(modelo) == "deepseek":
        deepseek.aplicar(corpo, modelo, nivel)
    elif nivel:
        corpo["reasoning_effort"] = "none" if nivel == "desligado" else _comum.NOMES_API[nivel]


def preparar(nome, mensagens, corpo):
    modelo = corpo["model"]
    tipo = familia(modelo)
    if tipo == "deepseek":
        return deepseek.preparar(mensagens, corpo)
    saida = []
    for mensagem in mensagens:
        item = google.assinar(mensagem, modelo) if tipo == "gemini" else _comum.limpar(mensagem)
        extras = _comum.extras_de(mensagem, nome, modelo)
        # Só volta o que este mesmo modelo mandou (o Claude recusa campo alheio).
        if extras.get("reasoning_details"):
            item["reasoning_details"] = extras["reasoning_details"]
        elif tipo == "kimi" and extras.get("reasoning_content"):
            item["reasoning_content"] = extras["reasoning_content"]
        saida.append(item)
    return saida


def guardar(extras, bloco):
    _comum.somar_texto(extras, bloco)
    detalhes = bloco.get("reasoning_details")
    if isinstance(detalhes, list) and detalhes:
        extras.setdefault("reasoning_details", []).extend(detalhes)
