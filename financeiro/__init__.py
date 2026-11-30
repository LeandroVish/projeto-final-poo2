"""Sistema de Controle Financeiro Pessoal.

Camadas:
    dominio/         regras de negócio puras (não importa nada das outras camadas)
    aplicacao/       casos de uso, portas e manipuladores de eventos
    infraestrutura/  implementações concretas (memória, SQLite, barramento, notificadores)

Fora das camadas:
    composicao.py    raiz de composição: o único lugar que conhece todas as peças
    interface/       pontos de entrada (menu de terminal, cenário fixo e página web)
"""
