"""Regressões da tela de configurações e da folha de estilo.

Dois defeitos que estes testes impedem de voltar:

1. As abas aparecendo juntas. O CSS define `display` nas seções; quando isso
   acontece, o `hidden` do HTML perde para o autor e provedores e agentes
   ficam empilhados na mesma tela.
2. A lista de cadastrados fora do lugar: ela fica à esquerda do formulário,
   cada coluna com rolagem própria e nenhuma rolagem lateral.
"""

import pathlib
import unittest

WWW = pathlib.Path(__file__).resolve().parents[1] / "www"


class TestTelaConfig(unittest.TestCase):
    def setUp(self):
        self.html = (WWW / "config.html").read_text(encoding="utf-8")
        self.css = (WWW / "css" / "base.css").read_text(encoding="utf-8")

    def test_as_abas_nao_aparecem_juntas(self):
        # Agentes saiu de config.html e virou tela própria (agentes.html);
        # config.html guarda só provedores, sem o painel de agentes escondido.
        self.assertIn(".cfg-corpo[hidden]", self.css)
        self.assertIn('id="painel-provedores" class="cfg-corpo"', self.html)
        self.assertNotIn('id="painel-agentes"', self.html)
        self.assertIn('class="cfg-corpo"', (WWW / "agentes.html").read_text(encoding="utf-8"))

    def test_o_que_o_js_esconde_esta_coberto_pelo_css(self):
        for regra in (".cfg-campos[hidden]", ".cfg-lin[hidden]", ".cfg-teste[hidden]"):
            self.assertIn(regra, self.css)

    def test_lista_fica_a_esquerda_do_formulario(self):
        # Provedores em config.html, agentes na tela própria (agentes.html).
        paineis = (
            ("painel-provedores", self.html),
            ("painel-agentes", (WWW / "agentes.html").read_text(encoding="utf-8")),
        )
        for aba, html in paineis:
            trecho = html.split(f'id="{aba}"', 1)[1]
            self.assertLess(trecho.index("cfg-lista"), trecho.index("cfg-form"),
                            f"em {aba} a lista precisa vir antes do formulário")

    def test_duas_colunas_com_rolagem_propria(self):
        self.assertRegex(self.css, r"\.cfg-corpo\s*\{[^}]*display:\s*flex")
        self.assertRegex(self.css, r"\.cfg-lista\s*\{[^}]*overflow-y:\s*auto")
        self.assertRegex(self.css, r"\.cfg-form\s*\{[^}]*overflow-y:\s*auto")
        self.assertRegex(self.css, r"\.cfg-form\s*\{[^}]*overflow-x:\s*hidden")

    def test_formulario_em_duas_colunas(self):
        # Campos longos à esquerda, curtos à direita: é o que faz o conteúdo
        # caber na tela do tablet em vez de virar uma coluna comprida.
        # auto-fit: só empilha se não couber, nunca por breakpoint de largura.
        self.assertRegex(self.css, r"\.cfg-duas\s*\{[^}]*grid-template-columns:\s*repeat\(auto-fit")
        self.assertNotIn("max-width: 820px", self.css)
        self.assertNotRegex(self.css, r"\.cfg-duas\s*\{[^}]*grid-template-columns:\s*1fr")
        self.assertEqual(self.html.count('class="cfg-pilha"'),
                         self.html.count('class="cfg-duas"') * 2)
        # a grade antiga empilhava os numéricos embaixo e foi o que gerou a rolagem
        self.assertNotIn("cfg-grade", self.html)
        self.assertNotIn("cfg-grade", self.css)

    def test_sem_camada_inline_no_html(self):
        self.assertNotIn("style=", self.html)

    def test_folha_sem_excecao_de_forca(self):
        self.assertNotIn("!important", self.css)


if __name__ == "__main__":
    unittest.main()