import sqlite3
from datetime import datetime

from financeiro.aplicacao.portas import (
    FalhaDeReacao,
    RegistroDeAuditoria,
    RegistroDeFalhas,
    RepositorioDeAuditoria,
)


class AuditoriaSQLite(RepositorioDeAuditoria):

    def __init__(self, conexao: sqlite3.Connection) -> None:
        self._conexao = conexao

    def registrar(self, registro: RegistroDeAuditoria) -> None:
        with self._conexao:
            self._conexao.execute(
                "INSERT INTO auditoria (ocorrido_em, evento, conta_id, detalhe) VALUES (?, ?, ?, ?)",
                (registro.ocorrido_em.isoformat(), registro.evento, registro.conta_id, registro.detalhe),
            )

    def listar(self) -> list[RegistroDeAuditoria]:
        return [
            RegistroDeAuditoria(datetime.fromisoformat(quando), evento, conta_id, detalhe)
            for quando, evento, conta_id, detalhe in self._conexao.execute(
                "SELECT ocorrido_em, evento, conta_id, detalhe FROM auditoria ORDER BY id"
            )
        ]


class RegistroDeFalhasSQLite(RegistroDeFalhas):

    def __init__(self, conexao: sqlite3.Connection) -> None:
        self._conexao = conexao

    def registrar(self, falha: FalhaDeReacao) -> None:
        with self._conexao:
            self._conexao.execute(
                "INSERT INTO falhas_de_reacao (ocorrido_em, evento, manipulador, erro) "
                "VALUES (?, ?, ?, ?)",
                (falha.ocorrido_em.isoformat(), falha.evento, falha.manipulador, falha.erro),
            )

    def listar(self) -> list[FalhaDeReacao]:
        return [
            FalhaDeReacao(datetime.fromisoformat(quando), evento, manipulador, erro)
            for quando, evento, manipulador, erro in self._conexao.execute(
                "SELECT ocorrido_em, evento, manipulador, erro FROM falhas_de_reacao ORDER BY id"
            )
        ]
