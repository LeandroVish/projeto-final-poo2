from datetime import date

import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.fechamento import Fechamento
from financeiro.dominio.lancamento import Lancamento


class TestFechamento:

    def setup_method(self) -> None:
        self.salario = Categoria("Salário")
        self.moradia = Categoria("Moradia")
        self.alimentacao = Categoria("Alimentação")
        self.credito_salario = Lancamento(
            "Salário", 5000, date(2026, 3, 5), self.salario
        )
        self.credito_freelance = Lancamento(
            "Freelance", 800, date(2026, 3, 20), self.salario
        )
        self.debito_aluguel = Lancamento(
            "Aluguel", -1500, date(2026, 3, 8), self.moradia
        )
        self.debito_mercado = Lancamento(
            "Mercado", -500, date(2026, 3, 12), self.alimentacao
        )

    def test_periodo_com_creditos_e_debitos(self) -> None:
        fechamento = Fechamento(
            [
                self.credito_salario,
                self.debito_aluguel,
                self.debito_mercado,
                self.credito_freelance,
            ],
            3,
            2026,
        )
        assert fechamento.quantidade() == 4
        assert fechamento.total_creditos() == 5800
        assert fechamento.total_debitos() == 2000
        assert fechamento.saldo() == 3800

    def test_somente_creditos(self) -> None:
        fechamento = Fechamento(
            [self.credito_salario, self.credito_freelance],
            3,
            2026,
        )
        assert fechamento.quantidade() == 2
        assert fechamento.total_creditos() == 5800
        assert fechamento.total_debitos() == 0
        assert fechamento.saldo() == 5800

    def test_somente_debitos(self) -> None:
        fechamento = Fechamento(
            [self.debito_aluguel, self.debito_mercado],
            3,
            2026,
        )
        assert fechamento.quantidade() == 2
        assert fechamento.total_creditos() == 0
        assert fechamento.total_debitos() == 2000
        assert fechamento.saldo() == -2000

    def test_periodo_vazio(self) -> None:
        fechamento = Fechamento([], 3, 2026)
        assert fechamento.quantidade() == 0
        assert fechamento.total_creditos() == 0
        assert fechamento.total_debitos() == 0
        assert fechamento.saldo() == 0

    def test_copia_defensiva_da_colecao_original(self) -> None:
        originais = [self.credito_salario]
        fechamento = Fechamento(originais, 3, 2026)
        originais.append(self.debito_aluguel)
        assert fechamento.quantidade() == 1
        assert fechamento.saldo() == 5000

    def test_colecao_exposta_nao_altera_o_interno(self) -> None:
        fechamento = Fechamento([self.credito_salario], 3, 2026)
        with pytest.raises(AttributeError):
            fechamento.lancamentos.append(self.debito_aluguel)  # type: ignore[attr-defined]
        assert fechamento.quantidade() == 1

    def test_rejeita_lancamento_fora_do_periodo(self) -> None:
        abril = Lancamento("Salário", 5000, date(2026, 4, 5), self.salario)
        with pytest.raises(ValueError):
            Fechamento([abril], 3, 2026)

    def test_mes_invalido(self) -> None:
        with pytest.raises(ValueError):
            Fechamento([], 0, 2026)
        with pytest.raises(ValueError):
            Fechamento([], 13, 2026)
