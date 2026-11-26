import dataclasses
from datetime import date, datetime

import pytest

from financeiro.dominio.eventos import ContaAberta, EventoDeDominio, LancamentoRegistrado


def test_eventos_sao_imutaveis() -> None:
    evento = ContaAberta("id-1", "Nubank", 0.0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        evento.nome_conta = "Outro"  # type: ignore[misc]


def test_evento_tem_nome_e_momento() -> None:
    evento = LancamentoRegistrado("c", "l", "Salário", 10.0, date(2026, 3, 1), "Salário")
    assert evento.nome == "LancamentoRegistrado"
    assert evento.ocorrido_em is not None
    assert isinstance(evento, EventoDeDominio)


def test_eventos_carregam_apenas_dados_simples() -> None:
    """Decisão: eventos levam identificadores e valores, nunca entidades do domínio."""
    simples = (str, int, float, date, datetime)
    for classe in EventoDeDominio.__subclasses__():
        for campo in dataclasses.fields(classe):
            assert campo.type in simples, (classe.__name__, campo.name, campo.type)
