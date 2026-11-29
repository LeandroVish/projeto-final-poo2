"""Interface: menu e cenário só usam casos de uso; erros viram mensagens; main.py persiste."""

from collections.abc import Iterator
from pathlib import Path

import pytest

import main
from financeiro.composicao import montar_sistema
from financeiro.infraestrutura.notificadores import NotificadorEmMemoria
from financeiro.interface.cenario import executar_cenario
from financeiro.interface.formatacao import moeda
from financeiro.interface.menu import MenuTerminal


class Terminal:
    def __init__(self, respostas: list[str]) -> None:
        self._respostas: Iterator[str] = iter(respostas)
        self.linhas: list[str] = []

    def entrada(self, _pergunta: str) -> str:
        try:
            return next(self._respostas)
        except StopIteration:
            raise EOFError from None

    def saida(self, texto: str) -> None:
        self.linhas.append(texto)

    @property
    def texto(self) -> str:
        return "\n".join(self.linhas)


@pytest.fixture
def casos():
    with montar_sistema(None, NotificadorEmMemoria()) as sistema:
        yield sistema.casos_de_uso


def rodar(casos, respostas: list[str]) -> Terminal:
    terminal = Terminal(respostas)
    MenuTerminal(casos, terminal.entrada, terminal.saida).executar()
    return terminal


def test_moeda() -> None:
    assert moeda(1234.5) == "R$ 1.234,50"
    assert moeda(-10) == "-R$ 10,00"


class TestMenu:

    def test_abrir_conta_lancar_e_ver_extrato(self, casos) -> None:
        terminal = rodar(casos, [
            "1", "Nubank", "1.000,50", "2", "300",
            "3", "1", "Mercado", "-200", "10/03/2026", "Alimentação",
            "5", "1", "3", "2026",
            "0",
        ])
        assert "Conta 'Nubank' aberta com saldo R$ 1.000,50." in terminal.texto
        assert "Lançamento registrado." in terminal.texto
        assert "Mercado" in terminal.texto
        assert "Débitos: R$ 200,00" in terminal.texto
        assert casos.listar_contas.executar()[0].saldo == 800.5
        assert terminal.linhas[-1] == "Até logo!"

    def test_erro_de_negocio_vira_mensagem(self, casos) -> None:
        casos.abrir_conta.executar("Carteira", 10)
        terminal = rodar(casos, ["3", "1", "Jantar", "-100", "", "Lazer", "0"])
        assert "Não foi possível concluir: débito de 100.00 não permitido" in terminal.texto
        assert casos.listar_contas.executar()[0].saldo == 10

    def test_transicao_invalida_vira_mensagem(self, casos) -> None:
        casos.abrir_conta.executar("Carteira", 10)
        terminal = rodar(casos, ["8", "1", "0"])
        assert "Não foi possível concluir: só é possível encerrar conta com saldo zero" in terminal.texto

    @pytest.mark.parametrize(
        "respostas, mensagem",
        [
            (["1", "Nubank", "dez", "0"], "'dez' não é um número"),
            (["3", "0"], "não há contas cadastradas"),
            (["99", "0"], "Opção inválida."),
        ],
    )
    def test_erros_de_digitacao(self, casos, respostas, mensagem) -> None:
        assert mensagem in rodar(casos, respostas).texto

    def test_data_invalida(self, casos) -> None:
        casos.abrir_conta.executar("Nubank", 10)
        terminal = rodar(casos, ["3", "1", "X", "5", "31/02/2026", "0"])
        assert "não é uma data" in terminal.texto

    def test_transferir_bloquear_auditoria_e_falhas(self, casos) -> None:
        casos.abrir_conta.executar("A", 100)
        casos.abrir_conta.executar("B", 0)
        terminal = rodar(casos, [
            "4", "1", "2", "30", "01/03/2026",
            "6", "2", "perda",
            "7", "2",
            "2", "9", "10", "0",
        ])
        texto = terminal.texto
        assert "Transferência de R$ 30,00 concluída." in texto
        assert "Conta bloqueada." in texto
        assert "Conta desbloqueada." in texto
        assert "ContaBloqueada" in texto
        assert "Nenhuma reação falhou." in texto

    def test_fim_da_entrada_encerra_sem_erro(self, casos) -> None:
        rodar(casos, [])


class TestCenario:

    def test_cenario_em_memoria(self, casos) -> None:
        linhas: list[str] = []
        executar_cenario(casos, linhas.append)
        texto = "\n".join(linhas)
        assert "Banco vazio" in texto
        assert "recusado: conta bloqueada não aceita débitos" in texto
        assert "Saldo do período: -R$ 400,00" in texto


class TestMain:

    def test_rodar_duas_vezes_mostra_dados_persistidos(self, tmp_path: Path, capsys) -> None:
        banco = str(tmp_path / "demo.db")
        main.main(["cenario", "--banco", banco])
        primeira = capsys.readouterr().out
        main.main(["cenario", "--banco", banco])
        segunda = capsys.readouterr().out
        assert "Banco vazio" in primeira
        assert "os dados sobreviveram ao reinício" in segunda
        assert "Cafezinho" in segunda

    def test_modo_memoria_nao_persiste(self, capsys) -> None:
        main.main(["cenario", "--memoria"])
        main.main(["cenario", "--memoria"])
        saida = capsys.readouterr().out
        assert saida.count("Banco vazio") == 2
