"""Rotas do prompt geral: ler, gravar e restaurar, sem tocar em dados reais."""

import tempfile
import unittest
from unittest import mock

from atenaspy.nucleo import prompts
from atenaspy.rotas import prompt as rota_prompt


class TestRotaPrompt(unittest.TestCase):

    def setUp(self):
        self.pasta = tempfile.mkdtemp(prefix="atenas-prompt-rota-")
        prompts.esquecer()
        self.patch = mock.patch.object(rota_prompt.caminhos, "dados",
                                       return_value=self.pasta)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def test_ler_traz_os_dois_textos_com_padrao(self):
        dados = rota_prompt.ler({})
        self.assertEqual([item["nome"] for item in dados["prompts"]],
                         ["sistema", "economia"])
        self.assertTrue(all(item["texto"] and item["padrao"]
                            for item in dados["prompts"]))

    def test_salvar_grava_e_ler_mostra(self):
        rota_prompt.salvar({}, {"nome": "sistema", "texto": "texto da tela"})
        dados = rota_prompt.ler({})
        atual = [i for i in dados["prompts"] if i["nome"] == "sistema"][0]
        self.assertEqual(atual["texto"], "texto da tela")

    def test_restaurar_volta_ao_padrao(self):
        rota_prompt.salvar({}, {"nome": "sistema", "texto": "texto da tela"})
        rota_prompt.salvar({}, {"nome": "sistema", "restaurar": True})
        dados = rota_prompt.ler({})
        atual = [i for i in dados["prompts"] if i["nome"] == "sistema"][0]
        self.assertEqual(atual["texto"], prompts.padrao("sistema"))

    def test_nome_desconhecido_vira_erro(self):
        with self.assertRaises(ValueError):
            rota_prompt.salvar({}, {"nome": "inventado", "texto": "x"})


if __name__ == "__main__":
    unittest.main()
