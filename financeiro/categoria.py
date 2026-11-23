class Categoria:

    def __init__(self, nome: str) -> None:
        if not isinstance(nome, str):
            raise ValueError("nome da categoria deve ser texto")
        nome_limpo = nome.strip()
        if not nome_limpo:
            raise ValueError("nome da categoria não pode ser vazio")
        self._nome = nome_limpo

    @property
    def nome(self) -> str:
        return self._nome
