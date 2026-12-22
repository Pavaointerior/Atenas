"""F3: streaming, laço de ferramentas e sessões — com um provedor falso local."""

import http.client
import http.server
import json
import os
import tempfile
import threading
import time
import unittest
from typing import ClassVar

from atenaspy.nucleo import caminhos, config, sessoes
from atenaspy.modulos import laco as agente
from atenaspy.rotas import estatico

TOKEN = "token-f3"


class ProvedorFalso(http.server.BaseHTTPRequestHandler):
    """Emula /models e /chat/completions (SSE), com tool_call na primeira ida."""

    chamadas = 0
    recebidas: ClassVar[list] = []  # mensagens da última requisição, para inspecionar no teste

    def log_message(self, formato, *args):
        pass

    def _json(self, dados):
        corpo = json.dumps(dados).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        if self.path.endswith("/models"):
            self._json({"data": [{"id": "fake-1"}, {"id": "fake-2"}]})
        else:
            self.send_error(404)

    def do_POST(self):
        tamanho = int(self.headers.get("Content-Length") or 0)
        pedido = json.loads(self.rfile.read(tamanho) or b"{}")
        mensagens = pedido.get("messages") or []
        tem_tool = any(m.get("role") == "tool" for m in mensagens)
        ProvedorFalso.chamadas += 1
        ProvedorFalso.recebidas = mensagens

        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True

        if not tem_tool:
            pedacos = [
                {"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "c1", "function": {
                    "name": "listar", "arguments": "{\"dir\":"}}]}}]},
                {"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {
                    "arguments": "\"www\"}"}}]}}]},
                {"choices": [{"delta": {}, "finish_reason": "tool_calls"}]},
            ]
        else:
            pedacos = [
                {"choices": [{"delta": {"reasoning_content": "vou olhar a pasta "}}]},
                {"choices": [{"delta": {"reasoning_content": "e resumir."}}]},
                {"choices": [{"delta": {"content": "li "}}]},
                {"choices": [{"delta": {"content": "a pasta"}}]},
                {"choices": [{"delta": {}, "finish_reason": "stop"}],
                 "usage": {"total_tokens": 7}},
            ]
        for pedaco in pedacos:
            self.wfile.write(b"data: " + json.dumps(pedaco).encode() + b"\n\n")
            self.wfile.flush()
        self.wfile.write(b"data: [DONE]\n\n")
        self.wfile.flush()


class BaseF3(unittest.TestCase):
    def setUp(self):
        self.antiga = caminhos.RAIZ
        self.tmp = tempfile.mkdtemp(prefix="atenas-f3-")
        caminhos.RAIZ = self.tmp
        os.makedirs(os.path.join(self.tmp, "www"))
        with open(os.path.join(self.tmp, "www", "index.html"), "w") as f:
            f.write("x")
        self.fake = http.server.ThreadingHTTPServer(("127.0.0.1", 0), ProvedorFalso)
        self.fake.daemon_threads = True
        threading.Thread(target=self.fake.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.fake.server_address[1]}/v1"
        config.salvar_provedor(caminhos.dados(), {
            "nome": "Fake", "base_url": self.base, "modelo": "fake-1", "chave": "sk-teste"})

    def tearDown(self):
        self.fake.shutdown()
        self.fake.server_close()
        caminhos.RAIZ = self.antiga
        for raiz, pastas, nomes in os.walk(self.tmp, topdown=False):
            for nome in nomes:
                os.remove(os.path.join(raiz, nome))
            for nome in pastas:
                os.rmdir(os.path.join(raiz, nome))
        os.rmdir(self.tmp)


class TestAgente(BaseF3):
    def test_modelos_do_fake(self):
        from atenaspy.nucleo import provedor
        ok, modelos, mensagem = provedor.modelos(caminhos.dados(), "fake")
        self.assertTrue(ok, mensagem)
        self.assertEqual(modelos, ["fake-1", "fake-2"])

    def test_loop_com_ferramenta(self):
        sessao = sessoes.criar(caminhos.dados())
        eventos = []
        resposta = agente.responder(caminhos.dados(), sessao["id"], "liste www",
                                    eventos.append)
        tipos = [e["tipo"] for e in eventos]
        nomes = [e.get("nome") for e in eventos if e["tipo"] == "chamada"]
        self.assertIn("delta", tipos)
        self.assertIn("fim", tipos)
        self.assertEqual(nomes, ["listar"])
        self.assertEqual(resposta, "li a pasta")
        guardadas = sessoes.ler(caminhos.dados(), sessao["id"])["mensagens"]
        papeis = [m["role"] for m in guardadas]
        self.assertEqual(papeis, ["user", "assistant", "tool", "assistant"])

    def test_sem_provedor_ativo(self):
        pasta = tempfile.mkdtemp()
        original = caminhos.RAIZ
        caminhos.RAIZ = pasta
        try:
            sessao = sessoes.criar(pasta)
            with self.assertRaises(ValueError):
                agente.responder(pasta, sessao["id"], "oi", lambda e: None)
        finally:
            caminhos.RAIZ = original

    def test_mensagem_vazia(self):
        sessao = sessoes.criar(caminhos.dados())
        with self.assertRaises(ValueError):
            agente.responder(caminhos.dados(), sessao["id"], "  ", lambda e: None)


class TestChatHTTP(BaseF3):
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
        return resposta.status, resposta.getheader("Content-Type"), bruto

    def test_turno_pela_rota_de_job(self):
        """O turno agora nasce como tarefa e é acompanhado por /api/job."""
        sessao = sessoes.criar(caminhos.dados())
        codigo, tipo, bruto = self.pedir(
            "POST", "/api/chat", {"mensagem": "liste www", "sessao": sessao["id"]})
        self.assertEqual(codigo, 200)
        self.assertIn("application/json", tipo)
        criado = json.loads(bruto)
        self.assertEqual(criado["sessao"], sessao["id"])
        self.assertIn("job", criado)

        job = {}
        for _ in range(100):
            codigo, _, bruto = self.pedir("GET", "/api/job?id=" + criado["job"])
            self.assertEqual(codigo, 200)
            job = json.loads(bruto)
            if job["estado"] in ("concluido", "erro", "parado"):
                break
            time.sleep(0.05)
        self.assertEqual(job["estado"], "concluido")
        texto = "".join(item.get("content", "") for item in job["transcricao"]
                        if item["role"] == "assistant")
        self.assertEqual(texto, "li a pasta")

    def test_sessoes_http(self):
        codigo, _, bruto = self.pedir("POST", "/api/sessoes", {"titulo": "teste"})
        self.assertEqual(codigo, 200)
        ident = json.loads(bruto)["id"]
        codigo, _, bruto = self.pedir("GET", "/api/sessoes")
        self.assertEqual(codigo, 200)
        self.assertTrue(any(s["id"] == ident for s in json.loads(bruto)["sessoes"]))
        codigo, _, bruto = self.pedir("GET", "/api/sessao?id=" + ident)
        self.assertEqual(codigo, 200)
        self.assertEqual(json.loads(bruto)["meta"]["id"], ident)
        codigo, _, bruto = self.pedir("POST", "/api/sessao/apagar", {"id": ident})
        self.assertEqual(codigo, 200)

    def test_chat_sem_mensagem_da_400(self):
        codigo, _, bruto = self.pedir("POST", "/api/chat", {"mensagem": ""})
        self.assertEqual(codigo, 400)
        self.assertEqual(json.loads(bruto)["erro"], "mensagem vazia")


class TestRaciocinio(BaseF3):
    """O raciocínio aparece na tela, fica salvo e não vaza para a API."""

    def test_para_api_tira_o_que_e_so_da_tela(self):
        mensagens = [{"role": "assistant", "content": "oi", "raciocinio": "pensei"}]
        self.assertEqual(agente._para_api(mensagens), [{"role": "assistant", "content": "oi"}])

    def test_evento_de_raciocinio_chega_na_interface(self):
        sessao = sessoes.criar(caminhos.dados())
        eventos = []
        agente.responder(caminhos.dados(), sessao["id"], "liste www", eventos.append)
        pensado = "".join(e["texto"] for e in eventos if e["tipo"] == "raciocinio")
        self.assertEqual(pensado, "vou olhar a pasta e resumir.")

    def test_raciocinio_fica_salvo_na_sessao(self):
        sessao = sessoes.criar(caminhos.dados())
        agente.responder(caminhos.dados(), sessao["id"], "liste www", lambda evento: None)
        guardadas = sessoes.ler(caminhos.dados(), sessao["id"])["mensagens"]
        com_raciocinio = [m for m in guardadas if m.get("raciocinio")]
        self.assertEqual(len(com_raciocinio), 1)
        self.assertEqual(com_raciocinio[0]["raciocinio"], "vou olhar a pasta e resumir.")
        self.assertEqual(com_raciocinio[0]["role"], "assistant")

    def test_duracao_do_trecho_fica_salva(self):
        sessao = sessoes.criar(caminhos.dados())
        agente.responder(caminhos.dados(), sessao["id"], "liste www", lambda evento: None)
        guardadas = sessoes.ler(caminhos.dados(), sessao["id"])["mensagens"]
        falas = [m for m in guardadas if m["role"] == "assistant"]
        self.assertTrue(falas)
        self.assertIn("duracao", falas[-1])
        self.assertGreaterEqual(falas[-1]["duracao"], 0)

    def test_raciocinio_nao_vai_para_o_provedor(self):
        sessao = sessoes.criar(caminhos.dados())
        agente.responder(caminhos.dados(), sessao["id"], "liste www", lambda evento: None)
        self.assertTrue(ProvedorFalso.recebidas)
        for mensagem in ProvedorFalso.recebidas:
            self.assertNotIn("raciocinio", mensagem)


if __name__ == "__main__":
    unittest.main()
