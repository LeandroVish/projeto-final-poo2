"""Ponto de entrada do Sistema de Controle Financeiro.

Exemplos:
    python main.py                      # menu de terminal, dados em financeiro.db
    python main.py cenario              # cenário fixo (rode duas vezes para ver a persistência)
    python main.py web                  # página no navegador (http://127.0.0.1:8000)
    python main.py --banco outro.db     # escolhe o arquivo SQLite
    python main.py --memoria            # sem persistência (tudo some ao sair)
"""

import argparse
import logging

from financeiro.composicao import montar_sistema
from financeiro.interface.cenario import executar_cenario
from financeiro.interface.menu import MenuTerminal
from financeiro.interface.web import executar_servidor

BANCO_PADRAO = "financeiro.db"


def criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Controle Financeiro Pessoal")
    parser.add_argument(
        "modo",
        nargs="?",
        choices=("menu", "cenario", "web"),
        default="menu",
        help="menu interativo (padrão), cenário com dados fixos ou página web",
    )
    parser.add_argument("--porta", type=int, default=8000, help="porta da página web (padrão: %(default)s)")
    parser.add_argument("--sem-navegador", action="store_true", help="no modo web, não abre o navegador")
    destino = parser.add_mutually_exclusive_group()
    destino.add_argument("--banco", default=BANCO_PADRAO, help="arquivo SQLite (padrão: %(default)s)")
    destino.add_argument("--memoria", action="store_true", help="não persiste nada")
    return parser


def main(argv: list[str] | None = None) -> None:
    args = criar_parser().parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="[%(levelname)s] %(message)s")
    with montar_sistema(None if args.memoria else args.banco) as sistema:
        if args.modo == "cenario":
            executar_cenario(sistema.casos_de_uso)
        elif args.modo == "web":
            executar_servidor(sistema.casos_de_uso, args.porta, not args.sem_navegador)
        else:
            MenuTerminal(sistema.casos_de_uso).executar()


if __name__ == "__main__":
    main()
