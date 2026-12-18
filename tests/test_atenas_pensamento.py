"""O botão Raciocínio das Configurações chega na requisição ao provedor."""

import unittest

from atenaspy.nucleo import stream


def corpo(**cartao):
    provedor = {"url": "https://api.exemplo.com/v1"}
    provedor.update(cartao)
    return stream._corpo({"provedor": provedor, "modelo": "m"},
                         [{"role": "user", "content": "oi"}], None)


class TestPensamentoNaRequisicao(unittest.TestCase):
    def test_deepseek_liga_e_desliga_de_verdade(self):
        self.assertEqual(corpo(formato_pensamento="deepseek", pensamento=True)["thinking"], {"type": "enabled"})
        self.assertEqual(corpo(formato_pensamento="deepseek", pensamento=False)["thinking"], {"type": "disabled"})

    def test_openrouter_liga_e_desliga_de_verdade(self):
        self.assertEqual(corpo(formato_pensamento="openrouter", pensamento=True)["reasoning"], {"enabled": True})
        self.assertEqual(corpo(formato_pensamento="openrouter", pensamento=False)["reasoning"], {"enabled": False})

    def test_sem_formato_nao_envia_campo_de_raciocinio(self):
        for ligado in (True, False):
            dados = corpo(formato_pensamento="nenhum", pensamento=ligado)
            self.assertNotIn("thinking", dados)
            self.assertNotIn("reasoning", dados)

    def test_cartao_sem_o_campo_conta_como_ligado(self):
        self.assertEqual(corpo(formato_pensamento="deepseek")["thinking"], {"type": "enabled"})


if __name__ == "__main__":
    unittest.main()
