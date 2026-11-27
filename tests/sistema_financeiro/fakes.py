"""Dublês de teste para as portas da aplicação."""

from financeiro.aplicacao.portas import BarramentoDeEventos, Manipulador
from financeiro.dominio.eventos import EventoDeDominio


class BarramentoEspiao(BarramentoDeEventos):
    """Só guarda o que foi publicado. Testa quem publica sem envolver os manipuladores."""

    def __init__(self) -> None:
        self.publicados: list[EventoDeDominio] = []

    def assinar(self, tipo_evento: type[EventoDeDominio], manipulador: Manipulador) -> None:
        raise AssertionError("caso de uso não deveria assinar eventos")

    def publicar(self, evento: EventoDeDominio) -> None:
        self.publicados.append(evento)

    def tipos(self) -> list[str]:
        return [e.nome for e in self.publicados]
