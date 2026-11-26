"""Strategy: a regra que decide se um débito cabe na conta varia por conta.

Antes, essa regra era um `if tipo == ...` dentro de Conta. Cada tipo novo de
conta obrigava a mexer em Conta. Agora cada regra é um objeto com o mesmo
contrato, e a Conta só pergunta `politica.permite(...)`.
"""

from abc import ABC, abstractmethod
from collections.abc import Callable

from financeiro.dominio.erros import ErroDeDominio


class PoliticaDeLimite(ABC):
    tipo: str = ""

    @abstractmethod
    def permite(self, saldo_atual: float, valor_debito: float) -> bool:
        """Responde se um débito de `valor_debito` (positivo) pode ser feito."""

    @property
    def parametro(self) -> float:
        return 0.0

    @abstractmethod
    def descricao(self) -> str: ...

    def __eq__(self, outro: object) -> bool:
        return (
            isinstance(outro, PoliticaDeLimite)
            and outro.tipo == self.tipo
            and outro.parametro == self.parametro
        )

    def __hash__(self) -> int:
        return hash((self.tipo, self.parametro))


class SemChequeEspecial(PoliticaDeLimite):
    tipo = "sem_cheque_especial"

    def permite(self, saldo_atual: float, valor_debito: float) -> bool:
        return saldo_atual - valor_debito >= 0

    def descricao(self) -> str:
        return "sem cheque especial"


class ChequeEspecial(PoliticaDeLimite):
    tipo = "cheque_especial"

    def __init__(self, limite: float) -> None:
        if isinstance(limite, bool) or not isinstance(limite, (int, float)) or limite <= 0:
            raise ErroDeDominio("limite do cheque especial deve ser positivo")
        self._limite = float(limite)

    @property
    def parametro(self) -> float:
        return self._limite

    def permite(self, saldo_atual: float, valor_debito: float) -> bool:
        return saldo_atual - valor_debito >= -self._limite

    def descricao(self) -> str:
        return f"cheque especial de {self._limite:.2f}"


class TetoPorLancamento(PoliticaDeLimite):
    """Conta de controle de gastos: nenhum débito isolado passa do teto.

    Pode ficar negativa (é uma conta de acompanhamento, como um cartão).
    """

    tipo = "teto_por_lancamento"

    def __init__(self, teto: float) -> None:
        if isinstance(teto, bool) or not isinstance(teto, (int, float)) or teto <= 0:
            raise ErroDeDominio("teto por lançamento deve ser positivo")
        self._teto = float(teto)

    @property
    def parametro(self) -> float:
        return self._teto

    def permite(self, saldo_atual: float, valor_debito: float) -> bool:
        return valor_debito <= self._teto

    def descricao(self) -> str:
        return f"teto de {self._teto:.2f} por lançamento"


class FabricaDePoliticaDeLimite:
    """Factory: o único lugar que sabe transformar (tipo, parâmetro) em uma política.

    Quem usa: o caso de uso AbrirConta (entrada vinda da interface) e o
    repositório SQLite (reconstrução a partir das colunas da tabela).
    """

    _construtores: dict[str, Callable[[float], PoliticaDeLimite]] = {
        SemChequeEspecial.tipo: lambda _parametro: SemChequeEspecial(),
        ChequeEspecial.tipo: ChequeEspecial,
        TetoPorLancamento.tipo: TetoPorLancamento,
    }

    @classmethod
    def criar(cls, tipo: str, parametro: float = 0.0) -> PoliticaDeLimite:
        construtor = cls._construtores.get(tipo)
        if construtor is None:
            disponiveis = ", ".join(cls.tipos_disponiveis())
            raise ErroDeDominio(
                f"política de limite desconhecida: {tipo!r} (disponíveis: {disponiveis})"
            )
        return construtor(parametro)

    @classmethod
    def tipos_disponiveis(cls) -> tuple[str, ...]:
        return tuple(cls._construtores)
