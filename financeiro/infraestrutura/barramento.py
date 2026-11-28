import logging
from datetime import datetime

from financeiro.aplicacao.portas import (
    BarramentoDeEventos,
    FalhaDeReacao,
    Manipulador,
    RegistroDeFalhas,
)
from financeiro.dominio.eventos import EventoDeDominio

logger = logging.getLogger(__name__)


def _nome_do_manipulador(manipulador: Manipulador) -> str:
    return getattr(manipulador, "__name__", type(manipulador).__name__)


class BarramentoEmMemoria(BarramentoDeEventos):
    """Barramento síncrono, no mesmo processo.

    Política de falha: ISOLAR. Se um manipulador lança exceção, o erro é
    registrado (RegistroDeFalhas + log) e os demais manipuladores continuam.
    O caso de uso que publicou não recebe a exceção, porque a operação de
    negócio já foi gravada e é verdadeira. Uma reação secundária que falha
    não pode desfazer um fato.
    """

    def __init__(self, registro_de_falhas: RegistroDeFalhas) -> None:
        self._assinaturas: list[tuple[type[EventoDeDominio], Manipulador]] = []
        self._falhas = registro_de_falhas

    def assinar(self, tipo_evento: type[EventoDeDominio], manipulador: Manipulador) -> None:
        if not (isinstance(tipo_evento, type) and issubclass(tipo_evento, EventoDeDominio)):
            raise TypeError("só é possível assinar tipos de evento de domínio")
        if not callable(manipulador):
            raise TypeError("manipulador deve ser chamável")
        self._assinaturas.append((tipo_evento, manipulador))

    def publicar(self, evento: EventoDeDominio) -> None:
        for tipo, manipulador in list(self._assinaturas):
            if not isinstance(evento, tipo):
                continue
            try:
                manipulador(evento)
            except Exception as erro:  # noqa: BLE001 - isolamento é a decisão de projeto
                nome = _nome_do_manipulador(manipulador)
                logger.warning("reação %s falhou para %s: %s", nome, evento.nome, erro)
                try:
                    self._falhas.registrar(
                        FalhaDeReacao(
                            ocorrido_em=datetime.now(),
                            evento=evento.nome,
                            manipulador=nome,
                            erro=f"{type(erro).__name__}: {erro}",
                        )
                    )
                except Exception:  # noqa: BLE001
                    logger.exception("não foi possível registrar a falha de %s", nome)
