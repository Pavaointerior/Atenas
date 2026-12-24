"""Rota do modo voz: catálogo de tipos e o cartão de configuração."""

from atenaspy.nucleo import caminhos, voz, voz_amostra, voz_chaves, voz_config, voz_live


def listar(consulta):
    """Tipo, modelo, voz, idioma, se a chave existe (mascarada) e o catálogo."""
    return voz_config.publico(caminhos.dados())


def salvar(consulta, corpo):
    return voz_config.salvar(caminhos.dados(), corpo)


def apagar_chave(consulta, corpo):
    voz_chaves.apagar(caminhos.dados(), int(corpo.get("numero", -1)))
    return voz_config.publico(caminhos.dados())


def testar(consulta, corpo):
    """Abre uma sessão de verdade e conta etapa por etapa onde parou."""
    segundos = min(30.0, max(3.0, float(corpo.get("segundos") or 15)))
    return voz.testar(caminhos.dados(), segundos=segundos)


def amostra(consulta, corpo):
    return voz_amostra.amostra(caminhos.dados(), str(corpo.get("voz") or ""),
                               str(corpo.get("idioma") or ""))


def live_estado(consulta):
    return voz_live.estado()


def live_iniciar(consulta, corpo):
    return voz_live.iniciar(caminhos.dados(), str(corpo.get("sessao") or ""),
                            str(corpo.get("agente") or ""))


def live_audio(consulta, corpo):
    return voz_live.enviar_audio_b64(corpo.get("audio") or "")


def live_parar(consulta, corpo):
    return voz_live.parar()
