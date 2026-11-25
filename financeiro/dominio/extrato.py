from collections.abc import Sequence

from financeiro.dominio.erros import ErroDeDominio
from financeiro.dominio.fechamento import Fechamento
from financeiro.dominio.periodo import validar_periodo


class Extrato:
    """Resume um período a partir dos fechamentos correspondentes."""

    def __init__(
        self,
        mes: int,
        ano: int,
        fechamentos: Sequence[Fechamento] = (),
    ) -> None:
        validar_periodo(mes, ano)
        copiados = tuple(fechamentos)
        for fechamento in copiados:
            if not isinstance(fechamento, Fechamento):
                raise ErroDeDominio("extrato aceita apenas fechamentos")
        self._mes = mes
        self._ano = ano
        self._fechamentos = tuple(
            f for f in copiados if f.mes == mes and f.ano == ano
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
        return sum(f.quantidade() for f in self._fechamentos)

    def total_debitos(self) -> float:
        return round(float(sum(f.total_debitos() for f in self._fechamentos)), 2)

    def total_creditos(self) -> float:
        return round(float(sum(f.total_creditos() for f in self._fechamentos)), 2)

    def saldo_final(self) -> float:
        return round(self.total_creditos() - self.total_debitos(), 2)
