"""Rotas de execução: shell e Python. Embrulho fino sobre `nucleo.runtime`."""

from atenaspy.nucleo import caminhos, runtime


def executar_shell_http(consulta, corpo):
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
