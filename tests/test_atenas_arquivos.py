"""Testes do esqueleto: caminhos, edição de arquivos e as rotas HTTP."""

import http.client
import json
import os
import tempfile
import threading
import unittest

from atenaspy.nucleo import caminhos
from atenaspy.rotas import arquivos, estatico

TOKEN = "token-de-teste"


class BaseComRaiz(unittest.TestCase):
    """Troca a raiz do app por uma pasta temporária durante cada teste."""

    def setUp(self):
        self.antiga = caminhos.RAIZ
        self.tmp = tempfile.mkdtemp(prefix="atenas-teste-")
        caminhos.RAIZ = self.tmp
        self.www = os.path.join(self.tmp, "www")
        os.makedirs(self.www)
        with open(os.path.join(self.www, "index.html"), "w", encoding="utf-8") as f:
            f.write("<h1>Atenas</h1>")

    def tearDown(self):
        caminhos.RAIZ = self.antiga
        for raiz, pastas, nomes in os.walk(self.tmp, topdown=False):
            for nome in nomes:
                os.remove(os.path.join(raiz, nome))
            for nome in pastas:
                os.rmdir(os.path.join(raiz, nome))
        os.rmdir(self.tmp)


class TestCaminhos(BaseComRaiz):
    def test_aceita_caminho_dentro_da_raiz(self):
        alvo = caminhos.resolver("www/index.html")
        self.assertEqual(alvo, os.path.realpath(os.path.join(self.tmp, "www", "index.html")))

    def test_recusa_saida_por_dotdot(self):
        with self.assertRaises(caminhos.CaminhoInvalido):
            caminhos.resolver("../fora.txt")

    def test_recusa_absoluto(self):
        with self.assertRaises(caminhos.CaminhoInvalido):
            caminhos.resolver("/etc/passwd")

    def test_recusa_token(self):
        with self.assertRaises(caminhos.CaminhoInvalido):
            caminhos.resolver("dados/token")

    def test_recusa_vazio(self):
        with self.assertRaises(caminhos.CaminhoInvalido):
            caminhos.resolver("   ")

    def test_relativo_usa_barra(self):
        self.assertEqual(caminhos.relativo(self.tmp), "")
        self.assertEqual(caminhos.relativo(os.path.join(self.tmp, "www")), "www")


class TestArquivos(BaseComRaiz):
    def test_lista_a_raiz(self):
        dados = arquivos.listar({})
        nomes = [item["nome"] for item in dados["itens"]]
        self.assertIn("www", nomes)

    def test_lista_pasta(self):
        dados = arquivos.listar({"dir": ["www"]})
        self.assertEqual(dados["dir"], "www")
        self.assertEqual(dados["itens"][0]["nome"], "index.html")

    def test_le_arquivo(self):
        dados = arquivos.ler({"caminho": ["www/index.html"]})
        self.assertIn("Atenas", dados["conteudo"])

    def test_grava_e_le_de_volta(self):
        arquivos.gravar({}, {"caminho": "www/novo.txt", "conteudo": "olá"})
        with open(os.path.join(self.www, "novo.txt"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "olá")
        self.assertEqual(arquivos.ler({"caminho": ["www/novo.txt"]})["conteudo"], "olá")

    def test_grava_cria_pasta(self):
        arquivos.gravar({}, {"caminho": "www/sub/a.txt", "conteudo": "x"})
        self.assertTrue(os.path.isfile(os.path.join(self.www, "sub", "a.txt")))

    def test_grava_recusa_conteudo_nao_texto(self):
        # Tipo errado é TypeError (não ValueError): o valor nem chega a ser
        # validado como texto.
        with self.assertRaises(TypeError):
            arquivos.gravar({}, {"caminho": "www/a.txt", "conteudo": 123})

    def test_ler_recusa_binario(self):
        caminho = os.path.join(self.www, "bin.dat")
        with open(caminho, "wb") as f:
            f.write(b"\xff\xfe\x00")
        with self.assertRaises(ValueError):
            arquivos.ler({"caminho": ["www/bin.dat"]})


class TestServidor(BaseComRaiz):
    def setUp(self):
        super().setUp()
        self.servidor = estatico.criar_servidor("127.0.0.1", 0, self.www, TOKEN)
        self.porta = self.servidor.server_address[1]
        self.thread = threading.Thread(target=self.servidor.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.servidor.shutdown()
        self.servidor.server_close()
        super().tearDown()

    def pedir(self, metodo, caminho, corpo=None, token=None):
        conexao = http.client.HTTPConnection("127.0.0.1", self.porta, timeout=5)
        cabecalhos = {}
        if token:
            cabecalhos["X-Atenas-Token"] = token
        dados = None
        if corpo is not None:
            dados = json.dumps(corpo).encode("utf-8")
            cabecalhos["Content-Type"] = "application/json"
        conexao.request(metodo, caminho, body=dados, headers=cabecalhos)
        resposta = conexao.getresponse()
        bruto = resposta.read()
        conexao.close()
        return resposta.status, bruto

    def test_sem_token_da_403(self):
        codigo, _ = self.pedir("GET", "/api/arquivos")
        self.assertEqual(codigo, 403)

    def test_token_errado_da_403(self):
        codigo, _ = self.pedir("GET", "/api/arquivos", token="errado")
        self.assertEqual(codigo, 403)

    def test_ping(self):
        codigo, bruto = self.pedir("GET", "/api/ping", token=TOKEN)
        self.assertEqual(codigo, 200)
        self.assertTrue(json.loads(bruto)["ok"])

    def test_lista_arquivos(self):
        codigo, bruto = self.pedir("GET", "/api/arquivos?dir=www", token=TOKEN)
        self.assertEqual(codigo, 200)
        self.assertEqual(json.loads(bruto)["itens"][0]["nome"], "index.html")

    def test_grava_por_post(self):
        codigo, _ = self.pedir("POST", "/api/arquivo",
                               {"caminho": "www/x.txt", "conteudo": "abc"}, token=TOKEN)
        self.assertEqual(codigo, 200)
        with open(os.path.join(self.www, "x.txt"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "abc")

    def test_post_sem_token_da_403(self):
        codigo, _ = self.pedir("POST", "/api/arquivo", {"caminho": "www/y.txt", "conteudo": "x"})
        self.assertEqual(codigo, 403)

    def test_caminho_proibido_da_400(self):
        codigo, _ = self.pedir("GET", "/api/arquivo?caminho=dados/token", token=TOKEN)
        self.assertEqual(codigo, 400)

    def test_serve_index(self):
        codigo, bruto = self.pedir("GET", "/?t=" + TOKEN)
        self.assertEqual(codigo, 200)
        self.assertIn(b"Atenas", bruto)


if __name__ == "__main__":
    unittest.main()
