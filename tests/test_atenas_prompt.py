"""Prompt geral editável: semeadura, edição e parâmetros por agente.

O comportamento padrão (sem arquivos em `dados/prompts`) tem de ser o mesmo de
antes: sistema, economia com 7 passos e 40 chamadas, identidade, modo e
projetos — nesta ordem.
"""

import os
import tempfile
import unittest

from atenaspy import prompts_padrao
from atenaspy.nucleo import agente, prompts


class TestPromptEmArquivo(unittest.TestCase):

    def setUp(self):
        self.pasta = tempfile.mkdtemp(prefix="atenas-prompt-")
        prompts.esquecer()

    def escrever(self, nome, conteudo):
        caminho = prompts.caminho(self.pasta, nome)
        with open(caminho, "w", encoding="utf-8") as arquivo:
            arquivo.write(conteudo)
        os.utime(caminho, (1, 1))
        return caminho

    def test_semeia_os_padroes(self):
        self.assertEqual(prompts.texto(self.pasta, "sistema"), prompts_padrao.SISTEMA)
        self.assertEqual(prompts.texto(self.pasta, "economia"), prompts_padrao.ECONOMIA)
        self.assertTrue(os.path.isfile(prompts.caminho(self.pasta, "sistema")))
        self.assertIn("sistema", prompts.listar(self.pasta))

    def test_nao_sobrescreve_o_que_o_usuario_escreveu(self):
        prompts.texto(self.pasta, "sistema")  # semeia
        self.escrever("sistema", "meu prompt")
        self.assertEqual(prompts.texto(self.pasta, "sistema"), "meu prompt")
        self.assertEqual(prompts.texto(self.pasta, "sistema"), "meu prompt")
        with open(prompts.caminho(self.pasta, "sistema"), encoding="utf-8") as arquivo:
            self.assertEqual(arquivo.read().strip(), "meu prompt")

    def test_arquivo_vazio_volta_ao_padrao(self):
        prompts.texto(self.pasta, "sistema")
        self.escrever("sistema", "\n")
        self.assertEqual(prompts.texto(self.pasta, "sistema"), prompts_padrao.SISTEMA)

    def test_edicao_vale_na_leitura_seguinte(self):
        self.assertEqual(prompts.texto(self.pasta, "sistema"), prompts_padrao.SISTEMA)
        self.escrever("sistema", "outro texto")
        self.assertEqual(prompts.texto(self.pasta, "sistema"), "outro texto")

    def test_substituir_nao_mexe_em_chaves_soltas(self):
        texto = prompts.substituir("{{passos}} passos e {json} e {{outro}}",
                                   {"passos": 9})
        self.assertEqual(texto, "9 passos e {json} e {{outro}}")

    def test_prompt_do_turno_mantem_ordem_e_parametros(self):
        registro = {"id": "x", "nome": "X", "identidade": "sou o X", "modelo": "m",
                    "modo": "medio", "projetos": ["Adm"]}
        texto = agente._sistema(self.pasta, registro, passos=9, chamadas=5)
        self.assertTrue(texto.startswith(prompts_padrao.SISTEMA))
        self.assertIn("máximo 9 passos de trabalho e 5 chamadas", texto)
        self.assertIn("sou o X", texto)
        self.assertIn("Modo: medio. Ferramentas: listar, ler, ver_imagem.", texto)
        self.assertIn("Adm", texto)
        self.assertLess(texto.index("sou o X"), texto.index("Modo: medio"))

    def test_padrao_de_hoje_e_sem_agente(self):
        texto = agente._sistema(self.pasta, None)
        self.assertIn("máximo 7 passos de trabalho e 40 chamadas", texto)
        self.assertNotIn("Sua identidade", texto)

    def test_agente_com_identidade_vazia_nao_quebra(self):
        registro = {"id": "x", "nome": "X", "identidade": "  ", "modelo": "m",
                    "modo": "minimo", "projetos": []}
        texto = agente._sistema(self.pasta, registro)
        self.assertNotIn("Sua identidade", texto)
        self.assertIn("Modo: minimo. Ferramentas: ler, ver_imagem.", texto)


if __name__ == "__main__":
    unittest.main()


class TestGravarPrompt(unittest.TestCase):

    def setUp(self):
        self.pasta = tempfile.mkdtemp(prefix="atenas-grava-")
        prompts.esquecer()

    def test_gravar_e_ler_de_volta(self):
        prompts.gravar(self.pasta, "sistema", "meu texto novo")
        self.assertEqual(prompts.texto(self.pasta, "sistema"), "meu texto novo")
        with open(prompts.caminho(self.pasta, "sistema"), encoding="utf-8") as arquivo:
            self.assertEqual(arquivo.read().strip(), "meu texto novo")

    def test_recusa_vazio_e_nome_desconhecido(self):
        with self.assertRaises(ValueError):
            prompts.gravar(self.pasta, "sistema", "   ")
        with self.assertRaises(ValueError):
            prompts.gravar(self.pasta, "outro", "texto")
        with self.assertRaises(ValueError):
            prompts.gravar(self.pasta, "sistema", "x" * (prompts.LIMITE_TEXTO + 1))

    def test_restaurar_volta_ao_padrao(self):
        prompts.gravar(self.pasta, "economia", "curto")
        prompts.gravar(self.pasta, "economia", prompts.padrao("economia"))
        self.assertEqual(prompts.texto(self.pasta, "economia"), prompts_padrao.ECONOMIA)
