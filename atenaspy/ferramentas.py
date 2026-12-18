"""Fachada das ferramentas do Atenas.

É o único lugar que a interface e o agente precisam conhecer: arquivos,
execução, provedores, agentes e projetos. Cada item é implementado no módulo
específico; aqui só se reexporta, para não duplicar regra.
"""

from atenaspy.nucleo import agentes, config, navegacao, projetos, provedor, runtime
from atenaspy.rotas import arquivos as _arquivos

# arquivos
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

# execução
executar_shell = runtime.executar_shell
executar_python = runtime.executar_python

# provedores
ler_config = config.ler
publico = config.publico
salvar_provedor = config.salvar_provedor
remover_provedor = config.remover_provedor
definir_modelo = config.definir_modelo
modelos_disponiveis = config.modelos_disponiveis
resolver_modelo = config.resolver_modelo
descobrir_modelos = provedor.modelos

# agentes e projetos
listar_agentes = agentes.listar
obter_agente = agentes.obter
salvar_agente = agentes.salvar
apagar_agente = agentes.apagar
ferramentas_do_modo = agentes.ferramentas_do_modo
listar_projetos = projetos.listar

# navegador do agente
nav_abrir = navegacao.abrir
nav_ver = navegacao.ver
nav_clicar = navegacao.clicar
nav_digitar = navegacao.digitar
nav_rolar = navegacao.rolar
nav_voltar = navegacao.voltar
nav_print = navegacao.captura
