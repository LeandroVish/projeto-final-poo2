from datetime import date

import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conciliacao import Conciliacao
from financeiro.dominio.lancamento import Lancamento


class TestConciliacao:

    def setup_method(self) -> None:
        self.salario = Categoria("Salário")
        self.moradia = Categoria("Moradia")
        self.credito_5000 = Lancamento(
            "Salário", 5000, date(2026, 3, 5), self.salario
        )
        self.credito_800 = Lancamento(
            "Freelance", 800, date(2026, 3, 20), self.salario
        )
        self.debito_1500 = Lancamento(
            "Aluguel", -1500, date(2026, 3, 8), self.moradia
        )
        self.debito_500 = Lancamento(
            "Mercado", -500, date(2026, 3, 12), Categoria("Alimentação")
        )
        self.debito_3800 = Lancamento(
            "Transferência", -3800, date(2026, 3, 25), Categoria("Transferência")
        )

    def test_debitos_e_creditos_iguais(self) -> None:
        conciliacao = Conciliacao(
            debitos=[self.debito_1500, self.debito_500, self.debito_3800],
            creditos=[self.credito_5000, self.credito_800],
        )
        assert conciliacao.total_debitos() == 5800
        assert conciliacao.total_creditos() == 5800
        assert conciliacao.esta_conciliada() is True
        conciliacao.validar()

    def test_debitos_e_creditos_diferentes(self) -> None:
        conciliacao = Conciliacao(
            debitos=[self.debito_1500, self.debito_500],
            creditos=[self.credito_5000],
        )
        assert conciliacao.esta_conciliada() is False
        with pytest.raises(ValueError, match="débitos=2000.0 créditos=5000.0"):
            conciliacao.validar()

    def test_somente_debitos(self) -> None:
        conciliacao = Conciliacao(debitos=[self.debito_1500], creditos=[])
        assert conciliacao.total_debitos() == 1500
        assert conciliacao.total_creditos() == 0
        assert conciliacao.esta_conciliada() is False
        with pytest.raises(ValueError, match="débitos=1500.0 créditos=0.0"):
            conciliacao.validar()

    def test_somente_creditos(self) -> None:
        conciliacao = Conciliacao(debitos=[], creditos=[self.credito_800])
        assert conciliacao.total_debitos() == 0
        assert conciliacao.total_creditos() == 800
        assert conciliacao.esta_conciliada() is False
        with pytest.raises(ValueError, match="débitos=0.0 créditos=800.0"):
            conciliacao.validar()

    def test_nenhum_lancamento_e_valida(self) -> None:
        conciliacao = Conciliacao(debitos=[], creditos=[])
        assert conciliacao.total_debitos() == 0
        assert conciliacao.total_creditos() == 0
        assert conciliacao.esta_conciliada() is True
        conciliacao.validar()

    def test_rejeita_credito_na_lista_de_debitos(self) -> None:
        with pytest.raises(ValueError):
            Conciliacao(debitos=[self.credito_800], creditos=[])

    def test_copia_defensiva_nao_acompanha_lista_externa(self) -> None:
        debitos = [self.debito_500]
        creditos = [self.credito_800]
        conciliacao = Conciliacao(debitos=debitos, creditos=creditos)
        debitos.clear()
        creditos.clear()
        assert conciliacao.total_debitos() == 500
        assert conciliacao.total_creditos() == 800
        assert conciliacao.esta_conciliada() is False
