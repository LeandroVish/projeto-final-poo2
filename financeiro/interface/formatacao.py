from financeiro.aplicacao.dtos import ContaDTO, ExtratoDTO


def moeda(valor: float) -> str:
    texto = f"{abs(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"-R$ {texto}" if valor < 0 else f"R$ {texto}"


def linha_conta(indice: int, conta: ContaDTO) -> str:
    return (
        f"  [{indice}] {conta.nome:<15} saldo {moeda(conta.saldo):>14}  "
        f"({conta.estado}, {conta.politica}, {conta.quantidade_lancamentos} lançamentos)"
    )


def texto_extrato(extrato: ExtratoDTO) -> list[str]:
    linhas = [f"Extrato de {extrato.nome_conta} — {extrato.mes:02d}/{extrato.ano}"]
    if not extrato.lancamentos:
        linhas.append("  (sem movimentação no período)")
    for l in extrato.lancamentos:
        linhas.append(
            f"  {l.data.strftime('%d/%m/%Y')}  {l.descricao:<30} {l.categoria:<15} {moeda(l.valor):>14}"
        )
    linhas.append(
        f"  Créditos: {moeda(extrato.creditos)} | Débitos: {moeda(extrato.debitos)} | "
        f"Saldo do período: {moeda(extrato.saldo_do_periodo)}"
    )
    return linhas
