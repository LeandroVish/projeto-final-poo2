"""Implementações em memória. Úteis em testes e no modo `--memoria`."""

import copy
from collections.abc import Sequence

from financeiro.aplicacao.portas import (
    FalhaDeReacao,
    RegistroDeAuditoria,
    RegistroDeFalhas,
    RepositorioDeAuditoria,
)
from financeiro.dominio.conta import Conta
from financeiro.dominio.repositorios import RepositorioDeContas


class RepositorioDeContasEmMemoria(RepositorioDeContas):
    """Guarda cópias, não referências: alterar a conta sem salvar não muda o repositório.

    Assim ele se comporta como o SQLite, e a mesma suíte de contrato vale para os dois.
    """

    def __init__(self) -> None:
        self._contas: dict[str, Conta] = {}

    def salvar(self, conta: Conta) -> None:
        self.salvar_varias([conta])

    def salvar_varias(self, contas: Sequence[Conta]) -> None:
        copias = {}
        for conta in contas:
            if not isinstance(conta, Conta):
                raise TypeError("repositório aceita apenas contas")
            copia = copy.deepcopy(conta)
            copia.recolher_eventos()
            copias[conta.id] = copia
        self._contas.update(copias)

    def obter(self, conta_id: str) -> Conta | None:
        conta = self._contas.get(conta_id)
        return copy.deepcopy(conta) if conta is not None else None

    def listar(self) -> list[Conta]:
        return [copy.deepcopy(c) for c in self._contas.values()]


class AuditoriaEmMemoria(RepositorioDeAuditoria):

    def __init__(self) -> None:
        self._registros: list[RegistroDeAuditoria] = []

    def registrar(self, registro: RegistroDeAuditoria) -> None:
        self._registros.append(registro)

    def listar(self) -> list[RegistroDeAuditoria]:
        return list(self._registros)


class RegistroDeFalhasEmMemoria(RegistroDeFalhas):

    def __init__(self) -> None:
        self._falhas: list[FalhaDeReacao] = []

    def registrar(self, falha: FalhaDeReacao) -> None:
        self._falhas.append(falha)

    def listar(self) -> list[FalhaDeReacao]:
        return list(self._falhas)
