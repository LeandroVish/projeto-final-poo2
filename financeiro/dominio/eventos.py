"""Eventos de domínio: fatos imutáveis, no passado, que carregam identificadores e valores.

Os eventos não carregam objetos do domínio (Conta, Lancamento). Eles levam só
identificadores e dados primitivos. Assim um manipulador não consegue alterar
a entidade por engano, e o evento pode ser serializado para uma fila externa.
"""

from dataclasses import dataclass, field
from datetime import date, datetime


@dataclass(frozen=True)
class EventoDeDominio:
    ocorrido_em: datetime = field(default_factory=datetime.now, kw_only=True)

    @property
    def nome(self) -> str:
        return type(self).__name__


@dataclass(frozen=True)
class ContaAberta(EventoDeDominio):
    conta_id: str
    nome_conta: str
    saldo_inicial: float


@dataclass(frozen=True)
class LancamentoRegistrado(EventoDeDominio):
    conta_id: str
    lancamento_id: str
    descricao: str
    valor: float
    data: date
    categoria: str


@dataclass(frozen=True)
class SaldoFicouNegativo(EventoDeDominio):
    conta_id: str
    saldo: float


@dataclass(frozen=True)
class ContaBloqueada(EventoDeDominio):
    conta_id: str
    motivo: str


@dataclass(frozen=True)
class ContaDesbloqueada(EventoDeDominio):
    conta_id: str


@dataclass(frozen=True)
class ContaEncerrada(EventoDeDominio):
    conta_id: str
