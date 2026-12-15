"""Testes do F1: runtime, provedores, arquivos completos e rotas HTTP."""

import base64
import http.client
import json
import os
import tempfile
import threading
import unittest

from atenaspy.nucleo import caminhos, config, runtime
from atenaspy.rotas import arquivos, estatico

TOKEN = "token-de-teste"


class TestRuntime(unittest.TestCase):
    def test_shell(self):
        dados = runtime.executar_shell("echo oi")
        self.assertEqual(dados["codigo"], 0)
        self.assertIn("oi", dados["saida"])

    def test_shell_prazo(self):
        dados = runtime.executar_shell("sleep 5", prazo=1)
        self.assertTrue(dados["estourou"])
        self.assertEqual(dados["codigo"], 124)

    def test_python(self):
        self.assertEqual(runtime.executar_python("print(2+2)")["saida"].strip(), "4")

    def test_python_nao_herda_buffer_do_pai(self):
        print("ruido-do-pai", flush=True)
        self.assertEqual(runtime.executar_python("print('FILHO')")["saida"], "FILHO\n")

    def test_python_erro(self):
        dados = runtime.executar_python("raise ValueError('boom')")
        self.assertNotEqual(dados["codigo"], 0)
        self.assertIn("ValueError", dados["saida"])

    def test_python_prazo_duro(self):
        dados = runtime.executar_python("while True: pass", prazo=1)
        self.assertTrue(dados["estourou"])

    def test_python_vazio(self):
        with self.assertRaises(ValueError):
            runtime.executar_python("   ")


class BaseComRaiz(unittest.TestCase):
    def setUp(self):
        self.antiga = caminhos.RAIZ
        self.tmp = tempfile.mkdtemp(prefix="atenas-f1-")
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


class TestArquivosCompletos(BaseComRaiz):
    def test_backup_ao_gravar(self):
        arquivos.gravar({}, {"caminho": "www/a.txt", "conteudo": "v1"})
        arquivos.gravar({}, {"caminho": "www/a.txt", "conteudo": "v2"})
        copias = arquivos.backups({"caminho": ["www/a.txt"]})["copias"]
        self.assertEqual(len(copias), 1)

    def test_restaurar(self):
        arquivos.gravar({}, {"caminho": "www/a.txt", "conteudo": "v1"})
        arquivos.gravar({}, {"caminho": "www/a.txt", "conteudo": "v2"})
        copia = arquivos.backups({"caminho": ["www/a.txt"]})["copias"][-1]
        arquivos.restaurar({}, {"caminho": "www/a.txt", "copia": copia})
        self.assertEqual(arquivos.ler({"caminho": ["www/a.txt"]})["conteudo"], "v1")

    def test_pasta_renomear_apagar(self):
        arquivos.criar_pasta({}, {"caminho": "www/notas"})
        arquivos.gravar({}, {"caminho": "www/notas/x.txt", "conteudo": "x"})
        arquivos.renomear({}, {"de": "www/notas/x.txt", "para": "www/notas/y.txt"})
        self.assertFalse(os.path.exists(os.path.join(self.www, "notas", "x.txt")))
        arquivos.apagar({}, {"caminho": "www/notas", "recursivo": True})
        self.assertFalse(os.path.exists(os.path.join(self.www, "notas")))

    def test_renomear_recusa_destino_existente(self):
        arquivos.gravar({}, {"caminho": "www/a.txt", "conteudo": "a"})
        arquivos.gravar({}, {"caminho": "www/b.txt", "conteudo": "b"})
        with self.assertRaises(ValueError):
            arquivos.renomear({}, {"de": "www/a.txt", "para": "www/b.txt"})

    def test_apagar_pasta_exige_recursivo(self):
        arquivos.criar_pasta({}, {"caminho": "www/sub"})
        with self.assertRaises(ValueError):
            arquivos.apagar({}, {"caminho": "www/sub"})

    def test_nao_apaga_a_raiz(self):
        with self.assertRaises(ValueError):
            arquivos.apagar({}, {"caminho": "."})

    def test_baixar_devolve_bytes(self):
        codigo, corpo, tipo = arquivos.baixar({"caminho": ["www/index.html"]})
        self.assertEqual(codigo, 200)
        self.assertIn(b"Atenas", corpo)
        self.assertIn("text/html", tipo)

    def test_enviar_base64(self):
        dados = base64.b64encode(b"\x00\x01bin").decode()
        arquivos.enviar({}, {"caminho": "www/b.bin", "conteudo_base64": dados})
        with open(os.path.join(self.www, "b.bin"), "rb") as f:
            self.assertEqual(f.read(), b"\x00\x01bin")

    def test_enviar_base64_invalido(self):
        with self.assertRaises(ValueError):
            arquivos.enviar({}, {"caminho": "www/b.bin", "conteudo_base64": "não é base64!"})


class TestProvedores(BaseComRaiz):
    def test_cadastro_mascara_chave(self):
        pasta = caminhos.dados()
        dados = config.salvar_provedor(pasta, {
            "nome": "Minha API", "tipo": "openai", "url": "https://api.exemplo.com/v1",
            "modelos": "m1, m2", "chave": "sk-abcdefghijkl",
        })
        provedor = dados["provedores"][0]
        self.assertEqual(provedor["id"], "minha-api")
        self.assertTrue(provedor["tem_chave"])
        self.assertNotIn("abcdefghij", provedor["chave"])
        self.assertIn("sk-", provedor["chave"])
        self.assertEqual(provedor["modelos"], ["m1", "m2"])
        self.assertEqual(config.ler(pasta)["modelo"], "minha-api/m1")

    def test_nome_duplicado_ganha_sufixo(self):
        pasta = caminhos.dados()
        config.salvar_provedor(pasta, {"nome": "A", "url": "https://a/v1", "modelos": "m"})
        segundo = config.salvar_provedor(pasta, {"nome": "A", "url": "https://b/v1", "modelos": "m"})
        self.assertEqual(segundo["provedores"][1]["id"], "a-2")

    def test_renomear_move_o_modelo_em_uso(self):
        pasta = caminhos.dados()
        dados = config.salvar_provedor(pasta, {"nome": "Antigo", "url": "https://a/v1", "modelos": "m"})
        ident = dados["provedores"][0]["id"]
        config.salvar_provedor(pasta, {"id": ident, "nome": "Novo", "url": "https://a/v1", "modelos": "m"})
        self.assertEqual(config.ler(pasta)["modelo"], "novo/m")

    def test_url_invalida(self):
        with self.assertRaises(ValueError):
            config.salvar_provedor(caminhos.dados(), {"nome": "x", "url": "ftp://x", "modelos": "m"})

    def test_sem_nome(self):
        with self.assertRaises(ValueError):
            config.salvar_provedor(caminhos.dados(), {"url": "https://x/v1", "modelos": "m"})

    def test_sem_modelos(self):
        with self.assertRaises(ValueError):
            config.salvar_provedor(caminhos.dados(), {"nome": "x", "url": "https://x/v1"})

    def test_temperatura_e_stream(self):
        dados = config.salvar_provedor(caminhos.dados(), {
            "nome": "x", "url": "https://x/v1", "modelos": "m",
            "temperatura": "1,25", "stream": "0", "formato_pensamento": "openrouter",
        })
        provedor = dados["provedores"][0]
        self.assertEqual(provedor["temperatura"], 1.25)
        self.assertIs(provedor["stream"], False)
        self.assertEqual(provedor["formato_pensamento"], "openrouter")

    def test_remover_limpa_segredo(self):
        pasta = caminhos.dados()
        dados = config.salvar_provedor(pasta, {
            "nome": "A", "url": "https://a/v1", "modelos": "m", "chave": "sk-1234567890",
        })
        ident = dados["provedores"][0]["id"]
        config.remover_provedor(pasta, ident)
        self.assertEqual(config.chave(pasta, ident), "")
        self.assertEqual(config.publico(pasta)["provedores"], [])


class TestServidorF1(BaseComRaiz):
    def setUp(self):
        super().setUp()
        self.servidor = estatico.criar_servidor("127.0.0.1", 0, self.www, TOKEN)
        self.porta = self.servidor.server_address[1]
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()

    def tearDown(self):
        self.servidor.shutdown()
        self.servidor.server_close()
        super().tearDown()

    def pedir(self, metodo, caminho, corpo=None):
        conexao = http.client.HTTPConnection("127.0.0.1", self.porta, timeout=15)
        cabecalhos = {"X-Atenas-Token": TOKEN}
        dados = None
        if corpo is not None:
            dados = json.dumps(corpo).encode()
            cabecalhos["Content-Type"] = "application/json"
        conexao.request(metodo, caminho, body=dados, headers=cabecalhos)
        resposta = conexao.getresponse()
        bruto = resposta.read()
        conexao.close()
        return resposta.status, bruto

    def test_exec(self):
        codigo, bruto = self.pedir("POST", "/api/exec", {"cmd": "echo f1", "prazo": 5})
        self.assertEqual(codigo, 200)
        self.assertIn("f1", json.loads(bruto)["saida"])

    def test_python(self):
        codigo, bruto = self.pedir("POST", "/api/python", {"codigo": "print(6*7)"})
        self.assertEqual(codigo, 200)
        self.assertEqual(json.loads(bruto)["saida"].strip(), "42")

    def test_python_erro_vira_codigo(self):
        codigo, bruto = self.pedir("POST", "/api/python", {"codigo": "1/0"})
        dados = json.loads(bruto)
        self.assertEqual(codigo, 200)
        self.assertNotEqual(dados["codigo"], 0)
        self.assertIn("ZeroDivisionError", dados["saida"])

    def test_sistema_nao_expoe_internos(self):
        codigo, bruto = self.pedir("GET", "/api/sistema")
        self.assertEqual(codigo, 200)
        dados = json.loads(bruto)
        for proibido in ("token", "raiz", "pid", "tls"):
            self.assertNotIn(proibido, dados)
        self.assertNotIn(TOKEN, bruto.decode())
        self.assertNotIn(self.tmp, bruto.decode())

    def test_provedor_roundtrip(self):
        codigo, bruto = self.pedir("POST", "/api/provedores", {
            "nome": "API", "tipo": "openai", "url": "https://api.exemplo.com/v1",
            "modelos": "m1,m2", "chave": "sk-abcdefghij",
        })
        self.assertEqual(codigo, 200)
        self.assertEqual(json.loads(bruto)["provedores"][0]["id"], "api")
        codigo, bruto = self.pedir("GET", "/api/provedores")
        dados = json.loads(bruto)
        self.assertEqual(dados["modelo"], "api/m1")
        self.assertEqual(dados["provedores"][0]["tem_chave"], True)
        self.assertEqual(dados["provedores"][0]["modelos"], ["m1", "m2"])

    def test_baixar_bytes(self):
        codigo, bruto = self.pedir("GET", "/api/baixar?caminho=www/index.html")
        self.assertEqual(codigo, 200)
        self.assertIn(b"Atenas", bruto)

    def test_reiniciar_fora_do_apk_da_400(self):
        codigo, bruto = self.pedir("POST", "/api/reiniciar", {})
        self.assertEqual(codigo, 400)
        self.assertIn("APK", json.loads(bruto)["erro"])

    def test_rota_desconhecida_405(self):
        codigo, _ = self.pedir("POST", "/api/inexistente", {})
        self.assertEqual(codigo, 405)

    def test_limpar_pyc(self):
        # .py presente: o bytecode pode sair (o Python recria)
        open(os.path.join(self.tmp, "mod.py"), "w").close()
        aberto = os.path.join(self.tmp, "mod.pyc")
        open(aberto, "wb").close()
        pasta = os.path.join(self.tmp, "__pycache__")
        os.makedirs(pasta, exist_ok=True)
        dentro = os.path.join(pasta, "mod.cpython-311.pyc")
        open(dentro, "wb").close()
        codigo, bruto = self.pedir("POST", "/api/limpar-pyc", {})
        self.assertEqual(codigo, 200)
        self.assertGreaterEqual(json.loads(bruto)["removidos"], 2)
        self.assertFalse(os.path.exists(aberto))
        self.assertFalse(os.path.exists(dentro))

    def test_limpar_pyc_sem_fonte_nao_apaga(self):
        # .pyc sem .py ao lado E o codigo: apagar quebra o boot do APK
        pasta = os.path.join(self.tmp, "orfaos", "__pycache__")
        os.makedirs(pasta, exist_ok=True)
        dentro = os.path.join(pasta, "so_bytecode.pyc")
        open(dentro, "wb").close()
        codigo, bruto = self.pedir("POST", "/api/limpar-pyc", {})
        self.assertEqual(codigo, 200)
        self.assertTrue(os.path.exists(dentro))


if __name__ == "__main__":
    unittest.main()
