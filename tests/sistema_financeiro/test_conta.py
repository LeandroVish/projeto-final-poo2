"""Regras de domínio da Conta: invariantes, saldo, política de limite e eventos anunciados."""

from datetime import date

import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.erros import ErroDeDominio, LimiteExcedido
from financeiro.dominio.eventos import ContaAberta, LancamentoRegistrado, SaldoFicouNegativo
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.politicas_de_limite import ChequeEspecial, SemChequeEspecial


def lancamento(valor: float, dia: int = 5, descricao: str = "Teste") -> Lancamento:
    return Lancamento(descricao, valor, date(2026, 3, dia), Categoria("Geral"))


class TestCriacao:

    def test_cria_conta_com_saldo_zero(self) -> None:
        conta = Conta("Nubank")
        assert conta.nome == "Nubank"
        assert conta.saldo == 0.0
        assert conta.estado.nome == "ativa"
        assert conta.politica == SemChequeEspecial()

    def test_cria_conta_com_saldo_inicial(self) -> None:
        conta = Conta("Carteira", 250.5)
        assert conta.saldo == 250.5

    def test_nome_vazio_e_invalido(self) -> None:
        with pytest.raises(ErroDeDominio):
            Conta("")
        with pytest.raises(ErroDeDominio):
            Conta("   ")

    def test_saldo_inicial_deve_ser_numerico(self) -> None:
        with pytest.raises(ErroDeDominio):
            Conta("Nubank", "100")  # type: ignore[arg-type]
        with pytest.raises(ErroDeDominio):
            Conta("Nubank", True)  # type: ignore[arg-type]

    def test_cada_conta_tem_identidade_propria(self) -> None:
        assert Conta("A").id != Conta("A").id

    def test_abrir_anuncia_conta_aberta(self) -> None:
        conta = Conta.abrir("Nubank", 100)
        eventos = conta.recolher_eventos()
        assert eventos == [ContaAberta(conta.id, "Nubank", 100.0, ocorrido_em=eventos[0].ocorrido_em)]

    def test_reconstruir_nao_anuncia_nada(self) -> None:
        assert Conta("Nubank", id="abc").recolher_eventos() == []


class TestLancamentos:

    def test_registrar_credito_aumenta_saldo(self) -> None:
        conta = Conta("Nubank")
        conta.registrar(lancamento(5000))
        assert conta.saldo == 5000

    def test_registrar_debito_diminui_saldo(self) -> None:
        conta = Conta("Nubank", 2000)
        conta.registrar(lancamento(-1500))
        assert conta.saldo == 500

    def test_exige_lancamento(self) -> None:
        with pytest.raises(ErroDeDominio):
            Conta("Nubank").registrar("não é lançamento")  # type: ignore[arg-type]

    def test_nao_registra_o_mesmo_lancamento_duas_vezes(self) -> None:
        conta = Conta("Nubank")
        salario = lancamento(100)
        conta.registrar(salario)
        with pytest.raises(ErroDeDominio):
            conta.registrar(salario)
        assert conta.saldo == 100

    def test_colecao_exposta_e_somente_leitura(self) -> None:
        conta = Conta("Nubank")
        conta.registrar(lancamento(100))
        with pytest.raises(AttributeError):
            conta.lancamentos.append(lancamento(1))  # type: ignore[attr-defined]

    def test_sem_cheque_especial_recusa_debito_maior_que_saldo(self) -> None:
        conta = Conta("Carteira", 100)
        with pytest.raises(LimiteExcedido):
            conta.registrar(lancamento(-100.01))
        assert conta.saldo == 100
        assert conta.lancamentos == ()

    def test_cheque_especial_permite_ficar_negativo_ate_o_limite(self) -> None:
        conta = Conta("Nubank", 0, ChequeEspecial(500))
        conta.registrar(lancamento(-500))
        assert conta.saldo == -500
        with pytest.raises(LimiteExcedido):
            conta.registrar(lancamento(-0.01))

    def test_fechamento_e_extrato_do_mes(self) -> None:
        conta = Conta("Nubank")
        conta.registrar(lancamento(5000, 5))
        conta.registrar(lancamento(-1500, 8))
        conta.registrar(Lancamento("Abril", 10, date(2026, 4, 1), Categoria("Geral")))
        assert conta.fechamento(3, 2026).quantidade() == 2
        extrato = conta.extrato(3, 2026)
        assert extrato.total_creditos() == 5000
        assert extrato.total_debitos() == 1500
        assert extrato.saldo_final() == 3500


class TestEventos:

    def test_lancamento_anuncia_lancamento_registrado_com_identificadores(self) -> None:
        conta = Conta("Nubank")
        salario = lancamento(5000, descricao="Salário")
        conta.registrar(salario)
        (evento,) = conta.recolher_eventos()
        assert isinstance(evento, LancamentoRegistrado)
        assert evento.conta_id == conta.id
        assert evento.lancamento_id == salario.id
        assert evento.valor == 5000
        assert evento.categoria == "Geral"

    def test_anuncia_saldo_negativo_so_quando_cruza_o_zero(self) -> None:
        conta = Conta("Nubank", 100, ChequeEspecial(1000))
        conta.registrar(lancamento(-150))
        conta.registrar(lancamento(-50))
        negativos = [e for e in conta.recolher_eventos() if isinstance(e, SaldoFicouNegativo)]
        assert len(negativos) == 1
        assert negativos[0].saldo == -50

    def test_operacao_recusada_nao_anuncia_nada(self) -> None:
        conta = Conta("Carteira", 10)
        with pytest.raises(LimiteExcedido):
            conta.registrar(lancamento(-20))
        assert conta.recolher_eventos() == []

    def test_recolher_esvazia_a_lista(self) -> None:
        conta = Conta.abrir("Nubank")
        assert len(conta.recolher_eventos()) == 1
        assert conta.recolher_eventos() == []
