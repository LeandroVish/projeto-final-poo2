"""Comportamentos específicos do SQLite: sobreviver ao reinício e atomicidade."""

from datetime import date
from pathlib import Path

import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.lancamento import Lancamento
from financeiro.infraestrutura.sqlite.conexao import abrir_conexao
from financeiro.infraestrutura.sqlite.contas import RepositorioDeContasSQLite


def test_dados_sobrevivem_a_uma_nova_conexao(tmp_path: Path) -> None:
    caminho = str(tmp_path / "dados.db")
    conexao = abrir_conexao(caminho)
    conta = Conta("Nubank")
    conta.registrar(Lancamento("Salário", 5000, date(2026, 3, 5), Categoria("Salário")))
    RepositorioDeContasSQLite(conexao).salvar(conta)
    conexao.close()

    nova = abrir_conexao(caminho)
    lida = RepositorioDeContasSQLite(nova).obter(conta.id)
    nova.close()
    assert lida is not None
    assert lida.saldo == 5000


def test_salvar_varias_e_atomico(tmp_path: Path) -> None:
    """Se a segunda conta falha ao gravar, a primeira também não fica gravada."""
    conexao = abrir_conexao(str(tmp_path / "atomico.db"))
    conexao.executescript(
        """
        CREATE TRIGGER falha_proposital BEFORE INSERT ON contas
        WHEN NEW.nome = 'Explode'
        BEGIN SELECT RAISE(ABORT, 'falha simulada'); END;
        """
    )
    repositorio = RepositorioDeContasSQLite(conexao)
    with pytest.raises(Exception, match="falha simulada"):
        repositorio.salvar_varias([Conta("Boa"), Conta("Explode")])
    assert repositorio.listar() == []
    conexao.close()


def test_conta_e_lancamentos_sao_gravados_juntos(tmp_path: Path) -> None:
    conexao = abrir_conexao(str(tmp_path / "junto.db"))
    conexao.executescript(
        """
        CREATE TRIGGER falha_no_lancamento BEFORE INSERT ON lancamentos
        BEGIN SELECT RAISE(ABORT, 'falha no lançamento'); END;
        """
    )
    repositorio = RepositorioDeContasSQLite(conexao)
    conta = Conta("Nubank")
    conta.registrar(Lancamento("Salário", 10, date(2026, 3, 5), Categoria("Salário")))
    with pytest.raises(Exception, match="falha no lançamento"):
        repositorio.salvar(conta)
    assert repositorio.obter(conta.id) is None
    conexao.close()
