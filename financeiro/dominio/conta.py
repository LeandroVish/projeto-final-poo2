from __future__ import annotations

from collections.abc import Iterable

from financeiro.dominio.erros import ErroDeDominio, LimiteExcedido
from financeiro.dominio.estados_da_conta import Ativa, EstadoDaConta
from financeiro.dominio.eventos import (
    ContaAberta,
    EventoDeDominio,
    LancamentoRegistrado,
    SaldoFicouNegativo,
)
from financeiro.dominio.extrato import Extrato
from financeiro.dominio.fechamento import Fechamento
from financeiro.dominio.identidade import novo_id, validar_id
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.periodo import validar_periodo
from financeiro.dominio.politicas_de_limite import PoliticaDeLimite, SemChequeEspecial


class Conta:
    """Agregado raiz: a conta e os seus lançamentos.

    Invariantes:
      - nome não vazio, saldo inicial numérico;
      - o saldo é sempre saldo_inicial + soma dos lançamentos (não é guardado à parte);
      - todo lançamento passa pelo estado atual (State) e pela política de limite (Strategy);
      - um lançamento não entra duas vezes.
    """

    def __init__(
        self,
        nome: str,
        saldo_inicial: float = 0.0,
        politica: PoliticaDeLimite | None = None,
        *,
        id: str | None = None,
        estado: EstadoDaConta | None = None,
        lancamentos: Iterable[Lancamento] = (),
    ) -> None:
        if not isinstance(nome, str):
            raise ErroDeDominio("nome da conta deve ser texto")
        nome_limpo = nome.strip()
        if not nome_limpo:
            raise ErroDeDominio("nome da conta não pode ser vazio")
        if isinstance(saldo_inicial, bool) or not isinstance(saldo_inicial, (int, float)):
            raise ErroDeDominio("saldo inicial deve ser numérico")
        if politica is not None and not isinstance(politica, PoliticaDeLimite):
            raise ErroDeDominio("política de limite inválida")
        if estado is not None and not isinstance(estado, EstadoDaConta):
            raise ErroDeDominio("estado da conta inválido")

        self._id = novo_id() if id is None else validar_id(id)
        self._nome = nome_limpo
        self._saldo_inicial = float(saldo_inicial)
        self._politica = politica or SemChequeEspecial()
        self._estado = estado or Ativa()
        self._lancamentos: list[Lancamento] = []
        self._eventos: list[EventoDeDominio] = []
        for lancamento in lancamentos:
            self._validar_novo(lancamento)
            self._lancamentos.append(lancamento)

    @classmethod
    def abrir(
        cls,
        nome: str,
        saldo_inicial: float = 0.0,
        politica: PoliticaDeLimite | None = None,
    ) -> Conta:
        """Cria uma conta nova e anuncia o fato. O construtor é usado para reconstruir."""
        conta = cls(nome, saldo_inicial, politica)
        conta._eventos.append(ContaAberta(conta.id, conta.nome, conta.saldo_inicial))
        return conta

    # ---------- leitura ----------

    @property
    def id(self) -> str:
        return self._id

    @property
    def nome(self) -> str:
        return self._nome

    @property
    def saldo_inicial(self) -> float:
        return self._saldo_inicial

    @property
    def saldo(self) -> float:
        return round(self._saldo_inicial + sum(l.valor for l in self._lancamentos), 2)

    @property
    def politica(self) -> PoliticaDeLimite:
        return self._politica

    @property
    def estado(self) -> EstadoDaConta:
        return self._estado

    @property
    def lancamentos(self) -> tuple[Lancamento, ...]:
        return tuple(self._lancamentos)

    def lancamentos_do_periodo(self, mes: int, ano: int) -> tuple[Lancamento, ...]:
        validar_periodo(mes, ano)
        return tuple(
            l for l in self._lancamentos if l.data.month == mes and l.data.year == ano
        )

    def fechamento(self, mes: int, ano: int) -> Fechamento:
        return Fechamento(self.lancamentos_do_periodo(mes, ano), mes, ano)

    def extrato(self, mes: int, ano: int) -> Extrato:
        return Extrato(mes, ano, [self.fechamento(mes, ano)])

    # ---------- comportamento (delegado ao estado) ----------

    def registrar(self, lancamento: Lancamento) -> None:
        self._validar_novo(lancamento)
        self._estado.registrar(self, lancamento)

    def bloquear(self, motivo: str) -> None:
        self._estado.bloquear(self, motivo)

    def desbloquear(self) -> None:
        self._estado.desbloquear(self)

    def encerrar(self) -> None:
        self._estado.encerrar(self)

    # ---------- eventos ----------

    def recolher_eventos(self) -> list[EventoDeDominio]:
        eventos, self._eventos = self._eventos, []
        return eventos

    # ---------- usados apenas pelos estados ----------

    def _aplicar(self, lancamento: Lancamento) -> None:
        if lancamento.eh_debito() and not self._politica.permite(
            self.saldo, lancamento.debito()
        ):
            raise LimiteExcedido(
                f"débito de {lancamento.debito():.2f} não permitido "
                f"({self._politica.descricao()}, saldo atual {self.saldo:.2f})"
            )
        saldo_antes = self.saldo
        self._lancamentos.append(lancamento)
        self._eventos.append(
            LancamentoRegistrado(
                conta_id=self._id,
                lancamento_id=lancamento.id,
                descricao=lancamento.descricao,
                valor=lancamento.valor,
                data=lancamento.data,
                categoria=lancamento.categoria.nome,
            )
        )
        if saldo_antes >= 0 > self.saldo:
            self._eventos.append(SaldoFicouNegativo(self._id, self.saldo))

    def _transicionar(self, novo_estado: EstadoDaConta, evento: EventoDeDominio) -> None:
        self._estado = novo_estado
        self._eventos.append(evento)

    def _validar_novo(self, lancamento: Lancamento) -> None:
        if not isinstance(lancamento, Lancamento):
            raise ErroDeDominio("é necessário um lançamento")
        if any(l.id == lancamento.id for l in self._lancamentos):
            raise ErroDeDominio("lançamento já registrado nesta conta")

    def __repr__(self) -> str:
        return f"Conta({self._nome!r}, saldo={self.saldo}, estado={self._estado.nome})"
