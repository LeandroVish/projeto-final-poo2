# Sistema de Controle Financeiro Pessoal

Projeto final da disciplina de Programação Orientada a Objetos II.

O sistema controla contas, lançamentos (créditos e débitos), transferências e
extratos mensais. As regras ficam em um domínio protegido. As variações ficam
isoladas em contratos, e a criação de objetos é controlada por fábricas. O
código está dividido em três camadas, os dados persistem em SQLite e o sistema
reage a eventos de domínio por meio de um barramento.

> O documento de decisões, com as respostas às perguntas da entrega final, está em **[DECISOES.md](DECISOES.md)**.

O repositório também contém o exemplo de E-Commerce usado em aula (`ecommerce/`), que não faz parte do projeto.

## Como executar

Requer Python 3.10 ou mais novo. O sistema usa só a biblioteca padrão; o
`requirements.txt` traz apenas o `pytest`, para rodar os testes.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

| Comando | O que faz |
| --- | --- |
| `python main.py` | Menu de terminal; os dados ficam em `financeiro.db` |
| `python main.py web` | Página no navegador (http://127.0.0.1:8000), com as mesmas funções do menu |
| `python main.py cenario` | Cenário com dados fixos, que mostra o caminho de um lançamento até o último manipulador |
| `python main.py --banco outro.db` | Usa outro arquivo SQLite |
| `python main.py --memoria` | Roda sem persistência (útil para experimentar) |
| `pytest` | Roda todos os testes |

### Demonstrando a persistência

```bash
python main.py cenario     # 1ª vez: "Banco vazio: criando contas..."
python main.py cenario     # 2ª vez: "Contas encontradas no banco: os dados sobreviveram ao reinício."
```

Na segunda execução as contas, os lançamentos e a auditoria são lidos do
`financeiro.db`, e o cenário só acrescenta um lançamento. Para recomeçar do
zero, apague o arquivo `financeiro.db`.

## Estrutura

```
main.py                         ponto de entrada (python main.py)
financeiro/
├── dominio/                    regras de negócio puras — não importa nada das outras camadas
│   ├── conta.py                agregado raiz (conta + lançamentos)
│   ├── estados_da_conta.py     State: Ativa, Bloqueada, Encerrada          ← padrão do bônus
│   ├── politicas_de_limite.py  Strategy + Factory: regra de limite de débito
│   ├── lancamento.py, categoria.py, fechamento.py, extrato.py, conciliacao.py
│   ├── eventos.py              eventos de domínio (fatos imutáveis)
│   ├── repositorios.py         contrato RepositorioDeContas (DIP)
│   └── erros.py, identidade.py, periodo.py
├── aplicacao/                  casos de uso — depende só do domínio
│   ├── casos_de_uso.py         AbrirConta, RegistrarLancamento, TransferirEntreContas, ...
│   ├── manipuladores.py        reações a eventos (auditoria, saldo negativo, gasto alto)
│   ├── portas.py               contratos: barramento, notificador, auditoria, registro de falhas
│   ├── dtos.py                 o que sai dos casos de uso para a interface
│   └── erros.py                erros que a interface traduz
├── infraestrutura/             implementações concretas
│   ├── memoria.py              repositórios em memória
│   ├── sqlite/                 conexão + esquema, repositórios SQLite
│   ├── barramento.py           barramento síncrono com isolamento de falhas
│   ├── notificadores.py        console e memória
│   └── fabricas.py             Factory Method: família memória × família SQLite
├── composicao.py               RAIZ DE COMPOSIÇÃO (fora das camadas)
└── interface/                  pontos de entrada (fora das camadas, só chamam casos de uso)
    ├── menu.py                 menu de terminal
    ├── cenario.py              cenário com dados fixos
    ├── web.py                  servidor HTTP (biblioteca padrão) + API JSON
    └── static/                 página web: index.html, estilo.css, app.js
tests/sistema_financeiro/       testes do projeto
```

### Regra de dependência

```
interface ──▶ aplicacao ──▶ dominio ◀── infraestrutura
                  ▲                          │
                  └──────── (implementa portas)
composicao.py conhece todos e liga as peças
```

As setas são verificadas por `tests/sistema_financeiro/test_arquitetura.py`.

## Testes

| Arquivo | O que cobre |
| --- | --- |
| `test_conta.py`, `test_lancamento.py`, `test_categoria.py`, `test_fechamento.py`, `test_extrato.py`, `test_conciliacao.py`, `test_integracao.py` | Regras de domínio e invariantes |
| `test_estados_da_conta.py` | Padrão do bônus (State): transições válidas e inválidas |
| `test_politicas_de_limite.py` | Strategy e a fábrica de políticas |
| `test_eventos.py` | Eventos imutáveis e só com dados simples |
| `test_contrato_repositorios.py` | Suíte de contrato que roda contra memória **e** SQLite (contas, auditoria, falhas) |
| `test_persistencia_sqlite.py` | Sobrevivência a uma nova conexão e atomicidade |
| `test_casos_de_uso.py` | Casos de uso como publicadores (barramento espião), sucesso e erro |
| `test_manipuladores.py` | Cada manipulador isolado |
| `test_barramento_e_falhas.py` | Entrega por tipo, reação que falha (isolamento e registro), fluxo completo |
| `test_arquitetura.py` | Regras de dependência entre as camadas |
| `test_interface.py` | Menu, cenário e `main.py` rodando duas vezes com o mesmo banco |
| `test_interface_web.py` | Rotas da API, tradução de erros para HTTP (400/404/422) e servidor servindo a página |

## Convenção de valores

- valor **positivo** = crédito
- valor **negativo** = débito
- valor **zero** = inválido

A regra fica em `Lancamento` (`eh_credito()`, `eh_debito()`, `credito()`, `debito()`).
