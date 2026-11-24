from datetime import date, datetime

import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.lancamento import Lancamento


class TestLancamento:

    def setup_method(self) -> None:
        self.salario = Categoria("Salário")
        self.moradia = Categoria("Moradia")

    def test_cria_lancamento_de_credito(self) -> None:
        lancamento = Lancamento(
            "Salário",
            5000,
            date(2026, 3, 5),
            self.salario,
        )
        assert lancamento.descricao == "Salário"
        assert lancamento.valor == 5000
        assert lancamento.data == date(2026, 3, 5)
        assert lancamento.categoria is self.salario
        assert lancamento.eh_credito() is True
        assert lancamento.eh_debito() is False
        assert lancamento.credito() == 5000
        assert lancamento.debito() == 0

    def test_cria_lancamento_de_debito(self) -> None:
        lancamento = Lancamento(
            "Aluguel",
            -1500,
            date(2026, 3, 8),
            self.moradia,
        )
        assert lancamento.eh_credito() is False
        assert lancamento.eh_debito() is True
        assert lancamento.credito() == 0
        assert lancamento.debito() == 1500

    def test_valor_zero_e_invalido(self) -> None:
        with pytest.raises(ValueError):
            Lancamento("Nada", 0, date(2026, 3, 1), self.salario)

    def test_descricao_vazia_e_invalida(self) -> None:
        with pytest.raises(ValueError):
            Lancamento("  ", 100, date(2026, 3, 1), self.salario)

    def test_datetime_nao_e_aceito_como_data(self) -> None:
        with pytest.raises(ValueError):
            Lancamento(
                "Salário",
                5000,
                datetime(2026, 3, 5, 8, 0),
                self.salario,
            )

    def test_categoria_invalida(self) -> None:
        with pytest.raises(ValueError):
            Lancamento("Salário", 5000, date(2026, 3, 5), "Salário")  # type: ignore[arg-type]

    def test_nao_permite_alterar_valor_depois_de_criado(self) -> None:
        lancamento = Lancamento(
            "Freelance",
            800,
            date(2026, 3, 20),
            Categoria("Salário"),
        )
        with pytest.raises(AttributeError):
            lancamento.valor = 900  # type: ignore[misc]
