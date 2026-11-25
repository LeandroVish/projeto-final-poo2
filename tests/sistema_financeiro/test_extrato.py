from datetime import date

import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.extrato import Extrato
from financeiro.dominio.fechamento import Fechamento
from financeiro.dominio.lancamento import Lancamento


class TestExtrato:

    def setup_method(self) -> None:
        salario = Categoria("Salário")
        moradia = Categoria("Moradia")
        alimentacao = Categoria("Alimentação")
        self.fechamento_marco = Fechamento(
            [
                Lancamento("Salário", 5000, date(2026, 3, 5), salario),
                Lancamento("Aluguel", -1500, date(2026, 3, 8), moradia),
                Lancamento("Mercado", -500, date(2026, 3, 12), alimentacao),
                Lancamento("Freelance", 800, date(2026, 3, 20), salario),
            ],
            3,
            2026,
        )
        self.fechamento_abril = Fechamento(
            [Lancamento("Salário", 5000, date(2026, 4, 5), salario)],
            4,
            2026,
        )

    def test_resumo_do_periodo_com_fechamento(self) -> None:
        extrato = Extrato(3, 2026, [self.fechamento_marco])
        assert extrato.mes == 3
        assert extrato.ano == 2026
        assert extrato.total_lancamentos() == 4
        assert extrato.total_creditos() == 5800
        assert extrato.total_debitos() == 2000
        assert extrato.saldo_final() == 3800

    def test_periodo_sem_movimentacao(self) -> None:
        extrato = Extrato(3, 2026, [])
        assert extrato.total_lancamentos() == 0
        assert extrato.total_debitos() == 0
        assert extrato.total_creditos() == 0
        assert extrato.saldo_final() == 0

    def test_ignora_fechamentos_de_outro_periodo(self) -> None:
        extrato = Extrato(3, 2026, [self.fechamento_marco, self.fechamento_abril])
        assert extrato.total_lancamentos() == 4
        assert extrato.saldo_final() == 3800

    def test_nao_altera_lancamentos_do_fechamento(self) -> None:
        quantidade_antes = self.fechamento_marco.quantidade()
        extrato = Extrato(3, 2026, [self.fechamento_marco])
        extrato.saldo_final()
        assert self.fechamento_marco.quantidade() == quantidade_antes
        assert self.fechamento_marco.lancamentos[0].valor == 5000

    def test_mes_invalido(self) -> None:
        with pytest.raises(ValueError):
            Extrato(0, 2026, [])
        with pytest.raises(ValueError):
            Extrato(13, 2026, [])
