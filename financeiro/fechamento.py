from collections.abc import Sequence

from financeiro.lancamento import Lancamento


class Fechamento:

    def __init__(
        self,
        lancamentos: Sequence[Lancamento],
        mes: int,
        ano: int,
    ) -> None:
        if not isinstance(mes, int) or isinstance(mes, bool) or not 1 <= mes <= 12:
            raise ValueError("mês deve estar entre 1 e 12")
        if not isinstance(ano, int) or isinstance(ano, bool) or ano < 1:
            raise ValueError("ano deve ser positivo")
        copiados = tuple(lancamentos)
        for lancamento in copiados:
            if not isinstance(lancamento, Lancamento):
                raise ValueError("fechamento aceita apenas lançamentos")
            if lancamento.data.month != mes or lancamento.data.year != ano:
                raise ValueError(
                    f"lançamento fora do período {mes:02d}/{ano}"
                )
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
        return float(sum(lancamento.credito() for lancamento in self._lancamentos))

    def total_debitos(self) -> float:
        return float(sum(lancamento.debito() for lancamento in self._lancamentos))

    def saldo(self) -> float:
        return self.total_creditos() - self.total_debitos()
