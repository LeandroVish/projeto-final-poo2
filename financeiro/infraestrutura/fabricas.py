"""Factory Method: cada fábrica cria a família de armazenamento de um meio.

A raiz de composição escolhe UMA fábrica (memória ou SQLite) e pede a ela os
repositórios. Ninguém mais precisa saber qual implementação está em uso.
"""

import sqlite3
from abc import ABC, abstractmethod

from financeiro.aplicacao.portas import RegistroDeFalhas, RepositorioDeAuditoria
from financeiro.dominio.repositorios import RepositorioDeContas
from financeiro.infraestrutura.memoria import (
    AuditoriaEmMemoria,
    RegistroDeFalhasEmMemoria,
    RepositorioDeContasEmMemoria,
)
from financeiro.infraestrutura.sqlite.auditoria import AuditoriaSQLite, RegistroDeFalhasSQLite
from financeiro.infraestrutura.sqlite.conexao import abrir_conexao
from financeiro.infraestrutura.sqlite.contas import RepositorioDeContasSQLite


class FabricaDeArmazenamento(ABC):

    @abstractmethod
    def criar_repositorio_de_contas(self) -> RepositorioDeContas: ...

    @abstractmethod
    def criar_auditoria(self) -> RepositorioDeAuditoria: ...

    @abstractmethod
    def criar_registro_de_falhas(self) -> RegistroDeFalhas: ...

    def fechar(self) -> None:
        """Libera recursos (conexões). Padrão: nada a fazer."""


class FabricaEmMemoria(FabricaDeArmazenamento):

    def criar_repositorio_de_contas(self) -> RepositorioDeContas:
        return RepositorioDeContasEmMemoria()

    def criar_auditoria(self) -> RepositorioDeAuditoria:
        return AuditoriaEmMemoria()

    def criar_registro_de_falhas(self) -> RegistroDeFalhas:
        return RegistroDeFalhasEmMemoria()


class FabricaSQLite(FabricaDeArmazenamento):

    def __init__(self, caminho: str) -> None:
        self._conexao: sqlite3.Connection = abrir_conexao(caminho)

    def criar_repositorio_de_contas(self) -> RepositorioDeContas:
        return RepositorioDeContasSQLite(self._conexao)

    def criar_auditoria(self) -> RepositorioDeAuditoria:
        return AuditoriaSQLite(self._conexao)

    def criar_registro_de_falhas(self) -> RegistroDeFalhas:
        return RegistroDeFalhasSQLite(self._conexao)

    def fechar(self) -> None:
        self._conexao.close()
