from datetime import date, datetime

from financeiro.categoria import Categoria


class Lancamento:

    def __init__(
        self,
        descricao: str,
        valor: float,
        data: date,
        categoria: Categoria,
    ) -> None:
        if not isinstance(descricao, str):
            raise ValueError("descrição deve ser texto")
        descricao_limpa = descricao.strip()
        if not descricao_limpa:
            raise ValueError("descrição não pode ser vazia")
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise ValueError("valor deve ser numérico")
        if valor == 0:
            raise ValueError("valor não pode ser zero")
        if not isinstance(data, date) or isinstance(data, datetime):
            raise ValueError("data deve ser um objeto date")
        if not isinstance(categoria, Categoria):
            raise ValueError("categoria inválida")
        self._descricao = descricao_limpa
        self._valor = float(valor)
        self._data = data
        self._categoria = categoria

    @property
    def descricao(self) -> str:
        return self._descricao

    @property
    def valor(self) -> float:
        return self._valor

    @property
    def data(self) -> date:
        return self._data

    @property
    def categoria(self) -> Categoria:
        return self._categoria

    def eh_credito(self) -> bool:
        return self._valor > 0

    def eh_debito(self) -> bool:
        return self._valor < 0

    def credito(self) -> float:
        return self._valor if self.eh_credito() else 0.0

    def debito(self) -> float:
        return abs(self._valor) if self.eh_debito() else 0.0
