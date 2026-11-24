class ErroDeDominio(ValueError):
    """Uma regra de negócio foi violada.

    Herda de ValueError para manter a compatibilidade com o código e os
    testes das primeiras partes do projeto.
    """


class OperacaoNaoPermitida(ErroDeDominio):
    """A operação não é válida no estado atual da conta."""


class LimiteExcedido(ErroDeDominio):
    """O débito ultrapassa o que a política de limite da conta permite."""
