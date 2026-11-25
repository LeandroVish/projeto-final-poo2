from collections.abc import Sequence

from financeiro.dominio.erros import ErroDeDominio
from financeiro.dominio.lancamento import Lancamento


class Conciliacao:
    """Verifica se o total de débitos é igual ao total de créditos."""

    def __init__(
        self,
        debitos: Sequence[Lancamento],
        creditos: Sequence[Lancamento],
    ) -> None:
        self._debitos = self._copiar(debitos, deve_ser_debito=True)
        self._creditos = self._copiar(creditos, deve_ser_debito=False)

    def total_debitos(self) -> float:
        return round(float(sum(l.debito() for l in self._debitos)), 2)

    def total_creditos(self) -> float:
        return round(float(sum(l.credito() for l in self._creditos)), 2)

    def esta_conciliada(self) -> bool:
        return self.total_debitos() == self.total_creditos()

    def validar(self) -> None:
        if not self.esta_conciliada():
            raise ErroDeDominio(
                "Conciliação não confere: "
                f"débitos={self.total_debitos()} créditos={self.total_creditos()}"
            )

    @staticmethod
    def _copiar(
        lancamentos: Sequence[Lancamento],
        *,
        deve_ser_debito: bool,
    ) -> tuple[Lancamento, ...]:
        copiados = tuple(lancamentos)
        esperado = "débito" if deve_ser_debito else "crédito"
        for lancamento in copiados:
            if not isinstance(lancamento, Lancamento):
                raise ErroDeDominio("conciliação aceita apenas lançamentos")
            if deve_ser_debito and not lancamento.eh_debito():
                raise ErroDeDominio(f"lançamento não é um {esperado}")
            if not deve_ser_debito and not lancamento.eh_credito():
                raise ErroDeDominio(f"lançamento não é um {esperado}")
        return copiados
