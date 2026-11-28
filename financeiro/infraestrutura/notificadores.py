import sys
from typing import TextIO

from financeiro.aplicacao.portas import Notificador


class NotificadorDeConsole(Notificador):

    def __init__(self, saida: TextIO | None = None) -> None:
        self._saida = saida

    def notificar(self, mensagem: str) -> None:
        saida = self._saida or sys.stdout
        print(f"[notificação] {mensagem}", file=saida)


class NotificadorEmMemoria(Notificador):
    """Guarda as mensagens. Usado em testes e quando não se quer saída na tela."""

    def __init__(self) -> None:
        self.mensagens: list[str] = []

    def notificar(self, mensagem: str) -> None:
        self.mensagens.append(mensagem)
