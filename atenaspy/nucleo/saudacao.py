"""Live aberto pela voz: um aviso em texto faz o agente falar primeiro."""

from atenaspy.nucleo import voz_live

AVISO = ("(Aviso do aplicativo, não é fala do usuário: ele acabou de te chamar "
         "pela voz. Cumprimente em uma frase curta e espere o pedido.)")


def saudar():
    sessao = voz_live.sessao_aberta()
    if sessao is None:
        return {"ok": False}
    if "duplex" in str(sessao.cfg.get("modelo")):
        return {"ok": False}  # este modelo não aceita texto no meio da conversa
    sessao.texto(AVISO)
    return {"ok": True}
