"""Casos de uso como PUBLICADORES: o que gravam e o que anunciam (barramento espião)."""

from datetime import date

import pytest

from financeiro.aplicacao.casos_de_uso import (
    AbrirConta,
    BloquearConta,
    ConsultarExtrato,
    DesbloquearConta,
    EncerrarConta,
    ListarContas,
    RegistrarLancamento,
    TransferirEntreContas,
)
from financeiro.aplicacao.erros import ContaNaoEncontrada
from financeiro.dominio.erros import ErroDeDominio, LimiteExcedido, OperacaoNaoPermitida
from financeiro.dominio.repositorios import RepositorioDeContas
from financeiro.infraestrutura.memoria import RepositorioDeContasEmMemoria

from tests.sistema_financeiro.fakes import BarramentoEspiao

MARCO = date(2026, 3, 10)


@pytest.fixture
def repositorio() -> RepositorioDeContas:
    return RepositorioDeContasEmMemoria()


@pytest.fixture
def barramento() -> BarramentoEspiao:
    return BarramentoEspiao()


@pytest.fixture
def abrir(repositorio: RepositorioDeContas, barramento: BarramentoEspiao) -> AbrirConta:
    return AbrirConta(repositorio, barramento)


@pytest.fixture
def registrar(repositorio: RepositorioDeContas, barramento: BarramentoEspiao) -> RegistrarLancamento:
    return RegistrarLancamento(repositorio, barramento)


class TestAbrirConta:

    def test_grava_e_publica_conta_aberta(self, abrir: AbrirConta, repositorio, barramento) -> None:
        dto = abrir.executar("Nubank", 100, "cheque_especial", 300)
        assert dto.nome == "Nubank"
        assert dto.saldo == 100
        assert dto.estado == "ativa"
        assert repositorio.obter(dto.id) is not None
        assert barramento.tipos() == ["ContaAberta"]

    def test_politica_invalida_nao_grava_nem_publica(self, abrir: AbrirConta, repositorio, barramento) -> None:
        with pytest.raises(ErroDeDominio):
            abrir.executar("Nubank", 0, "ilimitado")
        assert repositorio.listar() == []
        assert barramento.publicados == []


class TestRegistrarLancamento:

    def test_grava_e_publica(self, abrir, registrar, repositorio, barramento) -> None:
        conta = abrir.executar("Nubank", 0)
        barramento.publicados.clear()
        dto = registrar.executar(conta.id, "Salário", 5000, MARCO, "Salário")
        assert dto.valor == 5000
        assert repositorio.obter(conta.id).saldo == 5000
        assert barramento.tipos() == ["LancamentoRegistrado"]
        assert barramento.publicados[0].lancamento_id == dto.id

    def test_publica_saldo_negativo_quando_cruza_o_zero(self, abrir, registrar, barramento) -> None:
        conta = abrir.executar("Nubank", 100, "cheque_especial", 500)
        barramento.publicados.clear()
        registrar.executar(conta.id, "Compra", -300, MARCO, "Compras")
        assert barramento.tipos() == ["LancamentoRegistrado", "SaldoFicouNegativo"]

    def test_conta_inexistente(self, registrar, barramento) -> None:
        with pytest.raises(ContaNaoEncontrada):
            registrar.executar("nao-existe", "X", 10, MARCO, "Geral")
        assert barramento.publicados == []

    def test_regra_violada_nao_grava_nem_publica(self, abrir, registrar, repositorio, barramento) -> None:
        conta = abrir.executar("Carteira", 50)
        barramento.publicados.clear()
        with pytest.raises(LimiteExcedido):
            registrar.executar(conta.id, "Jantar", -100, MARCO, "Lazer")
        assert repositorio.obter(conta.id).lancamentos == ()
        assert barramento.publicados == []

    def test_dados_invalidos(self, abrir, registrar) -> None:
        conta = abrir.executar("Nubank")
        with pytest.raises(ErroDeDominio):
            registrar.executar(conta.id, "", 10, MARCO, "Geral")
        with pytest.raises(ErroDeDominio):
            registrar.executar(conta.id, "X", 0, MARCO, "Geral")


class TestTransferir:

    @pytest.fixture
    def transferir(self, repositorio, barramento) -> TransferirEntreContas:
        return TransferirEntreContas(repositorio, barramento)

    def test_debita_origem_credita_destino(self, abrir, transferir, repositorio, barramento) -> None:
        origem = abrir.executar("Nubank", 1000)
        destino = abrir.executar("Carteira", 0)
        barramento.publicados.clear()
        transferir.executar(origem.id, destino.id, 300, MARCO)
        assert repositorio.obter(origem.id).saldo == 700
        assert repositorio.obter(destino.id).saldo == 300
        assert barramento.tipos() == ["LancamentoRegistrado", "LancamentoRegistrado"]

    def test_se_o_destino_recusa_nada_e_gravado(self, abrir, transferir, repositorio, barramento) -> None:
        origem = abrir.executar("Nubank", 1000)
        destino = abrir.executar("Antiga", 0)
        EncerrarConta(repositorio, barramento).executar(destino.id)
        barramento.publicados.clear()
        with pytest.raises(OperacaoNaoPermitida):
            transferir.executar(origem.id, destino.id, 300, MARCO)
        assert repositorio.obter(origem.id).saldo == 1000
        assert barramento.publicados == []

    def test_mesma_conta(self, abrir, transferir) -> None:
        conta = abrir.executar("Nubank", 1000)
        with pytest.raises(ErroDeDominio):
            transferir.executar(conta.id, conta.id, 10, MARCO)

    @pytest.mark.parametrize("valor", [0, -10])
    def test_valor_invalido(self, abrir, transferir, valor) -> None:
        a = abrir.executar("A", 100)
        b = abrir.executar("B", 100)
        with pytest.raises(ErroDeDominio):
            transferir.executar(a.id, b.id, valor, MARCO)


class TestCicloDeVida:

    def test_bloquear_desbloquear_encerrar(self, abrir, repositorio, barramento) -> None:
        conta = abrir.executar("Nubank", 0)
        barramento.publicados.clear()
        assert BloquearConta(repositorio, barramento).executar(conta.id, "perda").estado == "bloqueada"
        assert DesbloquearConta(repositorio, barramento).executar(conta.id).estado == "ativa"
        assert EncerrarConta(repositorio, barramento).executar(conta.id).estado == "encerrada"
        assert barramento.tipos() == ["ContaBloqueada", "ContaDesbloqueada", "ContaEncerrada"]
        assert repositorio.obter(conta.id).estado.nome == "encerrada"

    def test_transicao_invalida_nao_grava(self, abrir, repositorio, barramento) -> None:
        conta = abrir.executar("Nubank", 10)
        with pytest.raises(OperacaoNaoPermitida):
            EncerrarConta(repositorio, barramento).executar(conta.id)
        assert repositorio.obter(conta.id).estado.nome == "ativa"


class TestConsultas:

    def test_listar_e_extrato(self, abrir, registrar, repositorio) -> None:
        conta = abrir.executar("Nubank", 0)
        registrar.executar(conta.id, "Salário", 5000, date(2026, 3, 5), "Salário")
        registrar.executar(conta.id, "Aluguel", -1500, date(2026, 3, 8), "Moradia")
        registrar.executar(conta.id, "Abril", 10, date(2026, 4, 1), "Salário")
        assert [c.nome for c in ListarContas(repositorio).executar()] == ["Nubank"]
        extrato = ConsultarExtrato(repositorio).executar(conta.id, 3, 2026)
        assert (extrato.quantidade, extrato.creditos, extrato.debitos, extrato.saldo_do_periodo) == (
            2, 5000, 1500, 3500,
        )

    def test_extrato_de_conta_inexistente(self, repositorio) -> None:
        with pytest.raises(ContaNaoEncontrada):
            ConsultarExtrato(repositorio).executar("x", 3, 2026)
