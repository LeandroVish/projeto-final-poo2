from financeiro.dominio.erros import ErroDeDominio


class Categoria:
    """Objeto de valor: duas categorias com o mesmo nome são a mesma categoria."""

    def __init__(self, nome: str) -> None:
        if not isinstance(nome, str):
            raise ErroDeDominio("nome da categoria deve ser texto")
        nome_limpo = nome.strip()
        if not nome_limpo:
            raise ErroDeDominio("nome da categoria não pode ser vazio")
        self._nome = nome_limpo

    @property
    def nome(self) -> str:
        return self._nome

    def __eq__(self, outro: object) -> bool:
        return isinstance(outro, Categoria) and outro.nome == self._nome

    def __hash__(self) -> int:
        return hash(self._nome)

    def __repr__(self) -> str:
        return f"Categoria({self._nome!r})"
