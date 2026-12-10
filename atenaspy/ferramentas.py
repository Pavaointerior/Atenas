"""Fachada das ferramentas do Atenas.

É o único lugar que a interface (e, no F3, o agente) precisa conhecer:
arquivos, execução e provedores. Cada ferramenta é implementada no módulo
específico; aqui só se reexporta, para não duplicar regra.
"""

from atenaspy.nucleo import config, provedor, runtime
from atenaspy.rotas import arquivos as _arquivos

listar = _arquivos.listar
ler = _arquivos.ler
gravar = _arquivos.gravar
criar_pasta = _arquivos.criar_pasta
renomear = _arquivos.renomear
apagar = _arquivos.apagar
baixar = _arquivos.baixar
enviar = _arquivos.enviar
backups = _arquivos.backups
restaurar = _arquivos.restaurar

executar_shell = runtime.executar_shell
executar_python = runtime.executar_python

ler_config = config.ler
publico = config.publico
salvar_provedor = config.salvar_provedor
remover_provedor = config.remover_provedor
definir_ativo = config.definir_ativo
modelos = provedor.modelos
