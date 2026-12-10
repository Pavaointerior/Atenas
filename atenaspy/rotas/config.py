"""Provedores de API: cadastrar, listar, ativar, remover e testar."""

from atenaspy.nucleo import caminhos
from atenaspy.nucleo import config as nucleo_config
from atenaspy.nucleo import provedor


def listar(consulta):
    return nucleo_config.publico(caminhos.dados())


def salvar(consulta, corpo):
    pasta = caminhos.dados()
    ident = nucleo_config.salvar_provedor(pasta, corpo)
    dados = nucleo_config.publico(pasta)
    dados["salvo"] = ident
    return dados


def remover(consulta, corpo):
    pasta = caminhos.dados()
    nucleo_config.remover_provedor(pasta, corpo.get("id"))
    return nucleo_config.publico(pasta)


def ativo(consulta, corpo):
    pasta = caminhos.dados()
    nucleo_config.definir_ativo(pasta, corpo.get("id"))
    return nucleo_config.publico(pasta)


def testar(consulta, corpo):
    pasta = caminhos.dados()
    ident = corpo.get("id") or nucleo_config.ler(pasta).get("ativo", "")
    if not ident:
        raise ValueError("nenhum provedor cadastrado")
    ok, modelos, mensagem = provedor.modelos(pasta, ident)
    return {"id": ident, "ok": ok, "modelos": modelos[:200], "mensagem": mensagem}


def modelos(consulta):
    pasta = caminhos.dados()
    valores = consulta.get("id") or [""]
    ident = valores[0] if isinstance(valores, list) else str(valores)
    ident = ident or nucleo_config.ler(pasta).get("ativo", "")
    if not ident:
        raise ValueError("nenhum provedor cadastrado")
    ok, modelos, mensagem = provedor.modelos(pasta, ident)
    if not ok:
        raise ValueError(mensagem)
    return {"id": ident, "modelos": modelos[:200]}


def salvar_agente(consulta, corpo):
    from atenaspy.nucleo import config as nucleo
    dados = nucleo.salvar_agente(caminhos.dados(), corpo)
    return {"ok": True, "agente": dados}
