"""Testes de regressão do motor de tarefas (jobs).

Cobrem os defeitos corrigidos: id único, controle liberado só no fim,
mensagem no fim do turno, casamento de resultado por id, erro sem duplicar,
job órfão reconciliado e uso inconsistente de cache.
"""

import json
import os
import tempfile
import threading
import time
import unittest

from atenaspy.nucleo import caminhos, jobs, sessoes
from atenaspy.modulos import laco as agente


def esperar(condicao, limite=3.0):
    fim = time.time() + limite
    while time.time() < fim:
        if condicao():
            return True
        time.sleep(0.02)
    return False


def agente_paralelo(pasta, ident, texto, ao_evento, agente_id="", parar=None,
                    fila=None, **extras):
    """Duas ferramentas no mesmo turno, com ids distintos."""
    ao_evento({"tipo": "chamada", "nome": "a", "argumentos": "{}", "id": "c1"})
    ao_evento({"tipo": "chamada", "nome": "b", "argumentos": "{}", "id": "c2"})
    ao_evento({"tipo": "resultado", "nome": "b", "id": "c2", "resultado": "B"})
    ao_evento({"tipo": "resultado", "nome": "a", "id": "c1", "resultado": "A"})
    ao_evento({"tipo": "fim", "uso": {"prompt_tokens": 5, "completion_tokens": 1,
                                      "prompt_tokens_details": {"cached_tokens": 99}},
               "janela": 1000})
    return "ok"


def agente_esperando(pasta, ident, texto, ao_evento, agente_id="", parar=None,
                     fila=None, **extras):
    for _ in range(150):
        if parar and parar():
            return ""
        extra = fila() if fila else None
        if extra:
            ao_evento({"tipo": "usuario", "texto": extra})
            return "ok"
        time.sleep(0.02)
    return ""


def agente_erro(pasta, ident, texto, ao_evento, agente_id="", parar=None,
                fila=None, **extras):
    ao_evento({"tipo": "delta", "texto": "parcial"})
    raise ValueError("provedor fora do ar")


class BaseJobs(unittest.TestCase):
    def setUp(self):
        self.antiga = caminhos.RAIZ
        self.tmp = tempfile.mkdtemp(prefix="atenas-jobs-")
        caminhos.RAIZ = self.tmp
        caminhos.garantir()
        self.original = agente.responder
        self.sessao = sessoes.criar(caminhos.dados(), "teste")

    def tearDown(self):
        agente.responder = self.original
        caminhos.RAIZ = self.antiga
        for raiz, pastas, nomes in os.walk(self.tmp, topdown=False):
            for nome in nomes:
                os.remove(os.path.join(raiz, nome))
            for nome in pastas:
                os.rmdir(os.path.join(raiz, nome))
        os.rmdir(self.tmp)


class TestRegressoes(BaseJobs):
    def test_ids_unicos_em_rajada(self):
        ids = [jobs.novo_id() for _ in range(500)]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(jobs.PADRAO_ID.match(i) for i in ids))

    def test_resultado_casa_por_id(self):
        agente.responder = agente_paralelo
        job = jobs.iniciar(caminhos.dados(), self.sessao["id"], "oi")
        self.assertTrue(esperar(lambda: jobs.ler(caminhos.dados(), job["id"])["estado"]
                                == "concluido"))
        passos = [i for i in jobs.ler(caminhos.dados(), job["id"])["transcricao"]
                  if i["role"] == "passo"]
        self.assertEqual([(p["ferramenta"], p["content"]) for p in passos],
                         [("a", "A"), ("b", "B")])

    def test_erro_nao_duplica(self):
        agente.responder = agente_erro
        job = jobs.iniciar(caminhos.dados(), self.sessao["id"], "oi")
        self.assertTrue(esperar(lambda: jobs.ler(caminhos.dados(), job["id"])["estado"]
                                == "erro"))
        lido = jobs.ler(caminhos.dados(), job["id"])
        erros = [i for i in lido["transcricao"] if i.get("erro")]
        self.assertEqual(len(erros), 1)
        self.assertIn("fora do ar", lido["erro"])

    def test_cache_inconsistente_nao_estoura(self):
        agente.responder = agente_paralelo
        job = jobs.iniciar(caminhos.dados(), self.sessao["id"], "oi")
        self.assertTrue(esperar(lambda: jobs.ler(caminhos.dados(), job["id"])["estado"]
                                == "concluido"))
        lido = jobs.ler(caminhos.dados(), job["id"])
        self.assertEqual(lido["cache_hit"], 5)
        self.assertEqual(lido["cache_miss"], 0)

    def test_injetar_recusa_depois_do_fim(self):
        agente.responder = agente_paralelo
        job = jobs.iniciar(caminhos.dados(), self.sessao["id"], "oi")
        self.assertTrue(esperar(lambda: jobs.ler(caminhos.dados(), job["id"])["estado"]
                                == "concluido"))
        self.assertFalse(jobs.injetar(caminhos.dados(), job["id"], "tarde"))

    def test_injetar_entra_no_turno(self):
        agente.responder = agente_esperando
        job = jobs.iniciar(caminhos.dados(), self.sessao["id"], "oi")
        self.assertTrue(esperar(lambda: jobs.injetar(caminhos.dados(), job["id"], "meio")))
        self.assertTrue(esperar(lambda: jobs.ler(caminhos.dados(), job["id"])["estado"]
                                == "concluido"))
        papeis = [i["role"] for i in jobs.ler(caminhos.dados(), job["id"])["transcricao"]]
        self.assertIn("user", papeis)

    def test_parar_libera_controle_depois(self):
        agente.responder = agente_esperando
        job = jobs.iniciar(caminhos.dados(), self.sessao["id"], "oi")
        self.assertTrue(jobs.parar(caminhos.dados(), job["id"]))
        self.assertTrue(esperar(lambda: jobs.ler(caminhos.dados(), job["id"])["estado"]
                                == "parado"))
        self.assertTrue(esperar(lambda: not jobs.parar(caminhos.dados(), job["id"])))
        # A sessão volta a aceitar tarefa depois de parada.
        agente.responder = agente_paralelo
        novo = jobs.iniciar(caminhos.dados(), self.sessao["id"], "de novo")
        self.assertEqual(novo["estado"], "rodando")
        self.assertTrue(esperar(lambda: jobs.ler(caminhos.dados(), novo["id"])["estado"]
                                == "concluido"))

    def test_job_orfao_vira_parado(self):
        jid = jobs.novo_id()
        pasta = os.path.join(caminhos.dados(), "jobs")
        os.makedirs(pasta, exist_ok=True)
        with open(os.path.join(pasta, jid + ".json"), "w", encoding="utf-8") as arquivo:
            json.dump({"id": jid, "sessao": self.sessao["id"], "estado": "rodando",
                       "transcricao": [], "atualizado": time.time()}, arquivo)
        lido = jobs.ler(caminhos.dados(), jid)
        self.assertEqual(lido["estado"], "parado")
        self.assertIn("reinicio", lido["erro"])

    def test_gravacao_nao_segura_lock(self):
        """Gravar em disco não pode bloquear a leitura de outro job."""
        agente.responder = agente_esperando
        job = jobs.iniciar(caminhos.dados(), self.sessao["id"], "oi")
        travas = []
        original = jobs._gravar

        def gravar_lento(pasta, dados):
            travas.append(threading.current_thread().name)
            time.sleep(0.05)
            original(pasta, dados)

        jobs._gravar = gravar_lento
        try:
            inicio = time.time()
            for _ in range(5):
                jobs.ler(caminhos.dados(), job["id"])
            self.assertLess(time.time() - inicio, 0.2)
        finally:
            jobs._gravar = original
            jobs.parar(caminhos.dados(), job["id"])


class Aprovacao(unittest.TestCase):
    """A janela de aprovação: o job pausa e só segue com a resposta do usuário."""

    def setUp(self):
        self.antiga = caminhos.RAIZ
        self.tmp = tempfile.mkdtemp(prefix="atenas-aprov-")
        caminhos.RAIZ = self.tmp
        caminhos.garantir()
        self.original = agente.responder
        self.sessao = sessoes.criar(caminhos.dados(), "teste")

    def tearDown(self):
        agente.responder = self.original
        caminhos.RAIZ = self.antiga

    def _agente(self, resposta):
        def rodar(pasta, ident, texto, ao_evento, agente_id="", parar=None,
                  fila=None, aprovar=None, **extras):
            aceito = aprovar("O agente quer usar gravar. Aprovar?", "gravar",
                             {"caminho": "a.txt"})
            ao_evento({"tipo": "delta", "texto": "aceito=%s" % aceito})
            return "fim"
        agente.responder = rodar

    def test_aprovar_libera_a_ferramenta(self):
        self._agente(True)
        job = jobs.iniciar(caminhos.dados(), self.sessao["id"], "oi")
        self.assertTrue(esperar(lambda: (jobs.ler(caminhos.dados(), job["id"]) or {})
                                .get("aprovacao")), "a tela precisa ver o pedido")
        pendente = jobs.aprovacao_pendente(job["id"])
        self.assertEqual(pendente["nome"], "gravar")
        self.assertTrue(jobs.responder_aprovacao(caminhos.dados(), job["id"], True))
        self.assertTrue(esperar(lambda: (jobs.ler(caminhos.dados(), job["id"]) or {})
                                .get("estado") == "concluido"))
        final = jobs.ler(caminhos.dados(), job["id"])
        self.assertIsNone(final.get("aprovacao"))
        textos = [i.get("content") or "" for i in final["transcricao"]]
        self.assertTrue(any("aceito=True" in t for t in textos))

    def test_recusar_bloqueia_a_ferramenta(self):
        self._agente(False)
        job = jobs.iniciar(caminhos.dados(), self.sessao["id"], "oi")
        self.assertTrue(esperar(lambda: (jobs.ler(caminhos.dados(), job["id"]) or {})
                                .get("aprovacao")))
        self.assertTrue(jobs.responder_aprovacao(caminhos.dados(), job["id"], False))
        self.assertTrue(esperar(lambda: (jobs.ler(caminhos.dados(), job["id"]) or {})
                                .get("estado") == "concluido"))
        final = jobs.ler(caminhos.dados(), job["id"])
        textos = [i.get("content") or "" for i in final["transcricao"]]
        self.assertTrue(any("aceito=False" in t for t in textos))

    def test_sem_pedido_responder_devolve_false(self):
        self._agente(True)
        self.assertFalse(jobs.responder_aprovacao(caminhos.dados(), "j_0000000000000000", True))

    def test_parar_acorda_a_aprovacao(self):
        def rodar(pasta, ident, texto, ao_evento, agente_id="", parar=None,
                  fila=None, aprovar=None, **extras):
            aprovar("Aprovar?", "gravar", {})
            return "fim"
        agente.responder = rodar
        job = jobs.iniciar(caminhos.dados(), self.sessao["id"], "oi")
        self.assertTrue(esperar(lambda: (jobs.ler(caminhos.dados(), job["id"]) or {})
                                .get("aprovacao")))
        jobs.parar(caminhos.dados(), job["id"])
        self.assertTrue(esperar(lambda: (jobs.ler(caminhos.dados(), job["id"]) or {})
                                .get("estado") == "parado", limite=5.0))


if __name__ == "__main__":
    unittest.main()
