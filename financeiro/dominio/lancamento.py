from datetime import date, datetime

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.erros import ErroDeDominio
from financeiro.dominio.identidade import novo_id, validar_id


class Lancamento:
    """Movimentação financeira. Imutável depois de criada.

    Convenção: valor positivo = crédito, valor negativo = débito, zero = inválido.
    """

    def __init__(
        self,
        descricao: str,
        valor: float,
        data: date,
        categoria: Categoria,
        *,
        id: str | None = None,
    ) -> None:
        if not isinstance(descricao, str):
            raise ErroDeDominio("descrição deve ser texto")
        descricao_limpa = descricao.strip()
        if not descricao_limpa:
            raise ErroDeDominio("descrição não pode ser vazia")
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise ErroDeDominio("valor deve ser numérico")
        if valor == 0:
            raise ErroDeDominio("valor não pode ser zero")
        if not isinstance(data, date) or isinstance(data, datetime):
            raise ErroDeDominio("data deve ser um objeto date")
        if not isinstance(categoria, Categoria):
            raise ErroDeDominio("categoria inválida")
        self._id = novo_id() if id is None else validar_id(id)
        self._descricao = descricao_limpa
        self._valor = float(valor)
        self._data = data
        self._categoria = categoria

    @property
    def id(self) -> str:
        return self._id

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

    def __repr__(self) -> str:
        return f"Lancamento({self._descricao!r}, {self._valor}, {self._data})"
