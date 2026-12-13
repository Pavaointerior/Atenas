"""Regressões do card de recursos do aparelho.

O card mostra memória e armazenamento em barras vivas, e a barra da CPU fica
inativa (cinza, sem cálculo) enquanto não houver fonte real de uso — o Android
nega /proc/stat ao app. Estes testes prendem as três pontas: a rota existe, a
leitura devolve porcentagem válida (mesmo sem /proc) e a tela tem a barra que
o JS atualiza.
"""

import pathlib
import unittest

from atenaspy.rotas import estatico, sistema

WWW = pathlib.Path(__file__).resolve().parents[1] / "www"


class TestRecursos(unittest.TestCase):
    def test_rota_registrada(self):
        self.assertIs(estatico.Handler.ROTAS_GET["/api/recursos"], sistema.recursos)

    def test_leitura_do_aparelho(self):
        dados = sistema.recursos({})
        for chave in ("memoria_pct", "disco_pct"):
            valor = dados[chave]
            self.assertTrue(valor is None or 0 <= valor <= 100,
                            f"{chave} fora de 0-100: {valor!r}")
        self.assertGreater(dados["disco_total_mb"], 0)
        self.assertGreater(dados["memoria_total_mb"], 0)

    def test_cpu_fora_do_calculo(self):
        # Enquanto não houver fonte real, não se mede nem se devolve CPU.
        dados = sistema.recursos({})
        self.assertNotIn("cpu_pct", dados)
        self.assertFalse([nome for nome in dir(sistema) if nome.startswith("_uso_cpu")])

    def test_tela_tem_o_card_e_a_barra(self):
        html = (WWW / "index.html").read_text(encoding="utf-8")
        js = (WWW / "js" / "inicio.js").read_text(encoding="utf-8")
        css = (WWW / "css" / "base.css").read_text(encoding="utf-8")
        self.assertIn('id="recursos" class="medidores"', html)
        self.assertIn("/api/recursos", js)
        for classe in ("medidor", "medidor-barra", "medidor-cheio", "medidor-pct"):
            self.assertIn("." + classe, css)
            self.assertIn(classe, js)
        for chave in ("memoria", "disco"):
            self.assertIn(chave, js)

    def test_barra_da_cpu_inativa(self):
        js = (WWW / "js" / "inicio.js").read_text(encoding="utf-8")
        css = (WWW / "css" / "base.css").read_text(encoding="utf-8")
        self.assertIn('{ chave: "cpu", nome: "CPU", inativo: true }', js)
        self.assertIn(".medidor-inativo .medidor-barra", css)
        self.assertIn(".medidor-inativo .medidor-cheio", css)


if __name__ == "__main__":
    unittest.main()
