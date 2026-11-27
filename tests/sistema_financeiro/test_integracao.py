from datetime import date

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conciliacao import Conciliacao
from financeiro.dominio.conta import Conta
from financeiro.dominio.extrato import Extrato
from financeiro.dominio.fechamento import Fechamento
from financeiro.dominio.lancamento import Lancamento


class TestIntegracaoFinanceiro:

    def test_fluxo_conta_lancamento_fechamento_conciliacao_extrato(self) -> None:
        conta = Conta("Nubank")
        salario = Categoria("Salário")
        moradia = Categoria("Moradia")
        alimentacao = Categoria("Alimentação")
        transferencia = Categoria("Transferência")

        lancamentos = [
            Lancamento("Salário", 5000, date(2026, 3, 5), salario),
            Lancamento("Aluguel", -1500, date(2026, 3, 8), moradia),
            Lancamento("Mercado", -500, date(2026, 3, 12), alimentacao),
            Lancamento("Freelance", 800, date(2026, 3, 20), salario),
        ]
        for lancamento in lancamentos:
            conta.registrar(lancamento)

        assert conta.saldo == 3800

        fechamento = Fechamento(lancamentos, 3, 2026)
        assert fechamento.quantidade() == 4
        assert fechamento.total_creditos() == 5800
        assert fechamento.total_debitos() == 2000
        assert fechamento.saldo() == 3800
        assert fechamento.saldo() == conta.saldo

        saida = Lancamento(
            "Pix enviado",
            -200,
            date(2026, 3, 22),
            transferencia,
        )
        entrada = Lancamento(
            "Pix recebido",
            200,
            date(2026, 3, 22),
            transferencia,
        )
        conciliacao = Conciliacao(debitos=[saida], creditos=[entrada])
        assert conciliacao.esta_conciliada() is True
        conciliacao.validar()

        extrato = Extrato(3, 2026, [fechamento])
        assert extrato.total_lancamentos() == 4
        assert extrato.total_creditos() == 5800
        assert extrato.total_debitos() == 2000
        assert extrato.saldo_final() == 3800
        assert extrato.saldo_final() == conta.saldo
