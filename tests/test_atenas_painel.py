"""Testes do painel esquerdo: dono da sessão, projetos do workspace e as rotas."""

import http.client
import json
import os
import pathlib
import tempfile
import threading
import unittest

from atenaspy.nucleo import caminhos, config, projetos, sessoes
from atenaspy.modulos import agentes
from atenaspy.rotas import estatico

TOKEN = "token-painel"


class BasePainel(unittest.TestCase):
    def setUp(self):
        self.antiga = caminhos.RAIZ
        self.tmp = tempfile.mkdtemp(prefix="atenas-painel-")
        caminhos.RAIZ = self.tmp
        caminhos.garantir()
        os.makedirs(os.path.join(self.tmp, "www"), exist_ok=True)
        with open(os.path.join(self.tmp, "www", "index.html"), "w", encoding="utf-8") as arquivo:
            arquivo.write("x")

    def tearDown(self):
        caminhos.RAIZ = self.antiga
        for raiz, pastas, nomes in os.walk(self.tmp, topdown=False):
            for nome in nomes:
                os.remove(os.path.join(raiz, nome))
            for nome in pastas:
                os.rmdir(os.path.join(raiz, nome))
        os.rmdir(self.tmp)


class TestDonoDaSessao(BasePainel):
    def test_nasce_sem_dono(self):
        sessao = sessoes.criar(caminhos.dados())
        self.assertEqual(sessao["agente"], "")
        self.assertEqual(sessao["projeto"], "")
        item = sessoes.listar(caminhos.dados())[0]
        self.assertIn("agente", item)
        self.assertIn("projeto", item)

    def test_criar_ja_com_dono(self):
        sessao = sessoes.criar(caminhos.dados(), "com dono", agente="vitor", projeto="Atenas")
        self.assertEqual(sessao["agente"], "vitor")
        self.assertEqual(sessao["projeto"], "Atenas")

    def test_definir_dono_e_desvincular(self):
        ident = sessoes.criar(caminhos.dados())["id"]
        sessoes.definir_dono(caminhos.dados(), ident, agente="vitor", projeto="Atenas")
        meta = sessoes.meta(caminhos.dados(), ident)
        self.assertEqual((meta["agente"], meta["projeto"]), ("vitor", "Atenas"))
        sessoes.definir_dono(caminhos.dados(), ident, agente="")
        meta = sessoes.meta(caminhos.dados(), ident)
        self.assertEqual(meta["agente"], "")
        self.assertEqual(meta["projeto"], "Atenas")

    def test_filtro_por_agente_e_projeto(self):
        raiz = caminhos.dados()
        sessoes.criar(raiz, agente="vitor", projeto="Atenas")
        sessoes.criar(raiz, agente="vitor", projeto="outro")
        sessoes.criar(raiz, agente="leitor")
        sessoes.criar(raiz)
        self.assertEqual(len(sessoes.listar(raiz)), 4)
        self.assertEqual(len(sessoes.listar(raiz, agente="vitor")), 2)
        self.assertEqual(len(sessoes.listar(raiz, agente="vitor", projeto="Atenas")), 1)
        self.assertEqual(len(sessoes.listar(raiz, agente="")), 1)
        self.assertEqual(len(sessoes.listar(raiz, projeto="Atenas")), 1)

    def test_dono_aparece_na_listagem_da_interface(self):
        raiz = caminhos.dados()
        sessoes.criar(raiz, "primeira", agente="vitor", projeto="Atenas")
        lista = sessoes.listar(raiz)
        self.assertEqual(lista[0]["projeto"], "Atenas")


class TestProjetos(BasePainel):
    def test_criar_listar_renomear_apagar(self):
        self.assertEqual(projetos.criar("Atenas"), {"projeto": "Atenas"})
        self.assertIn("Atenas", projetos.listar())
        self.assertTrue(os.path.isdir(os.path.join(self.tmp, "workspace", "Atenas")))
        self.assertEqual(projetos.renomear("Atenas", "Atenas 2")["projeto"], "Atenas 2")
        self.assertTrue(projetos.existe("Atenas 2"))
        self.assertEqual(projetos.apagar("Atenas 2"), {"apagado": "Atenas 2"})
        self.assertFalse(projetos.existe("Atenas 2"))

    def test_nomes_invalidos(self):
        for nome in ("", "  ", "../fora", "a/b", ".oculto", "x" * 200):
            with self.assertRaises(ValueError):
                projetos.criar(nome)

    def test_duplicado(self):
        projetos.criar("Atenas")
        with self.assertRaises(ValueError):
            projetos.criar("Atenas")
        projetos.criar("outro")
        with self.assertRaises(ValueError):
            projetos.renomear("outro", "Atenas")

    def test_raiz_e_o_proprio_app(self):
        with self.assertRaises(ValueError):
            projetos.criar("raiz")
        with self.assertRaises(ValueError):
            projetos.renomear("raiz", "outro")
        with self.assertRaises(ValueError):
            projetos.apagar("raiz")
        self.assertIn("raiz", projetos.listar())

    def test_projeto_que_nao_existe(self):
        with self.assertRaises(FileNotFoundError):
            projetos.apagar("nao-existe")
        with self.assertRaises(FileNotFoundError):
            projetos.renomear("nao-existe", "tanto-faz")


class TestRotasDoPainel(BasePainel):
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
        return resposta.status, json.loads(bruto or b"{}")

    def test_projetos_pelas_rotas(self):
        codigo, dados = self.pedir("POST", "/api/projetos/criar", {"nome": "Atenas"})
        self.assertEqual(codigo, 200)
        self.assertEqual(dados["projeto"], "Atenas")
        codigo, dados = self.pedir("GET", "/api/projetos")
        self.assertEqual(codigo, 200)
        self.assertIn("Atenas", dados["projetos"])
        codigo, dados = self.pedir("POST", "/api/projetos/renomear",
                                   {"nome": "Atenas", "para": "Atenas 2"})
        self.assertEqual(codigo, 200)
        self.assertEqual(dados["projeto"], "Atenas 2")
        codigo, dados = self.pedir("POST", "/api/projetos/apagar", {"nome": "Atenas 2"})
        self.assertEqual(codigo, 200)
        self.assertEqual(dados["apagado"], "Atenas 2")

    def test_projeto_com_nome_ruim_da_erro_na_rota(self):
        codigo, dados = self.pedir("POST", "/api/projetos/criar", {"nome": "../fora"})
        self.assertEqual(codigo, 400)
        self.assertIn("erro", dados)

    def test_sessao_com_dono_pelas_rotas(self):
        codigo, dados = self.pedir("POST", "/api/sessoes",
                                   {"titulo": "no projeto", "agente": "vitor", "projeto": "Atenas"})
        self.assertEqual(codigo, 200)
        ident = dados["id"]
        codigo, dados = self.pedir("GET", "/api/sessoes?agente=vitor&projeto=Atenas")
        self.assertEqual(codigo, 200)
        self.assertEqual([s["id"] for s in dados["sessoes"]], [ident])
        codigo, dados = self.pedir("GET", "/api/sessoes?agente=leitor")
        self.assertEqual(dados["sessoes"], [])

    def test_acao_dono_e_renomear(self):
        ident = sessoes.criar(caminhos.dados())["id"]
        codigo, dados = self.pedir("POST", "/api/sessao",
                                   {"id": ident, "acao": "dono", "agente": "leitor", "projeto": "Atenas"})
        self.assertEqual(codigo, 200)
        self.assertEqual((dados["agente"], dados["projeto"]), ("leitor", "Atenas"))
        codigo, dados = self.pedir("POST", "/api/sessao",
                                   {"id": ident, "acao": "renomear", "titulo": "novo nome"})
        self.assertEqual(codigo, 200)
        self.assertEqual(dados["titulo"], "novo nome")

    def test_renomear_e_apagar_projeto_leva_as_sessoes(self):
        raiz = caminhos.dados()
        projetos.criar("Atenas")
        sessoes.criar(raiz, agente="vitor", projeto="Atenas")
        codigo, dados = self.pedir("POST", "/api/projetos/renomear",
                                   {"nome": "Atenas", "para": "Atenas 2"})
        self.assertEqual(codigo, 200)
        self.assertEqual(len(dados["movidas"]), 1)
        self.assertEqual(len(sessoes.listar(raiz, projeto="Atenas 2")), 1)
        codigo, dados = self.pedir("POST", "/api/projetos/apagar", {"nome": "Atenas 2"})
        self.assertEqual(codigo, 200)
        self.assertEqual(len(sessoes.listar(raiz, projeto="")), 1)
        self.assertEqual(sessoes.listar(raiz)[0]["agente"], "vitor")

    def test_projeto_do_agente_pelas_rotas(self):
        projetos.criar("Atenas")
        config.salvar_provedor(caminhos.dados(),
                               {"nome": "Fake", "base_url": "http://127.0.0.1:1/v1",
                                "modelos": "fake-1", "chave": "sk-teste"})
        provedor = config.publico(caminhos.dados())["provedores"][0]
        # agentes.salvar(corpo) usa caminhos.* internamente (sem pasta_dados).
        agente = agentes.salvar({"nome": "vitor", "modo": "total",
                                 "modelo": provedor["id"] + "/fake-1"})
        codigo, dados = self.pedir("POST", "/api/agentes/vincular",
                                   {"id": agente["id"], "projeto": "Atenas"})
        self.assertEqual(codigo, 200)
        self.assertEqual(dados["projetos"], ["Atenas"])
        # vincular de novo não duplica
        codigo, dados = self.pedir("POST", "/api/agentes/vincular",
                                   {"id": agente["id"], "projeto": "Atenas"})
        self.assertEqual(dados["projetos"], ["Atenas"])
        codigo, dados = self.pedir("POST", "/api/agentes/vincular",
                                   {"id": agente["id"], "projeto": "nao-existe"})
        self.assertEqual(codigo, 400)
        codigo, dados = self.pedir("POST", "/api/agentes/desvincular",
                                   {"id": agente["id"], "projeto": "Atenas", "para": ""})
        self.assertEqual(codigo, 200)
        self.assertEqual(dados["projetos"], [])

    def test_acao_desconhecida_renomeia(self):
        ident = sessoes.criar(caminhos.dados())["id"]
        codigo, dados = self.pedir("POST", "/api/sessao",
                                   {"id": ident, "titulo": "pelo padrao"})
        self.assertEqual(codigo, 200)
        self.assertEqual(dados["titulo"], "pelo padrao")


class TestTelaDoPainel(unittest.TestCase):
    """A tela do chat precisa continuar ligada nos módulos certos, na ordem certa."""

    @classmethod
    def setUpClass(cls):
        cls.www = pathlib.Path(__file__).resolve().parents[1] / "www"
        cls.html = (cls.www / "chat.html").read_text(encoding="utf-8")

    def test_o_painel_esquerdo_tem_corpo_e_scripts(self):
        self.assertIn('id="painel-esquerda"', self.html)
        for script in ("js/paineis.js", "js/dialogo.js", "js/painel-esquerdo.js", "js/chat.js"):
            self.assertIn(script, self.html)
        self.assertLess(self.html.index("js/paineis.js"), self.html.index("js/painel-esquerdo.js"))
        self.assertLess(self.html.index("js/painel-esquerdo.js"), self.html.index("js/chat.js"))

    def test_as_folhas_da_tela_estao_ligadas(self):
        for folha in ("css/base.css", "css/paineis.css", "css/painel-esquerdo.css",
                      "css/chat.css", "css/dialogo.css"):
            self.assertIn(folha, self.html)

    def test_o_painel_escolhe_a_sessao_sem_selects_no_cabecalho(self):
        self.assertNotIn("<select", self.html)
        self.assertNotIn('id="sessoes"', self.html)

    def test_o_modulo_do_painel_nao_usa_prompt_nem_camadas(self):
        js = (self.www / "js" / "painel-esquerdo.js").read_text(encoding="utf-8")
        css = (self.www / "css" / "painel-esquerdo.css").read_text(encoding="utf-8")
        self.assertNotIn("prompt(", js)
        self.assertNotIn("confirm(", js)
        self.assertNotIn("dialogo.js", js)
        for proibido in ("@layer", "@container", "!important"):
            self.assertNotIn(proibido, css)
        self.assertIn("AtenasDialogo", js)

    def test_o_painel_le_as_rotas_do_atenas(self):
        js = (self.www / "js" / "painel-esquerdo.js").read_text(encoding="utf-8")
        for rota in ("/api/agentes", "/api/sessoes", "/api/projetos/criar",
                     "/api/projetos/renomear", "/api/projetos/apagar", "/api/sessao"):
            self.assertIn(rota, js)

    def test_o_chat_fala_com_o_painel_por_evento(self):
        js = (self.www / "js" / "chat.js").read_text(encoding="utf-8")
        self.assertIn("atenas:abrir-sessao", js)
        self.assertIn("atenas:painel-recarregar", js)
        self.assertIn("definirAtiva", js)


if __name__ == "__main__":
    unittest.main()
