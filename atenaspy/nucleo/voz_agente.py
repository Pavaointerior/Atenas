"""Ponte entre o modo voz e o agente: prompt, ferramentas, regras e histórico.

Reaproveita o laço do chat de texto, sem mudá-lo. A voz não tem tela de
aprovação: chamada que exige aprovação sai recusada pelo próprio laço.
"""

import json
import logging
import threading
import time

from atenaspy.modulos import agentes, catalogo, laco
from atenaspy.nucleo import sessoes, voz_config, voz_por_agente

logger = logging.getLogger(__name__)

BASE = "Você é o Atenas. Responda curto, em português do Brasil."
AVISO = ("Você está em uma conversa por voz. Não há tela de aprovação: se uma "
         "ferramenta for recusada, diga para o usuário pedir pelo chat de texto.")
HISTORICO_MENSAGENS = 20
HISTORICO_LETRAS = 6000


class Ponte:
    """O que uma ligação de voz precisa saber sobre a sessão e o agente."""

    def __init__(self, pasta_dados, ident_sessao="", agente_id=""):
        self.pasta = pasta_dados
        self.sessao = str(ident_sessao or "")
        if self.sessao:
            agente_id = sessoes.meta(pasta_dados, self.sessao).get("agente") or agente_id
        self.registro = None
        if str(agente_id or "").strip():
            try:
                self.registro = agentes.obter(agente_id)
            except FileNotFoundError:
                logger.warning("voz: agente nao encontrado: %s", agente_id)
        todas = catalogo.catalogo_ferramentas()
        reg = self.registro or {}
        self.modulos = {n: todas[n] for n in reg.get("ferramentas", []) if n in todas}
        self.regras = reg.get("regras", {})
        limites = [m.limite(p) for m, p in laco._ganchos(self.regras, "limite")]
        self.ctx = {"agente": reg.get("id", ""), "casa": reg.get("casa", ""),
                    "projetos": reg.get("projetos", []),
                    "limite_resultado": min(limites) if limites else None}
        self.estado = {"rodada": 0, "chamadas": 0, "segundos": 0.0, "tokens": 0,
                       "historico": []}
        self.inicio = time.time()
        self._trava = threading.Lock()
        self._papel, self._texto = "", ""
        self._falas, self._numero = [], 0

    def ferramentas(self):
        return [{"type": "function", "name": m.NOME, "description": m.DESCRICAO,
                 "parameters": m.PARAMETROS} for m in self.modulos.values()]

    def instrucoes(self):
        partes = [laco._sistema(self.registro, self.modulos, self.ctx) or BASE, AVISO]
        jeito = voz_por_agente.jeito(self) or voz_config.ler(self.pasta).get("jeito")
        if jeito:
            partes.append("Jeito de falar pedido pelo usuário: " + jeito)
        conversa = self._conversa()
        if conversa:
            partes.append("Conversa até agora:\n" + conversa)
        return "\n\n".join(partes)

    def _conversa(self):
        if not self.sessao:
            return ""
        linhas = []
        for item in sessoes.ler(self.pasta, self.sessao)["mensagens"]:
            texto = item.get("content")
            if item.get("role") in ("user", "assistant") and isinstance(texto, str) and texto:
                quem = "Usuário" if item["role"] == "user" else "Você"
                linhas.append(quem + ": " + texto)
        return "\n".join(linhas[-HISTORICO_MENSAGENS:])[-HISTORICO_LETRAS:]

    def executar(self, nome, argumentos, ident):
        """Roda uma chamada passando pelas regras. Devolve (resultado, houve_erro)."""
        with self._trava:
            self.estado["rodada"] += 1
            self.estado["segundos"] = time.time() - self.inicio
            for regra, params in laco._ganchos(self.regras, "rodada"):
                decisao = regra.rodada(params, self.estado)
                if decisao and decisao.get("ferramentas") is False:
                    return {"erro": decisao.get("aviso") or "limite do agente atingido"}, True
            self.estado["chamadas"] += 1
            chamada = {"id": ident, "function": {"name": nome, "arguments": argumentos}}
            nome, modulo, args, erro = laco._preparar(
                chamada, self.modulos, self.regras, self.estado, None)
        if erro:
            return {"erro": erro}, True
        texto, imagem = laco._finalizar(laco._rodar(modulo, args, self.ctx), self.regras)
        try:
            saida = json.loads(texto)
        except ValueError:
            saida = {"texto": texto}
        if not isinstance(saida, dict):
            saida = {"valor": saida}
        if imagem:
            saida["aviso"] = "imagem não pode ser vista no modo voz"
        return saida, "erro" in saida

    def ouvir(self, papel, texto):
        """Junta a transcrição; grava quando quem fala muda."""
        with self._trava:
            if papel != self._papel:
                self._gravar()
                self._papel = papel
            if not self._texto:
                self._numero += 1
                self._falas = self._falas[-39:] + [{"n": self._numero, "papel": papel, "texto": ""}]
            self._texto += texto
            self._falas[-1]["texto"] = self._texto

    def falas(self):
        """Últimas falas da ligação, para a tela mostrar na hora."""
        with self._trava:
            return [dict(f) for f in self._falas]

    def fechar_fala(self):
        with self._trava:
            self._gravar()

    def _gravar(self):
        texto, self._texto = self._texto.strip(), ""
        if texto and self.sessao:
            try:
                sessoes.anexar(self.pasta, self.sessao,
                               {"role": self._papel, "content": texto})
            except (OSError, ValueError) as erro:
                logger.warning("voz: nao gravei a fala: %s", erro)
