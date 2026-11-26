"""Strategy (política de limite) e a Factory que cria as políticas."""

import pytest

from financeiro.dominio.erros import ErroDeDominio
from financeiro.dominio.politicas_de_limite import (
    ChequeEspecial,
    FabricaDePoliticaDeLimite,
    PoliticaDeLimite,
    SemChequeEspecial,
    TetoPorLancamento,
)


class TestPoliticas:

    def test_sem_cheque_especial(self) -> None:
        politica = SemChequeEspecial()
        assert politica.permite(100, 100)
        assert not politica.permite(100, 100.01)

    def test_cheque_especial(self) -> None:
        politica = ChequeEspecial(500)
        assert politica.permite(0, 500)
        assert not politica.permite(0, 500.01)

    def test_teto_por_lancamento_ignora_saldo(self) -> None:
        politica = TetoPorLancamento(300)
        assert politica.permite(-1000, 300)
        assert not politica.permite(10_000, 301)

    @pytest.mark.parametrize("classe", [ChequeEspecial, TetoPorLancamento])
    @pytest.mark.parametrize("valor", [0, -1, True, "10"])
    def test_parametro_invalido(self, classe: type, valor: object) -> None:
        with pytest.raises(ErroDeDominio):
            classe(valor)


class TestFabrica:

    @pytest.mark.parametrize(
        "tipo, parametro, esperado",
        [
            ("sem_cheque_especial", 0, SemChequeEspecial()),
            ("cheque_especial", 500, ChequeEspecial(500)),
            ("teto_por_lancamento", 200, TetoPorLancamento(200)),
        ],
    )
    def test_cria_cada_tipo(self, tipo: str, parametro: float, esperado: PoliticaDeLimite) -> None:
        politica = FabricaDePoliticaDeLimite.criar(tipo, parametro)
        assert politica == esperado
        assert politica.tipo == tipo

    def test_tipo_desconhecido(self) -> None:
        with pytest.raises(ErroDeDominio, match="desconhecida"):
            FabricaDePoliticaDeLimite.criar("ilimitado")

    def test_ida_e_volta_pelo_tipo_e_parametro(self) -> None:
        for tipo in FabricaDePoliticaDeLimite.tipos_disponiveis():
            original = FabricaDePoliticaDeLimite.criar(tipo, 123)
            assert FabricaDePoliticaDeLimite.criar(original.tipo, original.parametro) == original
