# Sistema de Controle Financeiro Pessoal

Projeto individual da disciplina de Programação Orientada a Objetos II: um domínio financeiro simples, com objetos ricos, invariantes e testes automatizados. Não há banco de dados, API nem interface gráfica.

O repositório também contém o exemplo de E-Commerce usado em aula (`ecommerce/`). Este README descreve o sistema financeiro (`financeiro/`).

## Estrutura

| Classe | Responsabilidade |
| --- | --- |
| `Conta` | Representa uma conta (nome e saldo) e aplica créditos, débitos e lançamentos. |
| `Categoria` | Classifica lançamentos (alimentação, salário, moradia, etc.). |
| `Lancamento` | Movimentação imutável após criada: descrição, valor, data e categoria. |
| `Fechamento` | Consolida os lançamentos de um mês/ano e calcula créditos, débitos e saldo. |
| `Conciliacao` | Verifica se o total de débitos é igual ao total de créditos. |
| `Extrato` | Resume o período (mês/ano) a partir dos fechamentos correspondentes. |

```
financeiro/          domínio financeiro
tests/               testes do financeiro e do e-commerce
```

## Decisões de projeto

### Fechamento: cópia ou referência?

A **coleção** recebida é copiada defensivamente (`tuple(...)`). Alterar a lista original depois da criação não muda o fechamento, e a propriedade `lancamentos` devolve uma sequência somente leitura.

Os **objetos** `Lancamento` são referenciados, não clonados. Um lançamento é tratado como imutável depois de criado (sem setters). Copiar a lista já protege o fechamento; copiar cada lançamento seria custo sem ganho de encapsulamento.

O fechamento também identifica o período (`mes` e `ano`). Lançamentos com data fora desse mês/ano são rejeitados. O extrato usa essa identidade para considerar só os fechamentos do período pedido; fechamentos de outro mês não entram no resumo.

### Conciliacao: classe própria

`Conciliacao` é uma classe própria, não um método de `Fechamento`.

A conciliação tem dados próprios (dois conjuntos de lançamentos), regra própria (débito = crédito) e pode evoluir sem misturar essa invariante no fechamento do período. O fechamento continua coeso: consolidar movimentações de um mês/ano.

### Ausência de lançamentos e conciliação inválida

- **Período vazio** (fechamento ou extrato sem movimentação): não é erro. Quantidade, créditos, débitos e saldo valem `0`.
- **Conciliação sem lançamentos**: também é válida, porque `0 == 0`.
- **Conciliação que não bate**: `validar()` lança `ValueError` informando os totais de débitos e de créditos. `esta_conciliada()` apenas responde com booleano, sem lançar exceção.
- Estados claramente inválidos (nome vazio, valor zero, mês fora de 1–12, lançamento fora do período do fechamento) também usam `ValueError`.

## Convenção de valores

A regra fica em `Lancamento` (`eh_credito()`, `eh_debito()`, `credito()`, `debito()`). O restante do domínio não compara `valor > 0` por conta própria.

- valor **positivo** = crédito
- valor **negativo** = débito (o valor absoluto entra no total de débitos)
- valor **zero** = inválido

Exemplo: salário `+5000`, aluguel `-1500`, mercado `-500`, freelance `+800` → créditos `5800`, débitos `2000`, saldo `3800`.

## Como executar

```bash
python -m venv .venv
```

Linux / macOS:

```bash
source .venv/bin/activate
```

Windows:

```bash
.venv\Scripts\activate
```

```bash
pip install -r requirements.txt
pytest
```

Execute os comandos na raiz do repositório. `pytest` coleta os testes de `financeiro` e os do e-commerce já existentes.
