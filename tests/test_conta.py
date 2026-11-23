from datetime import date

import pytest

from financeiro.conta import Conta
from financeiro.categoria import Categoria
from financeiro.lancamento import Lancamento


class TestConta:

    def test_cria_conta_com_saldo_zero(self) -> None:
        conta = Conta("Nubank")
        assert conta.nome == "Nubank"
        assert conta.saldo == 0.0

    def test_cria_conta_com_saldo_inicial(self) -> None:
        conta = Conta("Carteira", 250.5)
        assert conta.saldo == 250.5

    def test_nome_vazio_e_invalido(self) -> None:
        with pytest.raises(ValueError):
            Conta("")
        with pytest.raises(ValueError):
            Conta("   ")

    def test_creditar_aumenta_saldo(self) -> None:
        conta = Conta("Nubank", 100.0)
        conta.creditar(50.0)
        assert conta.saldo == 150.0

    def test_debitar_diminui_saldo(self) -> None:
        conta = Conta("Nubank", 100.0)
        conta.debitar(40.0)
        assert conta.saldo == 60.0

    def test_creditar_valor_invalido(self) -> None:
        conta = Conta("Nubank")
        with pytest.raises(ValueError):
            conta.creditar(0)
        with pytest.raises(ValueError):
            conta.creditar(-10)

    def test_debitar_valor_invalido(self) -> None:
        conta = Conta("Nubank", 100.0)
        with pytest.raises(ValueError):
            conta.debitar(0)
        with pytest.raises(ValueError):
            conta.debitar(-5)

    def test_aplicar_lancamento_credito(self) -> None:
        conta = Conta("Nubank")
        salario = Lancamento(
            "Salário",
            5000,
            date(2026, 3, 5),
            Categoria("Salário"),
        )
        conta.aplicar(salario)
        assert conta.saldo == 5000

    def test_aplicar_lancamento_debito(self) -> None:
        conta = Conta("Nubank", 2000)
        aluguel = Lancamento(
            "Aluguel",
            -1500,
            date(2026, 3, 8),
            Categoria("Moradia"),
        )
        conta.aplicar(aluguel)
        assert conta.saldo == 500

    def test_aplicar_exige_lancamento(self) -> None:
        conta = Conta("Nubank")
        with pytest.raises(ValueError):
            conta.aplicar("não é lançamento")  # type: ignore[arg-type]
