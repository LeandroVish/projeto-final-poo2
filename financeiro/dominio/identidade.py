from uuid import uuid4


def novo_id() -> str:
    return uuid4().hex


def validar_id(valor: object) -> str:
    from financeiro.dominio.erros import ErroDeDominio

    if not isinstance(valor, str) or not valor.strip():
        raise ErroDeDominio("identificador inválido")
    return valor
