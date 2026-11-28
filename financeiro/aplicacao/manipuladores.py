"""Manipuladores de eventos: reações independentes a fatos do domínio.

Nenhum manipulador conhece os outros, e nenhum é chamado pelo caso de uso.
Quem decide quem ouve o quê é a raiz de composição.
"""

from dataclasses import fields

from financeiro.aplicacao.portas import Notificador, RegistroDeAuditoria, RepositorioDeAuditoria
from financeiro.dominio.eventos import EventoDeDominio, LancamentoRegistrado, SaldoFicouNegativo


class RegistrarNaAuditoria:
    """Guarda uma linha de auditoria para qualquer evento de domínio."""

    def __init__(self, auditoria: RepositorioDeAuditoria) -> None:
        self._auditoria = auditoria

    def __call__(self, evento: EventoDeDominio) -> None:
        dados = {
            campo.name: getattr(evento, campo.name)
            for campo in fields(evento)
            if campo.name not in ("ocorrido_em", "conta_id")
        }
        detalhe = ", ".join(f"{chave}={valor}" for chave, valor in dados.items())
        self._auditoria.registrar(
            RegistroDeAuditoria(
                ocorrido_em=evento.ocorrido_em,
                evento=evento.nome,
                conta_id=getattr(evento, "conta_id", ""),
                detalhe=detalhe,
            )
        )


class NotificarSaldoNegativo:

    def __init__(self, notificador: Notificador) -> None:
        self._notificador = notificador

    def __call__(self, evento: EventoDeDominio) -> None:
        if not isinstance(evento, SaldoFicouNegativo):
            return
        self._notificador.notificar(
            f"Atenção: a conta {evento.conta_id[:8]} ficou com saldo negativo "
            f"({evento.saldo:.2f})."
        )


class AlertarGastoAlto:
    """Avisa quando um único débito passa de um valor de referência."""

    def __init__(self, notificador: Notificador, valor_de_referencia: float) -> None:
        if valor_de_referencia <= 0:
            raise ValueError("valor de referência deve ser positivo")
        self._notificador = notificador
        self._referencia = valor_de_referencia

    def __call__(self, evento: EventoDeDominio) -> None:
        if not isinstance(evento, LancamentoRegistrado):
            return
        if evento.valor < 0 and abs(evento.valor) > self._referencia:
            self._notificador.notificar(
                f"Gasto alto: {evento.descricao} de {abs(evento.valor):.2f} "
                f"em {evento.categoria} (referência {self._referencia:.2f})."
            )
