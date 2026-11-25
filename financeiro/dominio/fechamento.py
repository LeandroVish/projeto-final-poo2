from collections.abc import Sequence

from financeiro.dominio.erros import ErroDeDominio
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.periodo import validar_periodo


class Fechamento:
    """Consolida os lançamentos de um mês/ano."""

    def __init__(
        self,
        lancamentos: Sequence[Lancamento],
        mes: int,
        ano: int,
    ) -> None:
        validar_periodo(mes, ano)
        copiados = tuple(lancamentos)
        for lancamento in copiados:
            if not isinstance(lancamento, Lancamento):
                raise ErroDeDominio("fechamento aceita apenas lançamentos")
            if lancamento.data.month != mes or lancamento.data.year != ano:
                raise ErroDeDominio(f"lançamento fora do período {mes:02d}/{ano}")
        self._lancamentos = copiados
        self._mes = mes
        self._ano = ano

    @property
    def mes(self) -> int:
        return self._mes

    @property
    def ano(self) -> int:
        return self._ano

    @property
    def lancamentos(self) -> tuple[Lancamento, ...]:
        return self._lancamentos

    def quantidade(self) -> int:
        return len(self._lancamentos)

    def total_creditos(self) -> float:
        return round(float(sum(l.credito() for l in self._lancamentos)), 2)

    def total_debitos(self) -> float:
        return round(float(sum(l.debito() for l in self._lancamentos)), 2)

    def saldo(self) -> float:
        return round(self.total_creditos() - self.total_debitos(), 2)
