"""Padrão do bônus (State): transições válidas e inválidas do ciclo de vida da conta."""

from datetime import date

import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.erros import ErroDeDominio, OperacaoNaoPermitida
from financeiro.dominio.estados_da_conta import Ativa, Bloqueada, Encerrada, EstadoDaConta
from financeiro.dominio.eventos import ContaBloqueada, ContaDesbloqueada, ContaEncerrada
from financeiro.dominio.lancamento import Lancamento


def lancamento(valor: float) -> Lancamento:
    return Lancamento("Teste", valor, date(2026, 3, 5), Categoria("Geral"))


@pytest.fixture
def conta() -> Conta:
    return Conta("Nubank", 100)


class TestAtiva:

    def test_conta_nasce_ativa(self, conta: Conta) -> None:
        assert conta.estado == Ativa()
        assert conta.estado.aceita_lancamentos()

    def test_aceita_creditos_e_debitos(self, conta: Conta) -> None:
        conta.registrar(lancamento(50))
        conta.registrar(lancamento(-30))
        assert conta.saldo == 120

    def test_bloquear_vai_para_bloqueada_e_anuncia(self, conta: Conta) -> None:
        conta.bloquear("cartão perdido")
        assert conta.estado == Bloqueada()
        (evento,) = conta.recolher_eventos()
        assert isinstance(evento, ContaBloqueada)
        assert evento.motivo == "cartão perdido"

    def test_bloquear_exige_motivo(self, conta: Conta) -> None:
        with pytest.raises(ErroDeDominio):
            conta.bloquear("  ")
        assert conta.estado == Ativa()

    def test_nao_pode_desbloquear_conta_ativa(self, conta: Conta) -> None:
        with pytest.raises(OperacaoNaoPermitida):
            conta.desbloquear()


class TestBloqueada:

    @pytest.fixture
    def bloqueada(self, conta: Conta) -> Conta:
        conta.bloquear("suspeita de fraude")
        conta.recolher_eventos()
        return conta

    def test_aceita_credito(self, bloqueada: Conta) -> None:
        bloqueada.registrar(lancamento(40))
        assert bloqueada.saldo == 140

    def test_recusa_debito(self, bloqueada: Conta) -> None:
        with pytest.raises(OperacaoNaoPermitida, match="bloqueada"):
            bloqueada.registrar(lancamento(-10))
        assert bloqueada.saldo == 100

    def test_desbloquear_volta_para_ativa_e_anuncia(self, bloqueada: Conta) -> None:
        bloqueada.desbloquear()
        assert bloqueada.estado == Ativa()
        assert isinstance(bloqueada.recolher_eventos()[0], ContaDesbloqueada)

    def test_nao_pode_bloquear_de_novo(self, bloqueada: Conta) -> None:
        with pytest.raises(OperacaoNaoPermitida):
            bloqueada.bloquear("outro motivo")


class TestEncerramento:

    def test_encerrar_exige_saldo_zero(self, conta: Conta) -> None:
        with pytest.raises(OperacaoNaoPermitida, match="saldo zero"):
            conta.encerrar()
        assert conta.estado == Ativa()

    def test_encerrar_conta_ativa_zerada(self, conta: Conta) -> None:
        conta.registrar(lancamento(-100))
        conta.recolher_eventos()
        conta.encerrar()
        assert conta.estado == Encerrada()
        assert isinstance(conta.recolher_eventos()[0], ContaEncerrada)

    def test_encerrar_conta_bloqueada_zerada(self) -> None:
        conta = Conta("Zerada")
        conta.bloquear("fim de uso")
        conta.encerrar()
        assert conta.estado == Encerrada()

    @pytest.mark.parametrize("valor", [10, -10])
    def test_encerrada_nao_aceita_lancamentos(self, valor: float) -> None:
        conta = Conta("Zerada", 0, estado=Encerrada())
        with pytest.raises(OperacaoNaoPermitida):
            conta.registrar(lancamento(valor))
        assert not conta.estado.aceita_lancamentos()

    @pytest.mark.parametrize("operacao", ["bloquear", "desbloquear", "encerrar"])
    def test_encerrada_e_estado_final(self, operacao: str) -> None:
        conta = Conta("Zerada", 0, estado=Encerrada())
        acao = getattr(conta, operacao)
        with pytest.raises(OperacaoNaoPermitida):
            acao("motivo") if operacao == "bloquear" else acao()
        assert conta.estado == Encerrada()


class TestReconstrucao:

    @pytest.mark.parametrize("nome, tipo", [("ativa", Ativa), ("bloqueada", Bloqueada), ("encerrada", Encerrada)])
    def test_estado_a_partir_do_nome(self, nome: str, tipo: type) -> None:
        estado = EstadoDaConta.a_partir_do_nome(nome)
        assert isinstance(estado, tipo)
        assert estado.nome == nome

    def test_nome_desconhecido(self) -> None:
        with pytest.raises(ErroDeDominio):
            EstadoDaConta.a_partir_do_nome("congelada")
