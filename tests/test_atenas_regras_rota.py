"""Rotas de regras: catálogo, CRUD e vínculo, sem HTTP e sem tocar em dados reais."""

import json
import os
import tempfile
import unittest
from unittest import mock

from atenaspy.nucleo import agentes
from atenaspy.rotas import regras as rotas_regras


class TestRotasRegras(unittest.TestCase):

    def setUp(self):
        self.pasta = tempfile.mkdtemp(prefix="atenas-rota-")
        self.patch = mock.patch.object(rotas_regras.caminhos, "dados",
                                       return_value=self.pasta)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        os.makedirs(os.path.join(self.pasta, "agentes", "x"))
        with open(os.path.join(self.pasta, "agentes", "x", "agente.json"),
                  "w", encoding="utf-8") as arquivo:
            json.dump({"nome": "X", "modelo": "m", "modo": "total"}, arquivo)

    def test_catalogo_traz_tipos_regras_e_agentes(self):
        dados = rotas_regras.catalogo({})
        self.assertTrue(dados["tipos"])
        self.assertEqual(dados["regras"], [])
        self.assertEqual([agente["id"] for agente in dados["agentes"]], ["x"])

    def test_salvar_listar_apagar(self):
        dados = rotas_regras.salvar({}, {"tipo": "limite_passos", "nome": "cinco passos",
                                        "params": {"passos": 5}})
        ident = dados["regra"]["id"]
        self.assertEqual(ident, "cinco-passos")
        self.assertEqual([r["id"] for r in rotas_regras.catalogo({})["regras"]],
                         ["cinco-passos"])
        rotas_regras.apagar({}, {"id": ident})
        self.assertEqual(rotas_regras.catalogo({})["regras"], [])

    def test_vincular_aceita_lista_e_texto(self):
        rotas_regras.salvar({}, {"tipo": "limite_chamadas", "nome": "curta",
                                 "params": {"chamadas": 5}})
        rotas_regras.vincular({}, {"regra": "curta", "agentes": ["x"], "ligado": True})
        self.assertEqual(agentes.obter(self.pasta, "x")["regras"], ["curta"])
        rotas_regras.vincular({}, {"regra": "curta", "agentes": "x", "ligado": False})
        self.assertEqual(agentes.obter(self.pasta, "x")["regras"], [])

    def test_tipo_invalido_vira_erro_da_rota(self):
        with self.assertRaises(ValueError):
            rotas_regras.salvar({}, {"tipo": "inventado"})


if __name__ == "__main__":
    unittest.main()
