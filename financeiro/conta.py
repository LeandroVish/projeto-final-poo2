from financeiro.lancamento import Lancamento


class Conta:

    def __init__(self, nome: str, saldo: float = 0.0) -> None:
        if not isinstance(nome, str):
            raise ValueError("nome da conta deve ser texto")
        nome_limpo = nome.strip()
        if not nome_limpo:
            raise ValueError("nome da conta não pode ser vazio")
        if isinstance(saldo, bool) or not isinstance(saldo, (int, float)):
            raise ValueError("saldo deve ser numérico")
        self._nome = nome_limpo
        self._saldo = float(saldo)

    @property
    def nome(self) -> str:
        return self._nome

    @property
    def saldo(self) -> float:
        return self._saldo

    def creditar(self, valor: float) -> None:
        self._saldo += self._valor_positivo(valor, "crédito")

    def debitar(self, valor: float) -> None:
        self._saldo -= self._valor_positivo(valor, "débito")

    def aplicar(self, lancamento: Lancamento) -> None:
        if not isinstance(lancamento, Lancamento):
            raise ValueError("é necessário um lançamento")
        self._saldo += lancamento.valor

    def _valor_positivo(self, valor: float, operacao: str) -> float:
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise ValueError(f"valor do {operacao} deve ser numérico")
        if valor <= 0:
            raise ValueError(f"valor do {operacao} deve ser positivo")
        return float(valor)
