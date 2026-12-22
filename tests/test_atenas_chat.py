"""Testes do chat: motor de tarefas, rotas do turno e anexos.

Sem rede: o agente é substituído por uma função de mentira que publica os
mesmos eventos que o de verdade, então o job é exercitado de ponta a ponta.
"""

import http.client
import json
import os
import tempfile
import threading
import time
import unittest

from atenaspy.nucleo import caminhos, config, jobs, sessoes
from atenaspy.modulos import laco as agente
from atenaspy.rotas import estatico

TOKEN = "token-chat"


def agente_curto(pasta, ident, texto, ao_evento, agente_id="",
                 parar=None, fila=None, anexos=(), modelo="", **extras):
    """Publica raciocínio, texto, uma execução e o fim do turno.

    Grava na sessão como o agente de verdade: é o que as rotas devolvem.
    """
    registro = {"role": "user", "content": str(texto or "").strip()}
    if anexos:
        registro["anexos"] = [{"nome": a.get("nome", ""), "tipo": a.get("tipo", "")}
                              for a in anexos]
    sessoes.anexar(pasta, ident, registro)

    ao_evento({"tipo": "raciocinio", "texto": "pensando"})
    ao_evento({"tipo": "delta", "texto": "olá"})
    ao_evento({"tipo": "chamada", "nome": "listar", "argumentos": "{}"})
    ao_evento({"tipo": "resultado", "nome": "listar", "resultado": "[]"})
    ao_evento({"tipo": "delta", "texto": " pronto"})
    ao_evento({"tipo": "fim", "uso": {"prompt_tokens": 10, "completion_tokens": 5},
               "janela": 64000})
    sessoes.anexar(pasta, ident, {"role": "assistant", "content": "olá pronto",
                                  "raciocinio": "pensando"})
    return "olá pronto"


def agente_esperto(pasta, ident, texto, ao_evento, agente_id="",
                   parar=None, fila=None, **extras):
    """Fica vivo esperando uma mensagem na fila (para injetar e parar)."""
    ao_evento({"tipo": "delta", "texto": "primeira"})
    for _ in range(80):
        if parar and parar():
            return ""
        extra = fila() if fila else None
        if extra:
            ao_evento({"tipo": "usuario", "texto": extra})
            ao_evento({"tipo": "delta", "texto": " | " + extra})
            ao_evento({"tipo": "fim", "uso": {"prompt_tokens": 3, "completion_tokens": 2},
                       "janela": 128000})
            return "ok"
        time.sleep(0.02)
    return ""


def esperar(condicao, limite=3.0):
    fim = time.time() + limite
    while time.time() < fim:
        if condicao():
            return True
        time.sleep(0.02)
    return False


class BaseChat(unittest.TestCase):
    def setUp(self):
        self.antiga = caminhos.RAIZ
        self.tmp = tempfile.mkdtemp(prefix="atenas-chat-")
        caminhos.RAIZ = self.tmp
        caminhos.garantir()
        os.makedirs(os.path.join(self.tmp, "www"), exist_ok=True)
        with open(os.path.join(self.tmp, "www", "index.html"), "w",
                  encoding="utf-8") as arquivo:
            arquivo.write("x")
        self.original = agente.responder
        agente.responder = agente_curto
        self.sessao = sessoes.criar(caminhos.dados(), "teste")

    def tearDown(self):
        # A thread do job grava no disco depois de mudar o estado; se a pasta
        # for apagada antes disso, a gravação falha e suja o log do teste.
        esperar(lambda: not jobs._CONTROLE)
        agente.responder = self.original
        caminhos.RAIZ = self.antiga
        for raiz, pastas, nomes in os.walk(self.tmp, topdown=False):
            for nome in nomes:
                os.remove(os.path.join(raiz, nome))
            for nome in pastas:
                os.rmdir(os.path.join(raiz, nome))
        os.rmdir(self.tmp)


class TestMotorDeTarefas(BaseChat):
    def test_transcricao_e_uso(self):
        job = jobs.iniciar(caminhos.dados(), self.sessao["id"], "oi")
        self.assertEqual(job["estado"], "rodando")
        self.assertTrue(esperar(lambda: jobs.ler(caminhos.dados(), job["id"])["estado"]
                                == "concluido"))
        lido = jobs.ler(caminhos.dados(), job["id"])
        papeis = [item["role"] for item in lido["transcricao"]]
        self.assertEqual(papeis, ["raciocinio", "assistant", "passo", "assistant"])
        self.assertEqual(lido["transcricao"][1]["content"], "olá")
        self.assertEqual(lido["transcricao"][2]["content"], "[]")
        self.assertEqual(lido["entrada"], 10)
        self.assertEqual(lido["saida"], 5)
        self.assertEqual(lido["janela"], 64000)
        self.assertTrue(lido["uso_ok"])
        self.assertEqual(lido["parcial"], "")
        self.assertEqual(lido["base"], 0)

    def test_uma_tarefa_por_sessao(self):
        agente.responder = agente_esperto
        job = jobs.iniciar(caminhos.dados(), self.sessao["id"], "a")
        with self.assertRaises(jobs.Ocupada) as erro:
            jobs.iniciar(caminhos.dados(), self.sessao["id"], "b")
        self.assertEqual(erro.exception.job, job["id"])
        self.assertEqual(jobs.ativos(caminhos.dados()), {self.sessao["id"]: job["id"]})
        jobs.parar(caminhos.dados(), job["id"])
        self.assertTrue(esperar(lambda: not jobs.ativos(caminhos.dados())))

    def test_base_conta_o_que_ja_havia(self):
        primeiro = jobs.iniciar(caminhos.dados(), self.sessao["id"], "a")
        self.assertTrue(esperar(lambda: jobs.ler(caminhos.dados(), primeiro["id"])["estado"]
                                == "concluido"))
        segundo = jobs.iniciar(caminhos.dados(), self.sessao["id"], "b")
        self.assertEqual(segundo["base"], 2)
        self.assertTrue(esperar(lambda: jobs.ler(caminhos.dados(), segundo["id"])["estado"]
                                == "concluido"))

    def test_job_antigo_volta_do_disco(self):
        job = jobs.iniciar(caminhos.dados(), self.sessao["id"], "oi")
        self.assertTrue(esperar(lambda: jobs.ler(caminhos.dados(), job["id"])["estado"]
                                == "concluido"))
        with jobs._LOCK:
            jobs._JOBS.clear()
        lido = jobs.ler(caminhos.dados(), job["id"])
        self.assertEqual(lido["estado"], "concluido")
        self.assertEqual(lido["transcricao"][-1]["content"], " pronto")

    def test_parar_muda_o_estado(self):
        agente.responder = agente_esperto
        job = jobs.iniciar(caminhos.dados(), self.sessao["id"], "a")
        self.assertTrue(jobs.parar(caminhos.dados(), job["id"]))
        self.assertTrue(esperar(lambda: jobs.ler(caminhos.dados(), job["id"])["estado"]
                                == "parado"))
        self.assertFalse(jobs.parar(caminhos.dados(), job["id"]))

    def test_injetar_chega_ao_agente(self):
        agente.responder = agente_esperto
        job = jobs.iniciar(caminhos.dados(), self.sessao["id"], "a")
        self.assertTrue(jobs.injetar(caminhos.dados(), job["id"], "no meio"))
        self.assertTrue(esperar(lambda: jobs.ler(caminhos.dados(), job["id"])["estado"]
                                in ("concluido", "erro")))
        lido = jobs.ler(caminhos.dados(), job["id"])
        self.assertEqual(lido["transcricao"][1], {"role": "user", "content": "no meio"})
        self.assertEqual(lido["transcricao"][2]["content"], " | no meio")
        self.assertFalse(jobs.injetar(caminhos.dados(), job["id"], "tarde"))

    def test_falha_do_agente_vira_erro(self):
        def quebrado(*argumentos, **extras):
            raise ValueError("provedor fora do ar")

        agente.responder = quebrado
        job = jobs.iniciar(caminhos.dados(), self.sessao["id"], "a")
        self.assertTrue(esperar(lambda: jobs.ler(caminhos.dados(), job["id"])["estado"]
                                == "erro"))
        lido = jobs.ler(caminhos.dados(), job["id"])
        self.assertEqual(lido["erro"], "provedor fora do ar")
        self.assertEqual(lido["transcricao"][-1]["erro"], "provedor fora do ar")

    def test_id_invalido_nao_le_arquivo(self):
        self.assertIsNone(jobs.ler(caminhos.dados(), "../../etc/passwd"))
        self.assertIsNone(jobs.ler(caminhos.dados(), "j_abc"))

    def test_sessao_precisa_existir(self):
        with self.assertRaises(FileNotFoundError):
            jobs.iniciar(caminhos.dados(), "s_1797000000000", "oi")


class TestCorpoDaMensagem(unittest.TestCase):
    def test_texto_simples(self):
        self.assertEqual(agente._corpo_usuario("oi", []),
                         {"role": "user", "content": "oi"})

    def test_arquivo_entra_no_texto(self):
        corpo = agente._corpo_usuario("olha", [{"nome": "a.pdf", "tipo": "application/pdf"}])
        self.assertEqual(corpo["content"], "olha\n📌 Anexo: a.pdf")

    def test_duracao_e_raciocinio_ficam_so_no_registro(self):
        entrada = [{"role": "assistant", "content": "oi", "duracao": 3,
                    "raciocinio": "pensei"}]
        self.assertEqual(agente._para_api(entrada),
                         [{"role": "assistant", "content": "oi"}])

    def test_imagem_vira_parte(self):
        corpo = agente._corpo_usuario("olha", [
            {"nome": "a.png", "tipo": "image/png", "dataUrl": "data:image/png;base64,AA"},
            {"nome": "b.txt", "tipo": "text/plain"},
        ])
        self.assertIsInstance(corpo["content"], list)
        self.assertEqual(corpo["content"][0]["text"], "olha\n📌 Anexo: b.txt")
        self.assertEqual(corpo["content"][1]["image_url"]["url"], "data:image/png;base64,AA")


class TestRotasDoTurno(BaseChat):
    def setUp(self):
        super().setUp()
        self.servidor = estatico.criar_servidor(
            "127.0.0.1", 0, os.path.join(self.tmp, "www"), TOKEN)
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()

    def tearDown(self):
        self.servidor.shutdown()
        self.servidor.server_close()
        super().tearDown()

    def pedir(self, metodo, caminho, corpo=None):
        conexao = http.client.HTTPConnection(
            "127.0.0.1", self.servidor.server_address[1], timeout=30)
        cabecalhos = {"X-Atenas-Token": TOKEN}
        dados = None
        if corpo is not None:
            dados = json.dumps(corpo).encode()
            cabecalhos["Content-Type"] = "application/json"
        conexao.request(metodo, caminho, body=dados, headers=cabecalhos)
        resposta = conexao.getresponse()
        bruto = resposta.read()
        conexao.close()
        try:
            return resposta.status, json.loads(bruto or b"{}")
        except ValueError:
            return resposta.status, {"bruto": bruto.decode("utf-8", "replace")}

    def test_turno_completo_pelas_rotas(self):
        status, criado = self.pedir("POST", "/api/chat",
                                    {"mensagem": "oi", "sessao": self.sessao["id"]})
        self.assertEqual(status, 200)
        self.assertIn("job", criado)
        self.assertEqual(criado["sessao"], self.sessao["id"])

        status, ativos = self.pedir("GET", "/api/jobs/ativos")
        self.assertEqual(status, 200)
        self.assertIn("ativos", ativos)

        self.assertTrue(esperar(lambda: self.pedir(
            "GET", "/api/job?id=" + criado["job"])[1].get("estado") == "concluido"))
        status, job = self.pedir("GET", "/api/job?id=" + criado["job"])
        self.assertEqual(status, 200)
        self.assertEqual(job["transcricao"][-1]["content"], " pronto")

        status, meta = self.pedir("GET", "/api/sessao?id=" + self.sessao["id"])
        self.assertEqual(status, 200)
        self.assertEqual(meta["mensagens"][0]["content"], "oi")

    def test_segunda_tarefa_devolve_409(self):
        agente.responder = agente_esperto
        status, criado = self.pedir("POST", "/api/chat",
                                    {"mensagem": "a", "sessao": self.sessao["id"]})
        self.assertEqual(status, 200)
        status, corpo = self.pedir("POST", "/api/chat",
                                   {"mensagem": "b", "sessao": self.sessao["id"]})
        self.assertEqual(status, 409)
        self.assertEqual(corpo["job"], criado["job"])

        status, parado = self.pedir("POST", "/api/job/parar", {"id": criado["job"]})
        self.assertEqual(status, 200)
        self.assertTrue(parado["ok"])

    def test_injetar_pela_rota(self):
        agente.responder = agente_esperto
        status, criado = self.pedir("POST", "/api/chat",
                                    {"mensagem": "a", "sessao": self.sessao["id"]})
        self.assertEqual(status, 200)
        status, corpo = self.pedir("POST", "/api/job/mensagem",
                                   {"id": criado["job"], "mensagem": "aqui"})
        self.assertEqual((status, corpo.get("ok")), (200, True))
        self.assertTrue(esperar(lambda: self.pedir(
            "GET", "/api/job?id=" + criado["job"])[1].get("estado") == "concluido"))

    def test_job_inexistente_e_sessao_inexistente(self):
        self.assertEqual(self.pedir("GET", "/api/job?id=j_1797000000000")[0], 404)
        self.assertEqual(self.pedir("GET", "/api/job?id=../etc")[0], 404)
        self.assertEqual(self.pedir("POST", "/api/chat",
                                    {"mensagem": "oi",
                                     "sessao": "s_1797000000000"})[0], 404)

    def test_anexo_fica_no_registro(self):
        status, _ = self.pedir("POST", "/api/chat", {
            "mensagem": "olha", "sessao": self.sessao["id"],
            "anexos": [{"nome": "a.txt", "tipo": "text/plain"}]})
        self.assertEqual(status, 200)
        self.assertTrue(esperar(lambda: self.pedir(
            "GET", "/api/sessao?id=" + self.sessao["id"])[1]["mensagens"]))
        _, dados = self.pedir("GET", "/api/sessao?id=" + self.sessao["id"])
        primeira = dados["mensagens"][0]
        self.assertEqual(primeira["content"], "olha")
        self.assertEqual(primeira["anexos"], [{"nome": "a.txt", "tipo": "text/plain"}])

    def test_modelos_cadastrados(self):
        config.salvar_provedor(caminhos.dados(), {
            "nome": "Teste", "url": "https://exemplo.invalid/v1",
            "modelos": ["um", "dois"], "chave": "k"})
        status, dados = self.pedir("GET", "/api/modelos")
        self.assertEqual(status, 200)
        self.assertEqual([item["valor"] for item in dados["modelos"]],
                         ["teste/um", "teste/dois"])
        self.assertEqual(dados["atual"], "teste/um")


if __name__ == "__main__":
    unittest.main()