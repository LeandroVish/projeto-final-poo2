from financeiro.dominio.erros import ErroDeDominio


def validar_periodo(mes: int, ano: int) -> None:
    if not isinstance(mes, int) or isinstance(mes, bool) or not 1 <= mes <= 12:
        raise ErroDeDominio("mês deve estar entre 1 e 12")
    if not isinstance(ano, int) or isinstance(ano, bool) or ano < 1:
        raise ErroDeDominio("ano deve ser positivo")
