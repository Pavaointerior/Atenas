"""Provedores de API: listar, salvar/remover e descobrir modelos."""

from atenaspy.nucleo import caminhos, config, provedor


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


def usar(consulta, corpo):
    """Define o modelo em uso ('pid/modelo')."""
    return {"modelo": config.definir_modelo(caminhos.dados(), corpo.get("modelo"))}


def testar(consulta, corpo):
    pasta = caminhos.dados()
    ident = str(corpo.get("id") or "").strip()
    if not ident:
        raise ValueError("salve o provedor antes de testar")
    return provedor.testar(pasta, ident, corpo.get("modelo") or "")
