"""Cada manipulador testado sozinho, recebendo um evento construído à mão."""

from datetime import date, datetime

import pytest

from financeiro.aplicacao.manipuladores import (
    AlertarGastoAlto,
    NotificarSaldoNegativo,
    RegistrarNaAuditoria,
)
from financeiro.dominio.eventos import (
    ContaAberta,
    ContaBloqueada,
    LancamentoRegistrado,
    SaldoFicouNegativo,
)
from financeiro.infraestrutura.memoria import AuditoriaEmMemoria
from financeiro.infraestrutura.notificadores import NotificadorEmMemoria


def lancado(valor: float) -> LancamentoRegistrado:
    return LancamentoRegistrado("conta-1", "lanc-1", "Notebook", valor, date(2026, 3, 5), "Eletrônicos")


class TestRegistrarNaAuditoria:

    def test_registra_qualquer_evento(self) -> None:
        auditoria = AuditoriaEmMemoria()
        manipulador = RegistrarNaAuditoria(auditoria)
        quando = datetime(2026, 3, 1, 9, 30)
        manipulador(ContaAberta("conta-1", "Nubank", 100.0, ocorrido_em=quando))
        manipulador(ContaBloqueada("conta-1", "perda"))
        registros = auditoria.listar()
        assert [r.evento for r in registros] == ["ContaAberta", "ContaBloqueada"]
        assert registros[0].conta_id == "conta-1"
        assert registros[0].ocorrido_em == quando
        assert "nome_conta=Nubank" in registros[0].detalhe
        assert "motivo=perda" in registros[1].detalhe


class TestNotificarSaldoNegativo:

    def test_notifica(self) -> None:
        notificador = NotificadorEmMemoria()
        NotificarSaldoNegativo(notificador)(SaldoFicouNegativo("abcdef123456", -50.0))
        assert notificador.mensagens == [
            "Atenção: a conta abcdef12 ficou com saldo negativo (-50.00)."
        ]

    def test_ignora_outros_eventos(self) -> None:
        notificador = NotificadorEmMemoria()
        NotificarSaldoNegativo(notificador)(lancado(-10))
        assert notificador.mensagens == []


class TestAlertarGastoAlto:

    def test_alerta_debito_acima_da_referencia(self) -> None:
        notificador = NotificadorEmMemoria()
        AlertarGastoAlto(notificador, 1000)(lancado(-4000))
        assert len(notificador.mensagens) == 1
        assert "Notebook" in notificador.mensagens[0]

    @pytest.mark.parametrize("valor", [-1000, -10, 5000])
    def test_nao_alerta(self, valor: float) -> None:
        notificador = NotificadorEmMemoria()
        AlertarGastoAlto(notificador, 1000)(lancado(valor))
        assert notificador.mensagens == []

    def test_referencia_invalida(self) -> None:
        with pytest.raises(ValueError):
            AlertarGastoAlto(NotificadorEmMemoria(), 0)
