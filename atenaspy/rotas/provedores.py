"""Provedores de API: listar, salvar/remover e descobrir modelos."""

from atenaspy import provedores
from atenaspy.nucleo import caminhos, config, provedor
from atenaspy.provedores._comum import ROTULOS


def listar(consulta):
    return config.publico(caminhos.dados())


def modelos(consulta):
    """Catálogo do seletor da tela: modelos cadastrados e o que está em uso."""
    pasta = caminhos.dados()
    return {"modelos": config.modelos_disponiveis(pasta),
            "atual": config.ler(pasta).get("modelo", "")}


def salvar(consulta, corpo):
    return config.salvar_provedor(caminhos.dados(), corpo)


def descobrir(consulta, corpo):
    pasta = caminhos.dados()
    ident = str(corpo.get("id") or "").strip()
    if not ident:
        raise ValueError("salve o provedor antes de descobrir modelos")
    ok, modelos, mensagem = provedor.modelos(pasta, ident)
    return {"id": ident, "ok": ok, "modelos": modelos[:200], "mensagem": mensagem}


def esforco(consulta, corpo):
    """Níveis do modelo ('pid/modelo'); com 'nivel' no corpo, grava a escolha."""
    pasta = caminhos.dados()
    alvo = str(corpo.get("modelo") or "")
    if "nivel" in corpo:
        config.definir_esforco(pasta, alvo, corpo.get("nivel"))
    ident, _, modelo = alvo.partition("/")
    cartao = config.achar(pasta, ident)
    if cartao is None:
        raise ValueError("provedor do modelo nao existe: " + alvo)
    atual = cartao["esforcos"].get(modelo, "")
    niveis = provedores.de(cartao).niveis(modelo)
    return {"atual": atual if atual in niveis else "",
            "niveis": [{"id": n, "nome": ROTULOS[n]} for n in [""] + niveis] if niveis else []}


def usar(consulta, corpo):
    """Define o modelo em uso ('pid/modelo')."""
    return {"modelo": config.definir_modelo(caminhos.dados(), corpo.get("modelo"))}


def testar(consulta, corpo):
    pasta = caminhos.dados()
    ident = str(corpo.get("id") or "").strip()
    if not ident:
        raise ValueError("salve o provedor antes de testar")
    return provedor.testar(pasta, ident, corpo.get("modelo") or "")
