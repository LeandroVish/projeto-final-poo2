"""Contratos de repositório. Ficam no domínio; as implementações ficam na infraestrutura (DIP)."""

from abc import ABC, abstractmethod
from collections.abc import Sequence

from financeiro.dominio.conta import Conta


class RepositorioDeContas(ABC):

    @abstractmethod
    def salvar(self, conta: Conta) -> None:
        """Grava a conta e os lançamentos dela em uma única operação atômica."""

    @abstractmethod
    def salvar_varias(self, contas: Sequence[Conta]) -> None:
        """Grava várias contas juntas: ou todas, ou nenhuma (ex.: transferência)."""

    @abstractmethod
    def obter(self, conta_id: str) -> Conta | None: ...

    @abstractmethod
    def listar(self) -> list[Conta]: ...
