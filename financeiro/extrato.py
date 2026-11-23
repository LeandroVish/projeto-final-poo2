from collections.abc import Sequence

from financeiro.fechamento import Fechamento


class Extrato:

    def __init__(
        self,
        mes: int,
        ano: int,
        fechamentos: Sequence[Fechamento] = (),
    ) -> None:
        if not isinstance(mes, int) or isinstance(mes, bool) or not 1 <= mes <= 12:
            raise ValueError("mês deve estar entre 1 e 12")
        if not isinstance(ano, int) or isinstance(ano, bool) or ano < 1:
            raise ValueError("ano deve ser positivo")
        copiados = tuple(fechamentos)
        for fechamento in copiados:
            if not isinstance(fechamento, Fechamento):
                raise ValueError("extrato aceita apenas fechamentos")
        self._mes = mes
        self._ano = ano
        self._fechamentos = tuple(
            fechamento
            for fechamento in copiados
            if fechamento.mes == mes and fechamento.ano == ano
        )

    @property
    def mes(self) -> int:
        return self._mes

    @property
    def ano(self) -> int:
        return self._ano

    @property
    def fechamentos(self) -> tuple[Fechamento, ...]:
        return self._fechamentos

    def total_lancamentos(self) -> int:
        return sum(fechamento.quantidade() for fechamento in self._fechamentos)

    def total_debitos(self) -> float:
        return float(sum(fechamento.total_debitos() for fechamento in self._fechamentos))

    def total_creditos(self) -> float:
        return float(sum(fechamento.total_creditos() for fechamento in self._fechamentos))

    def saldo_final(self) -> float:
        return self.total_creditos() - self.total_debitos()
