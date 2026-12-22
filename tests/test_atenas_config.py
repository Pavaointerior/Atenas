"""Configurações: provedores, agentes, modos, projetos e TLS."""

import http.client
import json
import os
import shutil
import ssl
import tempfile
import threading
import unittest

from atenaspy.nucleo import caminhos, config, tls
from atenaspy.modulos import agentes
from atenaspy.rotas import estatico

TOKEN = "token-cfg"


class BaseCfg(unittest.TestCase):
    def setUp(self):
        self.antiga = caminhos.RAIZ
        self.tmp = tempfile.mkdtemp(prefix="atenas-cfg-")
        caminhos.RAIZ = self.tmp
        self.www = os.path.join(self.tmp, "www")
        os.makedirs(self.www)
        open(os.path.join(self.www, "index.html"), "w").close()
        os.makedirs(os.path.join(self.tmp, "workspace", "Projeto A"))
        config.salvar_provedor(caminhos.dados(), {
            "nome": "OpenAI", "tipo": "openai", "url": "https://api.exemplo.com/v1",
            "modelos": "m1,m2", "chave": "sk-abcdefghij",
        })

    def tearDown(self):
        caminhos.RAIZ = self.antiga
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestTLS(unittest.TestCase):
    def test_contexto_tem_raizes(self):
        contexto = tls.contexto()
        self.assertGreaterEqual(len(contexto.get_ca_certs() or []), 1)

    def test_ca_android_concatena_pem(self):
        if not os.path.isdir(tls.CACERTS_ANDROID):
            self.skipTest("sem /system/etc/security/cacerts")
        pasta = tempfile.mkdtemp()
        caminho = tls.ca_android(pasta)
        self.assertTrue(caminho and os.path.getsize(caminho) > 1000)
        contexto = ssl.create_default_context(cafile=caminho)
        self.assertGreater(len(contexto.get_ca_certs() or []), 100)

    def test_capath_android_nao_basta(self):
        # Documenta o motivo do cafile: capath devolve contexto sem raizes.
        if not os.path.isdir(tls.CACERTS_ANDROID):
            self.skipTest("sem cacerts")
        contexto = ssl.create_default_context(capath=tls.CACERTS_ANDROID)
        self.assertEqual(tls._raizes(contexto), 0)

    def test_diagnostico_tem_raizes(self):
        dados = tls.diagnostico()
        self.assertGreaterEqual(dados.get("raizes", 0), 1)


class TestRotasCfg(BaseCfg):
    def setUp(self):
        super().setUp()
        self.servidor = estatico.criar_servidor("127.0.0.1", 0, self.www, TOKEN)
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()

    def tearDown(self):
        self.servidor.shutdown()
        self.servidor.server_close()
        super().tearDown()

    def pedir(self, metodo, caminho, corpo=None):
        conexao = http.client.HTTPConnection(
            "127.0.0.1", self.servidor.server_address[1], timeout=15)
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

    def test_listar_provedores(self):
        codigo, bruto = self.pedir("GET", "/api/provedores")
        self.assertEqual(codigo, 200)
        self.assertEqual(json.loads(bruto)["provedores"][0]["id"], "openai")

    def test_salvar_sem_modelos_da_400(self):
        codigo, bruto = self.pedir("POST", "/api/provedores", {"nome": "x", "url": "https://x/v1"})
        self.assertEqual(codigo, 400)
        self.assertIn("modelo", json.loads(bruto)["erro"])

    def test_usar_modelo_invalido_da_400(self):
        codigo, _ = self.pedir("POST", "/api/provedores/usar", {"modelo": "openai/zzz"})
        self.assertEqual(codigo, 400)

    def test_agentes_crud(self):
        codigo, bruto = self.pedir("POST", "/api/agentes/salvar", {
            "nome": "A1", "modelo": "openai/m1", "modo": "medio", "identidade": "oi",
        })
        self.assertEqual(codigo, 200)
        ident = json.loads(bruto)["agente"]["id"]
        codigo, bruto = self.pedir("GET", "/api/agentes")
        self.assertEqual(json.loads(bruto)["agentes"][0]["id"], ident)
        codigo, _ = self.pedir("POST", "/api/agentes/apagar", {"id": ident})
        self.assertEqual(codigo, 200)
        self.assertEqual(json.loads(self.pedir("GET", "/api/agentes")[1])["agentes"], [])

    def test_projetos(self):
        codigo, bruto = self.pedir("GET", "/api/ws/projetos")
        self.assertEqual(codigo, 200)
        projetos_listados = json.loads(bruto)["projetos"]
        self.assertIn("raiz", projetos_listados)
        self.assertIn("Projeto A", projetos_listados)

    def test_descobrir_sem_id_da_400(self):
        codigo, _ = self.pedir("POST", "/api/provedores/descobrir", {})
        self.assertEqual(codigo, 400)


if __name__ == "__main__":
    unittest.main()


class TestRaizDoApp(BaseCfg):
    def test_raiz_aparece_nos_projetos(self):
        from atenaspy.nucleo import projetos
        self.assertIn("raiz", projetos.listar())


    def test_limpa_atalhos_antigos_so_com_links(self):
        from atenaspy.nucleo import projetos
        pasta = os.path.join(self.tmp, "workspace", "Atenas")
        os.makedirs(pasta)
        os.symlink(os.path.join(self.tmp, "www"), os.path.join(pasta, "www"))
        self.assertTrue(projetos.limpar_atalhos_antigos())
        self.assertFalse(os.path.exists(pasta))

    def test_nao_apaga_pasta_real_chamada_atena(self):
        from atenaspy.nucleo import projetos
        pasta = os.path.join(self.tmp, "workspace", "Atenas")
        os.makedirs(pasta)
        open(os.path.join(pasta, "nota.txt"), "w").close()
        self.assertFalse(projetos.limpar_atalhos_antigos())
        self.assertTrue(os.path.isdir(pasta))


class TestListagemCompleta(BaseCfg):
    def test_mostra_pastas_que_antes_eram_escondidas(self):
        from atenaspy.rotas import arquivos
        os.makedirs(os.path.join(self.tmp, "tools"), exist_ok=True)
        open(os.path.join(self.tmp, "tools", "x.py"), "w").close()
        os.makedirs(os.path.join(self.tmp, "tests"), exist_ok=True)
        open(os.path.join(self.tmp, "tests", "test_x.py"), "w").close()
        os.makedirs(os.path.join(self.tmp, ".github", "workflows"), exist_ok=True)
        open(os.path.join(self.tmp, ".github", "workflows", "a.yml"), "w").close()
        os.makedirs(os.path.join(self.tmp, "__pycache__"), exist_ok=True)
        nomes = [item["nome"] for item in arquivos.listar({})["itens"]]
        for esperado in ("tools", ".github", "__pycache__", "www", "tests"):
            self.assertIn(esperado, nomes)

    def test_mostra_pyc(self):
        from atenaspy.rotas import arquivos
        open(os.path.join(self.tmp, "antigo.pyc"), "w").close()
        nomes = [item["nome"] for item in arquivos.listar({})["itens"]]
        self.assertIn("antigo.pyc", nomes)

    def test_token_continua_protegido(self):
        from atenaspy.nucleo import caminhos as c
        os.makedirs(os.path.join(self.tmp, "dados"), exist_ok=True)
        open(os.path.join(self.tmp, "dados", "token"), "w").close()
        with self.assertRaises(c.CaminhoInvalido):
            c.resolver("dados/token")


class TestValidacaoPy(BaseCfg):
    def test_recusa_py_com_erro_de_sintaxe(self):
        from atenaspy.rotas import arquivos
        arquivos.gravar({}, {"caminho": "atenaspy/x.py", "conteudo": "valor = 1\n"})
        with self.assertRaises(ValueError):
            arquivos.gravar({}, {"caminho": "atenaspy/x.py", "conteudo": "def f(:\n"})
        self.assertEqual(arquivos.ler({"caminho": ["atenaspy/x.py"]})["conteudo"], "valor = 1\n")

    def test_aceita_py_valido(self):
        from atenaspy.rotas import arquivos
        dados = arquivos.gravar({}, {"caminho": "atenaspy/ok.py",
                                     "conteudo": "def f():\n    return 1\n"})
        self.assertTrue(dados["tamanho"] > 0)

    def test_recusa_py_invalido_no_envio(self):
        import base64

        from atenaspy.rotas import arquivos
        ruim = base64.b64encode(b"def f(:\n").decode()
        with self.assertRaises(ValueError):
            arquivos.enviar({}, {"caminho": "atenaspy/y.py", "conteudo_base64": ruim})

    def test_nao_py_nao_e_validado(self):
        from atenaspy.rotas import arquivos
        dados = arquivos.gravar({}, {"caminho": "www/a.txt", "conteudo": "def f(:\n"})
        self.assertEqual(dados["caminho"], "www/a.txt")


class TestComandosDoTerminal(BaseCfg):
    def test_reiniciar_fora_do_apk_explica(self):
        from atenaspy.rotas import terminal
        resposta = terminal.executar_shell_http({}, {"cmd": "reiniciar"})
        self.assertEqual(resposta["codigo"], 1)
        self.assertIn("APK", resposta["saida"])

    def test_limpar_pyc_pelo_terminal(self):
        from atenaspy.rotas import terminal
        resposta = terminal.executar_shell_http({}, {"cmd": "limpar-pyc"})
        self.assertEqual(resposta["codigo"], 0)
        self.assertIn(".pyc", resposta["saida"])

    def test_nome_antigo_nao_vai_para_o_shell(self):
        from atenaspy.rotas import terminal
        resposta = terminal.executar_shell_http({}, {"cmd": "reiniciar_servidor"})
        self.assertEqual(resposta["codigo"], 1)
        self.assertIn("comando removido", resposta["saida"])
        self.assertIn("reiniciar", resposta["saida"])
        self.assertNotIn("not found", resposta["saida"])
        self.assertNotIn("inaccessible", resposta["saida"])
