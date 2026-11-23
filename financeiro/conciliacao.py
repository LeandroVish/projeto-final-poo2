from collections.abc import Sequence

from financeiro.lancamento import Lancamento


class Conciliacao:

    def __init__(
        self,
        debitos: Sequence[Lancamento],
        creditos: Sequence[Lancamento],
    ) -> None:
        self._debitos = self._copiar(debitos, deve_ser_debito=True)
        self._creditos = self._copiar(creditos, deve_ser_debito=False)

    def total_debitos(self) -> float:
        return float(sum(lancamento.debito() for lancamento in self._debitos))

    def total_creditos(self) -> float:
        return float(sum(lancamento.credito() for lancamento in self._creditos))

    def esta_conciliada(self) -> bool:
        return self.total_debitos() == self.total_creditos()

    def validar(self) -> None:
        if not self.esta_conciliada():
            raise ValueError(
                "Conciliação não confere: "
                f"débitos={self.total_debitos()} créditos={self.total_creditos()}"
            )

    def _copiar(
        self,
        lancamentos: Sequence[Lancamento],
        *,
        deve_ser_debito: bool,
    ) -> tuple[Lancamento, ...]:
        copiados = tuple(lancamentos)
        esperado = "débito" if deve_ser_debito else "crédito"
        for lancamento in copiados:
            if not isinstance(lancamento, Lancamento):
                raise ValueError("conciliação aceita apenas lançamentos")
            if deve_ser_debito and not lancamento.eh_debito():
                raise ValueError(f"lançamento não é um {esperado}")
            if not deve_ser_debito and not lancamento.eh_credito():
                raise ValueError(f"lançamento não é um {esperado}")
        return copiados
