"""Portas: o que a aplicação precisa do mundo externo, descrito como contrato."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from financeiro.dominio.eventos import EventoDeDominio

Manipulador = Callable[[EventoDeDominio], None]


class BarramentoDeEventos(ABC):

    @abstractmethod
    def assinar(self, tipo_evento: type[EventoDeDominio], manipulador: Manipulador) -> None: ...

    @abstractmethod
    def publicar(self, evento: EventoDeDominio) -> None: ...


class Notificador(ABC):

    @abstractmethod
    def notificar(self, mensagem: str) -> None: ...


@dataclass(frozen=True)
class RegistroDeAuditoria:
    ocorrido_em: datetime
    evento: str
    conta_id: str
    detalhe: str


class RepositorioDeAuditoria(ABC):

    @abstractmethod
    def registrar(self, registro: RegistroDeAuditoria) -> None: ...

    @abstractmethod
    def listar(self) -> list[RegistroDeAuditoria]: ...


@dataclass(frozen=True)
class FalhaDeReacao:
    ocorrido_em: datetime
    evento: str
    manipulador: str
    erro: str


class RegistroDeFalhas(ABC):

    @abstractmethod
    def registrar(self, falha: FalhaDeReacao) -> None: ...

    @abstractmethod
    def listar(self) -> list[FalhaDeReacao]: ...
