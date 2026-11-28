"""Suíte de contrato: as MESMAS verificações rodam contra todas as implementações."""

import sqlite3
from collections.abc import Iterator
from datetime import date, datetime
from pathlib import Path

import pytest

from financeiro.aplicacao.portas import (
    FalhaDeReacao,
    RegistroDeAuditoria,
    RegistroDeFalhas,
    RepositorioDeAuditoria,
)
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.estados_da_conta import Bloqueada
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.politicas_de_limite import ChequeEspecial, TetoPorLancamento
from financeiro.dominio.repositorios import RepositorioDeContas
from financeiro.infraestrutura.memoria import (
    AuditoriaEmMemoria,
    RegistroDeFalhasEmMemoria,
    RepositorioDeContasEmMemoria,
)
from financeiro.infraestrutura.sqlite.auditoria import AuditoriaSQLite, RegistroDeFalhasSQLite
from financeiro.infraestrutura.sqlite.conexao import abrir_conexao
from financeiro.infraestrutura.sqlite.contas import RepositorioDeContasSQLite


@pytest.fixture
def conexao(tmp_path: Path) -> Iterator[sqlite3.Connection]:
    conn = abrir_conexao(str(tmp_path / "contrato.db"))
    yield conn
    conn.close()


@pytest.fixture(params=["memoria", "sqlite"])
def repositorio(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[RepositorioDeContas]:
    if request.param == "memoria":
        yield RepositorioDeContasEmMemoria()
    else:
        conn = abrir_conexao(str(tmp_path / "contas.db"))
        yield RepositorioDeContasSQLite(conn)
        conn.close()


def lancamento(valor: float, dia: int = 5, descricao: str = "Teste") -> Lancamento:
    return Lancamento(descricao, valor, date(2026, 3, dia), Categoria("Geral"))


class TestContratoRepositorioDeContas:

    def test_obter_inexistente_devolve_none(self, repositorio: RepositorioDeContas) -> None:
        assert repositorio.obter("nao-existe") is None

    def test_listar_vazio(self, repositorio: RepositorioDeContas) -> None:
        assert repositorio.listar() == []

    def test_salvar_e_obter_preserva_todos_os_dados(self, repositorio: RepositorioDeContas) -> None:
        conta = Conta("Nubank", 100, ChequeEspecial(500))
        salario = lancamento(5000, 5, "Salário")
        conta.registrar(salario)
        conta.registrar(lancamento(-200, 6))
        conta.bloquear("viagem")
        repositorio.salvar(conta)

        lida = repositorio.obter(conta.id)
        assert lida is not None
        assert lida.id == conta.id
        assert lida.nome == "Nubank"
        assert lida.saldo_inicial == 100
        assert lida.saldo == 4900
        assert lida.politica == ChequeEspecial(500)
        assert lida.estado == Bloqueada()
        assert [l.id for l in lida.lancamentos] == [l.id for l in conta.lancamentos]
        primeiro = lida.lancamentos[0]
        assert (primeiro.descricao, primeiro.valor, primeiro.data, primeiro.categoria) == (
            "Salário", 5000, date(2026, 3, 5), Categoria("Geral"),
        )

    def test_salvar_de_novo_atualiza_sem_duplicar(self, repositorio: RepositorioDeContas) -> None:
        conta = Conta("Nubank")
        conta.registrar(lancamento(100))
        repositorio.salvar(conta)
        conta.registrar(lancamento(50, 6))
        repositorio.salvar(conta)
        repositorio.salvar(conta)

        lida = repositorio.obter(conta.id)
        assert lida is not None
        assert len(lida.lancamentos) == 2
        assert lida.saldo == 150
        assert len(repositorio.listar()) == 1

    def test_alteracao_sem_salvar_nao_aparece(self, repositorio: RepositorioDeContas) -> None:
        conta = Conta("Nubank")
        repositorio.salvar(conta)
        conta.registrar(lancamento(100))
        lida = repositorio.obter(conta.id)
        assert lida is not None
        assert lida.saldo == 0

    def test_objeto_lido_e_independente(self, repositorio: RepositorioDeContas) -> None:
        conta = Conta("Nubank")
        repositorio.salvar(conta)
        lida = repositorio.obter(conta.id)
        assert lida is not None
        lida.registrar(lancamento(999))
        relida = repositorio.obter(conta.id)
        assert relida is not None
        assert relida.saldo == 0

    def test_listar_na_ordem_de_criacao(self, repositorio: RepositorioDeContas) -> None:
        nomes = ["A", "B", "C"]
        for nome in nomes:
            repositorio.salvar(Conta(nome, 0, TetoPorLancamento(10)))
        assert [c.nome for c in repositorio.listar()] == nomes

    def test_salvar_varias(self, repositorio: RepositorioDeContas) -> None:
        a, b = Conta("A", 10), Conta("B", 20)
        repositorio.salvar_varias([a, b])
        assert {c.nome for c in repositorio.listar()} == {"A", "B"}

    def test_salvar_varias_rejeita_lote_invalido_por_inteiro(self, repositorio: RepositorioDeContas) -> None:
        valida = Conta("Valida")
        with pytest.raises(TypeError):
            repositorio.salvar_varias([valida, "não é conta"])  # type: ignore[list-item]
        assert repositorio.listar() == []

    def test_reconstruido_nao_traz_eventos_pendentes(self, repositorio: RepositorioDeContas) -> None:
        conta = Conta.abrir("Nubank")
        repositorio.salvar(conta)
        lida = repositorio.obter(conta.id)
        assert lida is not None
        assert lida.recolher_eventos() == []


@pytest.fixture(params=["memoria", "sqlite"])
def auditoria(request: pytest.FixtureRequest, conexao: sqlite3.Connection) -> RepositorioDeAuditoria:
    return AuditoriaEmMemoria() if request.param == "memoria" else AuditoriaSQLite(conexao)


@pytest.fixture(params=["memoria", "sqlite"])
def falhas(request: pytest.FixtureRequest, conexao: sqlite3.Connection) -> RegistroDeFalhas:
    return RegistroDeFalhasEmMemoria() if request.param == "memoria" else RegistroDeFalhasSQLite(conexao)


class TestContratoAuditoriaEFalhas:

    def test_auditoria_guarda_em_ordem(self, auditoria: RepositorioDeAuditoria) -> None:
        assert auditoria.listar() == []
        r1 = RegistroDeAuditoria(datetime(2026, 3, 1, 10), "ContaAberta", "c1", "nome=A")
        r2 = RegistroDeAuditoria(datetime(2026, 3, 1, 11), "ContaEncerrada", "c1", "")
        auditoria.registrar(r1)
        auditoria.registrar(r2)
        assert auditoria.listar() == [r1, r2]

    def test_falhas_guarda_em_ordem(self, falhas: RegistroDeFalhas) -> None:
        assert falhas.listar() == []
        f = FalhaDeReacao(datetime(2026, 3, 1, 10), "ContaAberta", "Manip", "RuntimeError: x")
        falhas.registrar(f)
        assert falhas.listar() == [f]
