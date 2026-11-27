"""Dados que saem dos casos de uso. A interface só vê isto, nunca as entidades."""

from dataclasses import dataclass
from datetime import date

from financeiro.dominio.conta import Conta
from financeiro.dominio.extrato import Extrato
from financeiro.dominio.lancamento import Lancamento


@dataclass(frozen=True)
class LancamentoDTO:
    id: str
    descricao: str
    valor: float
    data: date
    categoria: str

    @classmethod
    def de(cls, lancamento: Lancamento) -> "LancamentoDTO":
        return cls(
            lancamento.id,
            lancamento.descricao,
            lancamento.valor,
            lancamento.data,
            lancamento.categoria.nome,
        )


@dataclass(frozen=True)
class ContaDTO:
    id: str
    nome: str
    saldo: float
    estado: str
    politica: str
    quantidade_lancamentos: int

    @classmethod
    def de(cls, conta: Conta) -> "ContaDTO":
        return cls(
            conta.id,
            conta.nome,
            conta.saldo,
            conta.estado.nome,
            conta.politica.descricao(),
            len(conta.lancamentos),
        )


@dataclass(frozen=True)
class ExtratoDTO:
    conta_id: str
    nome_conta: str
    mes: int
    ano: int
    quantidade: int
    creditos: float
    debitos: float
    saldo_do_periodo: float
    lancamentos: tuple[LancamentoDTO, ...]

    @classmethod
    def de(cls, conta: Conta, extrato: Extrato) -> "ExtratoDTO":
        lancamentos = tuple(
            LancamentoDTO.de(l)
            for fechamento in extrato.fechamentos
            for l in fechamento.lancamentos
        )
        return cls(
            conta.id,
            conta.nome,
            extrato.mes,
            extrato.ano,
            extrato.total_lancamentos(),
            extrato.total_creditos(),
            extrato.total_debitos(),
            extrato.saldo_final(),
            lancamentos,
        )
