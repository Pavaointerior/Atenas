"""Rotas de execução: shell e Python. Embrulho fino sobre `nucleo.runtime`."""

from atenaspy.nucleo import caminhos, runtime
from atenaspy.rotas import sistema

# Comandos internos do terminal (não são shell: são ações do app).
# Nome único, sem apelidos: no Atenas o servidor não existe separado do app.
REINICIAR = ("reiniciar",)
LIMPAR_PYC = ("limpar-pyc",)

# Nomes antigos: em vez de cair no shell e responder "inaccessible or not found",
# o terminal explica qual é o comando certo.
REMOVIDOS = {
    "reiniciar_servidor": "reiniciar",
    "reiniciar-app": "reiniciar",
    "reiniciar_app": "reiniciar",
    "reiniciar.old": "reiniciar",
    "limpar_pyc": "limpar-pyc",
    "limparpyc": "limpar-pyc",
}


def executar_shell_http(consulta, corpo):
    cmd = str(corpo.get("cmd") or "").strip()
    baixo = cmd.lower()

    if baixo in REMOVIDOS:
        certo = REMOVIDOS[baixo]
        return {"codigo": 1, "estourou": False, "segundos": 0.0,
                "saida": "comando removido: %s\nuse: %s\n" % (cmd, certo)}

    if baixo in LIMPAR_PYC:
        limpeza = sistema.limpar_pyc(consulta, {})
        return {"codigo": 0, "estourou": False, "segundos": 0.0,
                "saida": "removidos %d .pyc\n" % limpeza["removidos"]}

    if baixo in REINICIAR:
        if not sistema.pode_reiniciar():
            return {"codigo": 1, "estourou": False, "segundos": 0.0,
                    "saida": "reiniciar so funciona dentro do APK "
                             "(aqui no Termux: Ctrl+C e rode de novo)\n"}
        limpeza = sistema.limpar_pyc(consulta, {})
        sistema._sair_do_processo(atraso=1.0)
        return {"codigo": 0, "estourou": False, "segundos": 0.0,
                "saida": "removidos %d .pyc\nreiniciando: o app vai fechar, abra de novo\n"
                         % limpeza["removidos"]}

    return runtime.executar_shell(
        corpo.get("cmd"),
        prazo=corpo.get("prazo"),
        cwd=caminhos.raiz(),
    )


def executar_python_http(consulta, corpo):
    return runtime.executar_python(
        corpo.get("codigo"),
        prazo=corpo.get("prazo"),
    )
