import sqlite3
from collections.abc import Sequence
from datetime import date

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.estados_da_conta import EstadoDaConta
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.politicas_de_limite import FabricaDePoliticaDeLimite
from financeiro.dominio.repositorios import RepositorioDeContas


class RepositorioDeContasSQLite(RepositorioDeContas):
    """Mapeia o agregado Conta para as tabelas `contas` e `lancamentos`.

    O mapeamento é feito à mão (sem ORM): são duas tabelas e um agregado só.
    """

    def __init__(self, conexao: sqlite3.Connection) -> None:
        self._conexao = conexao

    def salvar(self, conta: Conta) -> None:
        self.salvar_varias([conta])

    def salvar_varias(self, contas: Sequence[Conta]) -> None:
        for conta in contas:
            if not isinstance(conta, Conta):
                raise TypeError("repositório aceita apenas contas")
        # `with conexao` = uma transação: commit se tudo der certo, rollback se algo falhar.
        with self._conexao:
            for conta in contas:
                self._gravar(conta)

    def _gravar(self, conta: Conta) -> None:
        self._conexao.execute(
            """
            INSERT INTO contas (id, nome, saldo_inicial, estado, politica_tipo, politica_parametro)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                nome = excluded.nome,
                saldo_inicial = excluded.saldo_inicial,
                estado = excluded.estado,
                politica_tipo = excluded.politica_tipo,
                politica_parametro = excluded.politica_parametro
            """,
            (
                conta.id,
                conta.nome,
                conta.saldo_inicial,
                conta.estado.nome,
                conta.politica.tipo,
                conta.politica.parametro,
            ),
        )
        # Lançamentos são imutáveis: basta inserir os que ainda não existem.
        self._conexao.executemany(
            """
            INSERT OR IGNORE INTO lancamentos (id, conta_id, descricao, valor, data, categoria, ordem)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    l.id,
                    conta.id,
                    l.descricao,
                    l.valor,
                    l.data.isoformat(),
                    l.categoria.nome,
                    ordem,
                )
                for ordem, l in enumerate(conta.lancamentos)
            ],
        )

    def obter(self, conta_id: str) -> Conta | None:
        linha = self._conexao.execute(
            "SELECT id, nome, saldo_inicial, estado, politica_tipo, politica_parametro "
            "FROM contas WHERE id = ?",
            (conta_id,),
        ).fetchone()
        return self._reconstruir(linha) if linha else None

    def listar(self) -> list[Conta]:
        linhas = self._conexao.execute(
            "SELECT id, nome, saldo_inicial, estado, politica_tipo, politica_parametro "
            "FROM contas ORDER BY rowid"
        ).fetchall()
        return [self._reconstruir(linha) for linha in linhas]

    def _reconstruir(self, linha: tuple) -> Conta:
        conta_id, nome, saldo_inicial, estado, politica_tipo, politica_parametro = linha
        lancamentos = [
            Lancamento(descricao, valor, date.fromisoformat(data), Categoria(categoria), id=l_id)
            for l_id, descricao, valor, data, categoria in self._conexao.execute(
                "SELECT id, descricao, valor, data, categoria FROM lancamentos "
                "WHERE conta_id = ? ORDER BY ordem",
                (conta_id,),
            )
        ]
        return Conta(
            nome,
            saldo_inicial,
            FabricaDePoliticaDeLimite.criar(politica_tipo, politica_parametro),
            id=conta_id,
            estado=EstadoDaConta.a_partir_do_nome(estado),
            lancamentos=lancamentos,
        )
