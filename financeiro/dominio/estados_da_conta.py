"""State (padrão do bônus): o ciclo de vida da conta.

    ATIVA ──bloquear──▶ BLOQUEADA ──desbloquear──▶ ATIVA
      │                    │
      └──encerrar──┐  ┌──encerrar
                   ▼  ▼
                 ENCERRADA (estado final)

Cada estado decide o que a conta pode fazer. A Conta delega a ele e não tem
nenhum `if self.estado == ...`.
"""

from __future__ import annotations

from abc import ABC
from typing import TYPE_CHECKING

from financeiro.dominio.erros import ErroDeDominio, OperacaoNaoPermitida
from financeiro.dominio.eventos import ContaBloqueada, ContaDesbloqueada, ContaEncerrada

if TYPE_CHECKING:
    from financeiro.dominio.conta import Conta
    from financeiro.dominio.lancamento import Lancamento


class EstadoDaConta(ABC):
    nome: str = ""

    def registrar(self, conta: Conta, lancamento: Lancamento) -> None:
        raise OperacaoNaoPermitida(f"conta {self.nome} não aceita lançamentos")

    def bloquear(self, conta: Conta, motivo: str) -> None:
        raise OperacaoNaoPermitida(f"conta {self.nome} não pode ser bloqueada")

    def desbloquear(self, conta: Conta) -> None:
        raise OperacaoNaoPermitida(f"conta {self.nome} não pode ser desbloqueada")

    def encerrar(self, conta: Conta) -> None:
        raise OperacaoNaoPermitida(f"conta {self.nome} não pode ser encerrada")

    def aceita_lancamentos(self) -> bool:
        return False

    @staticmethod
    def a_partir_do_nome(nome: str) -> EstadoDaConta:
        estados: dict[str, type[EstadoDaConta]] = {
            Ativa.nome: Ativa,
            Bloqueada.nome: Bloqueada,
            Encerrada.nome: Encerrada,
        }
        if nome not in estados:
            raise ErroDeDominio(f"estado de conta desconhecido: {nome!r}")
        return estados[nome]()

    def __eq__(self, outro: object) -> bool:
        return isinstance(outro, EstadoDaConta) and outro.nome == self.nome

    def __hash__(self) -> int:
        return hash(self.nome)

    def __repr__(self) -> str:
        return f"<estado {self.nome}>"


def _encerrar(conta: Conta) -> None:
    if round(conta.saldo, 2) != 0:
        raise OperacaoNaoPermitida(
            f"só é possível encerrar conta com saldo zero (saldo atual: {conta.saldo:.2f})"
        )
    conta._transicionar(Encerrada(), ContaEncerrada(conta.id))


class Ativa(EstadoDaConta):
    nome = "ativa"

    def registrar(self, conta: Conta, lancamento: Lancamento) -> None:
        conta._aplicar(lancamento)

    def bloquear(self, conta: Conta, motivo: str) -> None:
        motivo_limpo = motivo.strip() if isinstance(motivo, str) else ""
        if not motivo_limpo:
            raise ErroDeDominio("informe o motivo do bloqueio")
        conta._transicionar(Bloqueada(), ContaBloqueada(conta.id, motivo_limpo))

    def encerrar(self, conta: Conta) -> None:
        _encerrar(conta)

    def aceita_lancamentos(self) -> bool:
        return True


class Bloqueada(EstadoDaConta):
    """Conta bloqueada recebe créditos (estornos, salário), mas não aceita débitos."""

    nome = "bloqueada"

    def registrar(self, conta: Conta, lancamento: Lancamento) -> None:
        if lancamento.eh_debito():
            raise OperacaoNaoPermitida("conta bloqueada não aceita débitos")
        conta._aplicar(lancamento)

    def desbloquear(self, conta: Conta) -> None:
        conta._transicionar(Ativa(), ContaDesbloqueada(conta.id))

    def encerrar(self, conta: Conta) -> None:
        _encerrar(conta)

    def aceita_lancamentos(self) -> bool:
        return True


class Encerrada(EstadoDaConta):
    nome = "encerrada"
