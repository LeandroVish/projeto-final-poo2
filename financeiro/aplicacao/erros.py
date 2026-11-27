"""Erros que a interface precisa conhecer. A interface importa daqui, nunca do domínio."""

from financeiro.dominio.erros import ErroDeDominio


class ErroDeAplicacao(Exception):
    """Erro de uso do sistema (ex.: conta inexistente)."""


class ContaNaoEncontrada(ErroDeAplicacao):
    def __init__(self, conta_id: str) -> None:
        super().__init__(f"conta não encontrada: {conta_id}")
        self.conta_id = conta_id


# Tudo que a interface deve traduzir para uma mensagem ao usuário.
ErroDeNegocio = (ErroDeDominio, ErroDeAplicacao)

__all__ = ["ContaNaoEncontrada", "ErroDeAplicacao", "ErroDeDominio", "ErroDeNegocio"]
