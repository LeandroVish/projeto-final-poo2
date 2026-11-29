"""Cenário fixo: mostra o caminho de lançamentos pelo sistema, do caso de uso ao último manipulador.

Rodar duas vezes com o mesmo banco demonstra a persistência: na segunda vez as
contas já existem (vêm do SQLite) e o cenário só acrescenta um lançamento.
"""

from collections.abc import Callable
from datetime import date

from financeiro.aplicacao.casos_de_uso import CasosDeUso
from financeiro.aplicacao.erros import ErroDeNegocio
from financeiro.interface.formatacao import linha_conta, texto_extrato


def executar_cenario(casos: CasosDeUso, saida: Callable[[str], None] = print) -> None:
    contas = {c.nome: c for c in casos.listar_contas.executar()}

    if "Nubank" not in contas:
        saida(">> Banco vazio: criando contas e lançamentos de março/2026.")
        nubank = casos.abrir_conta.executar("Nubank", 0, "cheque_especial", 500)
        carteira = casos.abrir_conta.executar("Carteira", 100)
        registrar = casos.registrar_lancamento.executar
        registrar(nubank.id, "Salário", 5000, date(2026, 3, 5), "Salário")
        registrar(nubank.id, "Aluguel", -1500, date(2026, 3, 8), "Moradia")
        registrar(nubank.id, "Mercado", -500, date(2026, 3, 12), "Alimentação")
        registrar(nubank.id, "Freelance", 800, date(2026, 3, 20), "Salário")
        casos.transferir.executar(nubank.id, carteira.id, 200, date(2026, 3, 22))
        registrar(nubank.id, "Notebook novo", -4000, date(2026, 3, 25), "Eletrônicos")

        saida(">> Tentando um débito na carteira que ela não comporta:")
        try:
            registrar(carteira.id, "Jantar", -1000, date(2026, 3, 26), "Lazer")
        except ErroDeNegocio as erro:
            saida(f"   recusado: {erro}")

        saida(">> Bloqueando a carteira e tentando gastar:")
        casos.bloquear_conta.executar(carteira.id, "cartão perdido")
        try:
            registrar(carteira.id, "Café", -10, date(2026, 3, 27), "Alimentação")
        except ErroDeNegocio as erro:
            saida(f"   recusado: {erro}")
        casos.desbloquear_conta.executar(carteira.id)
    else:
        saida(">> Contas encontradas no banco: os dados sobreviveram ao reinício.")
        nubank = contas["Nubank"]
        casos.registrar_lancamento.executar(
            nubank.id, "Cafezinho", -5, date(2026, 3, 28), "Alimentação"
        )
        saida(">> Acrescentado um cafezinho de R$ 5,00 em 28/03/2026.")

    saida("\n>> Contas:")
    for indice, conta in enumerate(casos.listar_contas.executar(), start=1):
        saida(linha_conta(indice, conta))

    saida("")
    for linha in texto_extrato(casos.consultar_extrato.executar(nubank.id, 3, 2026)):
        saida(linha)

    registros = casos.consultar_auditoria.executar()
    saida(f"\n>> Auditoria: {len(registros)} eventos registrados. Últimos 5:")
    for r in registros[-5:]:
        saida(f"   {r.evento:<20} {r.detalhe}")
