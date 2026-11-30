# Documento de decisões

Este documento responde às perguntas da entrega final e registra as decisões
tomadas ao longo do projeto. Os trechos de código citados estão em `financeiro/`.

---

## 1. Quais padrões foram usados e para qual problema?

| Padrão | Onde | A dor antes dele |
| --- | --- | --- |
| **Strategy** | `dominio/politicas_de_limite.py` (`SemChequeEspecial`, `ChequeEspecial`, `TetoPorLancamento`) | A regra "este débito cabe na conta?" muda de conta para conta. A `Conta` das primeiras partes não tinha limite nenhum (aceitava qualquer débito). Colocar essa regra direto nela exigiria um `if tipo == ...` em `registrar`, e cada tipo novo de conta obrigaria a mexer em código que já funcionava. Agora a `Conta` só pergunta `politica.permite(saldo, valor)`. Um tipo novo é uma classe nova. |
| **Factory** (fábrica simples) | `FabricaDePoliticaDeLimite` | A política chega de dois lugares como texto: a interface (o usuário escolhe "cheque especial, 500") e o banco (colunas `politica_tipo`, `politica_parametro`). Sem a fábrica, o mapeamento texto → objeto estaria duplicado no caso de uso e no repositório SQLite, e os dois poderiam divergir. |
| **Factory Method** | `infraestrutura/fabricas.py` (`FabricaEmMemoria`, `FabricaSQLite`) | Repositório de contas, auditoria e registro de falhas precisam vir da mesma "família" (os três em memória ou os três no mesmo arquivo SQLite, com a mesma conexão). Sem a fábrica, a raiz de composição teria `if sqlite: ... else: ...` para cada objeto, e daria para misturar famílias por engano. |
| **Injeção de dependências + Raiz de composição** | Construtores dos casos de uso e `composicao.py` | Se os casos de uso criassem o próprio repositório, não daria para testá-los sem banco nem trocar a implementação. Agora recebem tudo pelo construtor, e só `composicao.py` conhece as classes concretas. |
| **Repository** | `dominio/repositorios.py` (contrato) + `infraestrutura/memoria.py` e `infraestrutura/sqlite/contas.py` | O domínio precisava ser salvo sem saber como. Com o contrato no domínio e as implementações na infraestrutura, a dependência aponta para dentro (DIP). |
| **Observer / barramento de eventos** | `aplicacao/portas.py` (`BarramentoDeEventos`), `infraestrutura/barramento.py`, `aplicacao/manipuladores.py` | Sem ele, `RegistrarLancamento` teria de gravar auditoria, avisar saldo negativo e avisar gasto alto. Cada reação nova seria mais uma linha e mais uma dependência no caso de uso. Agora o domínio anuncia o fato, e quem tiver interesse reage. O caso de uso não conhece os manipuladores. |
| **State** (padrão do bônus) | `dominio/estados_da_conta.py` | Ver a seção 10. |

Outras decisões de modelagem que vieram dos módulos anteriores:

- **`Fechamento` copia a coleção e referencia os lançamentos.** A lista recebida
  vira uma `tuple`, então mexer na lista original não afeta o fechamento. Os
  `Lancamento` em si são imutáveis, então copiar cada um seria custo sem ganho.
- **`Conciliacao` é uma classe própria**, não um método de `Fechamento`: tem
  dados e regra próprios (débitos = créditos). Hoje é usada pela transferência
  para garantir que a saída e a entrada se anulam.
- **O saldo não é guardado, é calculado** (`saldo_inicial + soma dos lançamentos`).
  Assim a invariante "saldo = soma dos lançamentos" não tem como quebrar, nem
  em memória nem no banco.

## 2. Quais padrões foram considerados e recusados?

| Padrão | Por que não |
| --- | --- |
| **Singleton** | Para o barramento e a conexão. Recusado: esconderia a dependência (qualquer classe poderia buscar a instância global), e os testes precisariam "resetar" estado global. A raiz de composição já cria uma instância só e a entrega a quem precisa. |
| **Decorator** | Para adicionar log ou cache em volta do repositório. Hoje não existe essa dor: o log de falhas fica no barramento, e o volume de dados é pequeno. Seria indireção sem problema para resolver. |
| **Chain of Responsibility** | Para as validações de um lançamento (estado → limite → duplicidade). São só três verificações, em ordem fixa, e cada uma já mora no objeto certo (estado, política, conta). Uma corrente de handlers espalharia essa regra por mais classes. |
| **Command com handler** | Os casos de uso já são "um objeto por operação" com `executar(...)`. Transformar os parâmetros em objetos de comando só valeria a pena com fila, desfazer ou reprocessamento, e o sistema não tem nada disso. |
| **Builder** | A criação mais complexa (`Conta` reconstruída do banco) tem poucos parâmetros, e a fábrica de políticas já resolve a parte variável. |
| **Unit of Work** | Seria a forma "completa" de agrupar gravações. Como o agregado `Conta` já leva os lançamentos e `salvar_varias` resolve a transferência numa transação, o ganho seria pequeno para o tamanho do projeto. |
| **ORM (SQLAlchemy)** | Ver a seção 6. |

## 3. Que fatos o sistema anuncia? Os eventos carregam objetos ou identificadores?

Eventos em `dominio/eventos.py`, todos `@dataclass(frozen=True)` e nomeados no passado:

| Evento | Quando | Quem reage |
| --- | --- | --- |
| `ContaAberta` | Conta criada pelo caso de uso (não na reconstrução do banco) | Auditoria |
| `LancamentoRegistrado` | Todo crédito ou débito aceito (inclusive os da transferência) | Auditoria, `AlertarGastoAlto` |
| `SaldoFicouNegativo` | Só quando o saldo **cruza** o zero para baixo | Auditoria, `NotificarSaldoNegativo` |
| `ContaBloqueada`, `ContaDesbloqueada`, `ContaEncerrada` | Mudanças de estado | Auditoria |

**Por que esses e não outros?** Anuncio o que mudou de verdade e que alguém
fora da conta pode querer saber. Não existe evento para leituras (extrato,
listagem), porque elas não mudam nada. Também não existe evento para operações
recusadas, porque elas não aconteceram. Um lançamento recusado não é um fato.
`SaldoFicouNegativo` só dispara na passagem pelo zero. Se disparasse a cada
débito com saldo negativo, viraria ruído e o aviso perderia valor.

**Objetos ou identificadores?** Identificadores e valores simples (`str`,
`float`, `date`). O teste `test_eventos_carregam_apenas_dados_simples` garante
isso. Motivos:

1. um manipulador não consegue alterar a `Conta` por engano;
2. o evento continua verdadeiro depois: é uma foto do momento, não uma
   referência a um objeto que pode mudar;
3. o evento pode ser serializado sem conversão (ver a seção 8).

**Quem publica?** O domínio *registra* o evento (`Conta._eventos`). O caso de
uso *publica*, e só depois de salvar (`_salvar_e_publicar`). Se a gravação
falhar, nenhum evento sai, e ninguém é avisado de algo que não ficou gravado.

## 4. Se uma reação a um evento falha, o que acontece?

**Decisão: isolar, não propagar.** (`infraestrutura/barramento.py`)

- Cada manipulador roda dentro de `try/except`. Se um falha, os seguintes
  continuam recebendo o evento.
- O caso de uso **não** recebe a exceção. A operação de negócio (o lançamento)
  já foi gravada e é verdadeira. Uma reação secundária (um e-mail, um alerta)
  que falhou não pode desfazer um fato nem mostrar ao usuário um "erro" sobre
  algo que deu certo.

**Como a falha é vista por alguém?**

1. É registrada como `FalhaDeReacao` (evento, manipulador, erro, horário) no
   `RegistroDeFalhas`. No SQLite fica na tabela `falhas_de_reacao` e sobrevive
   ao reinício.
2. Aparece no menu, na opção **10 – Ver falhas de reações**.
3. Sai no log como `WARNING`.

Se até o registro da falha falhar (disco cheio, por exemplo), o barramento
loga e segue. Testes: `TestFalhaDeReacao` em `test_barramento_e_falhas.py`.

O custo dessa decisão é que, hoje, uma reação que falhou não é refeita
automaticamente: fica registrada para alguém ver. Reprocessar seria o próximo
passo (ver a seção 9).

## 5. O que precisa ser atômico? Está dentro de uma única operação?

| Operação | Por que precisa ser atômica | Como está garantido |
| --- | --- | --- |
| Registrar um lançamento | A linha em `lancamentos` e o estado da conta em `contas` precisam mudar juntos | `RepositorioDeContasSQLite.salvar` grava a conta e os lançamentos dentro de um único `with conexao:` (uma transação) |
| Transferir entre contas | Débito na origem e crédito no destino: ou os dois, ou nenhum | O domínio valida as duas pontas (`Conciliacao` + as duas contas aceitando) **antes** de gravar, e `salvar_varias([origem, destino])` grava as duas na mesma transação |
| Mudança de estado + evento | O estado precisa estar gravado antes de alguém ser avisado | Eventos só são publicados depois do `salvar` |

Os testes de `test_persistencia_sqlite.py` usam um *trigger* que força erro no
meio da gravação. Eles provam que nada fica pela metade: nem a primeira conta
de uma transferência, nem uma conta sem os seus lançamentos.

**O que não está na mesma transação:** a auditoria e o registro de falhas.
Eles são gravados pelos manipuladores, depois do commit da operação principal.
É intencional (ver a seção 4): a auditoria é uma reação, não parte da regra.

## 6. O que não está persistido? Quando valeria usar um ORM?

**Persistido:** contas (nome, saldo inicial, estado, política de limite),
lançamentos, auditoria e falhas de reação.

**Não persistido:**

- **Eventos pendentes**: entre o commit e a publicação, eles vivem só em memória.
  Se o processo morrer nesse intervalo, a auditoria e as notificações daquele
  fato se perdem. Para ser completo, seria preciso gravar os eventos na mesma
  transação da operação (padrão *Outbox*) e publicá-los a partir dessa tabela.
- **Notificações enviadas**: hoje só aparecem no console.
- **Configuração** (o valor de "gasto alto" é uma constante em `composicao.py`).
- **Categorias como cadastro**: a categoria é só o nome gravado no lançamento.
  Para renomear uma categoria em todos os lançamentos, ela precisaria de uma
  tabela própria.

**ORM:** o mapeamento manual cabe em um arquivo (`sqlite/contas.py`) com duas
tabelas e um agregado. Um ORM passaria a valer quando:

- houver vários agregados com relacionamentos (categorias, orçamentos,
  usuários), e o SQL manual começar a se repetir;
- for preciso migrar o esquema com segurança (Alembic);
- for preciso trocar o SQLite por PostgreSQL sem reescrever o SQL.

Mesmo assim, o ORM ficaria dentro de `infraestrutura/`, atrás do mesmo
`RepositorioDeContas`. As classes do domínio não virariam modelos do ORM.

## 7. Qual interface foi escolhida e por quê?

**Menu de terminal** (`interface/menu.py`), um **cenário fixo**
(`interface/cenario.py`) e uma **página web simples** (`interface/web.py` +
`interface/static/`), escolhidos pelo `main.py` (`python main.py`,
`python main.py cenario` e `python main.py web`).

- O menu permite usar o sistema de verdade (abrir contas, lançar, transferir,
  bloquear, ver o extrato, a auditoria e as falhas) sem instalar nada além do Python.
- O cenário existe para a demonstração: mostra em uma execução o caminho de um
  lançamento até o último manipulador, e rodar duas vezes prova a persistência.
- A página web foi adicionada depois, como um jeito mais confortável de testar.
  Ela é deliberadamente simples: HTML, CSS e JavaScript puros, sem framework, e
  o servidor usa o `http.server` da biblioteca padrão. Assim continua não sendo
  preciso instalar nada. Não usei FastAPI ou Flask porque não acrescentariam
  nada às decisões avaliadas.

Todas as interfaces só importam `financeiro.aplicacao` (verificado por
`test_interface_so_conhece_a_aplicacao`). Elas recebem os casos de uso prontos
e traduzem os erros para a sua linguagem:

| Erro | Terminal | Web (HTTP) |
| --- | --- | --- |
| `ContaNaoEncontrada` | "Não foi possível concluir: ..." | 404 |
| `ErroDeNegocio` (regra recusou) | "Não foi possível concluir: ..." | 422 |
| Erro de digitação / JSON inválido | "Entrada inválida: ..." | 400 |

O programa não cai por causa de um erro.

**A página web confirmou a previsão desta seção.** Antes ela dizia que, para
ter uma API, bastaria um arquivo novo na interface com as rotas chamando os
mesmos `CasosDeUso`, e que domínio, aplicação e infraestrutura não mudariam.
Foi exatamente o que aconteceu: entraram `interface/web.py`, a pasta
`interface/static/` e uma opção no `main.py`. Nenhum arquivo de `dominio/`,
`aplicacao/`, `infraestrutura/` ou `composicao.py` foi alterado. Os DTOs, que
já eram dataclasses simples, viraram JSON com `dataclasses.asdict`.

Um detalhe técnico: o servidor atende uma requisição por vez (`HTTPServer`, e
não `ThreadingHTTPServer`), porque a conexão SQLite é criada numa thread e o
`sqlite3` não permite usá-la em outra. Para uma interface de uso pessoal isso
não é limitação.

## 8. E se o sistema passasse a usar mensageria de verdade (fila externa)?

**Mudariam:**

- `infraestrutura/`: um novo `BarramentoRabbitMQ` (ou Kafka, SQS...)
  implementando `BarramentoDeEventos`, com a serialização dos eventos para JSON;
- `composicao.py`: trocar `BarramentoEmMemoria` pelo novo barramento;
- um novo processo *consumidor* (outro ponto de entrada) que lê a fila e chama
  os manipuladores;
- se a garantia de entrega importar, uma tabela *outbox* no SQLite (ver a seção 6).

**Não mudariam:**

- `dominio/` (eventos, conta, estados, políticas);
- `aplicacao/casos_de_uso.py`: continua chamando `barramento.publicar(evento)`;
- `aplicacao/manipuladores.py`: continuam recebendo um evento e reagindo;
- a interface.

Isso funciona porque o barramento é uma porta (contrato na aplicação), e os
eventos já carregam só dados simples.

A política de falha mudaria de lugar: em vez de `try/except` no publicador,
a fila faria novas tentativas e, depois de N falhas, mandaria a mensagem para
uma *dead-letter queue*.

## 9. O que eu mudaria se começasse de novo?

- **Usaria `Decimal` em vez de `float`** para dinheiro. Hoje os totais usam
  `round(..., 2)` para evitar o problema clássico de `0.1 + 0.2`. Com `Decimal`
  esse cuidado sumiria, mas teria sido mais fácil adotar desde o capítulo 4.
- **Pensaria no ciclo de vida da `Conta` desde o início.** Ela nasceu só com
  `creditar` e `debitar`, e o refactor para estados + lançamentos mudou a API
  dela (os testes antigos tiveram que ser adaptados). Teria custado menos
  antes.
- **Outbox para os eventos**, para não perder reações se o processo cair entre
  o commit e a publicação.
- **Separar leitura e escrita do extrato.** Hoje o extrato carrega a conta
  inteira com todos os lançamentos. Com muitos dados, uma consulta SQL direta
  por mês seria melhor.

## 10. Padrão do bônus: State

### A dor real

Bloquear e encerrar conta trazem regras que dependem do estado. Implementadas
direto na `Conta`, sem o padrão, elas ficariam assim:

```python
def registrar(self, lancamento):
    if self._estado == "encerrada":
        raise ErroDeDominio("conta encerrada não aceita lançamentos")
    if self._estado == "bloqueada" and lancamento.eh_debito():
        raise ErroDeDominio("conta bloqueada não aceita débitos")
    ...

def bloquear(self, motivo):
    if self._estado != "ativa":
        raise ErroDeDominio(...)
    ...

def desbloquear(self):
    if self._estado != "bloqueada":
        ...

def encerrar(self):
    if self._estado == "encerrada":
        ...
    if self.saldo != 0:
        ...
```

Problemas concretos dessa versão:

- a mesma pergunta ("em que estado estou?") se repete em **quatro métodos**;
- as transições válidas não ficam visíveis em nenhum lugar: para saber se
  "bloqueada → encerrada" era permitido, é preciso ler todos os `if`;
- acrescentar um estado (por exemplo, "em análise") exigiria tocar em todos os
  métodos da `Conta`, com chance de esquecer um.

### Como ficou

`dominio/estados_da_conta.py` tem uma classe por estado (`Ativa`, `Bloqueada`,
`Encerrada`) que herda de `EstadoDaConta`. A base recusa todas as operações
por padrão, e cada estado sobrescreve só o que permite. A `Conta` delega:

```python
def registrar(self, lancamento):
    self._validar_novo(lancamento)
    self._estado.registrar(self, lancamento)
```

Assim, o que cada estado aceita está em um só lugar:

| Estado | registrar crédito | registrar débito | bloquear | desbloquear | encerrar |
| --- | --- | --- | --- | --- | --- |
| Ativa | ✔ | ✔ (sujeito à política) | ✔ → Bloqueada | ✘ | ✔ se saldo = 0 → Encerrada |
| Bloqueada | ✔ | ✘ | ✘ | ✔ → Ativa | ✔ se saldo = 0 → Encerrada |
| Encerrada | ✘ | ✘ | ✘ | ✘ | ✘ |

A transição é feita por `conta._transicionar(novo_estado, evento)`, que troca
o estado e já registra o evento de domínio correspondente. Isso liga o State
aos eventos do módulo 6.

**Persistência:** cada estado tem um `nome`. O repositório SQLite grava o nome
e reconstrói com `EstadoDaConta.a_partir_do_nome`. A suíte de contrato verifica
que uma conta bloqueada volta do banco bloqueada.

**Testes:** `tests/sistema_financeiro/test_estados_da_conta.py` cobre todas as
transições válidas, todas as inválidas (incluindo o estado final), as regras de
cada estado e a reconstrução pelo nome.

### O que pesquisei

- GAMMA, E. et al. *Padrões de Projeto: soluções reutilizáveis de software orientado a objetos* (GoF), capítulo do padrão State.
- Refactoring.Guru, "State": <https://refactoring.guru/pt-br/design-patterns/state>
- FOWLER, M. *Refatoração*, refatoração "Substituir condicional por polimorfismo".
- Documentação do Python sobre `abc` (classes abstratas).

### O que adaptei ao meu caso

- No GoF o *Context* (`Conta`) costuma expor um `set_state` público. Aqui
  `_transicionar` é protegido e só os estados o chamam: ninguém de fora
  consegue pular para "encerrada" sem passar pela regra do saldo zero.
- Os estados **não guardam dados**. São objetos sem atributos, comparados pelo
  nome (`__eq__`). Por isso podem ser recriados a partir do banco sem problema.
- Em vez de cada estado lançar erro em todas as operações que não suporta, a
  classe base já recusa tudo, e cada estado só sobrescreve o que permite.
  Menos código repetido, e um estado novo nasce "seguro": não permite nada até
  dizer o contrário.
- A regra de limite continua na política (Strategy), não no estado. O estado
  decide *se* a conta aceita débitos; a política decide *quanto*. São dois eixos
  de variação diferentes, e misturá-los faria cada estado conhecer cada política.

### O custo

- **Mais classes:** quatro (a base e três estados) no lugar de uma string e
  alguns `if`.
- **Mais indireção:** para entender `conta.registrar`, é preciso abrir o estado
  atual. Quem lê o código pela primeira vez precisa conhecer o padrão.
- **Acoplamento de mão dupla:** os estados chamam métodos protegidos da `Conta`
  (`_aplicar`, `_transicionar`). Aceitei isso porque estado e conta são do
  mesmo módulo de domínio e evoluem juntos.
- **Persistência:** precisei de `a_partir_do_nome` para converter o texto do
  banco de volta em objeto.

### Por que State e não outro da lista

- **Chain of Responsibility** foi o principal candidato descartado. Daria para
  montar uma corrente "verifica encerrada → verifica bloqueada → verifica limite".
  Mas a dor não era a *sequência* de validações. Era que *as regras mudam
  conforme o estado* e que as *transições* precisavam ser explícitas. A corrente
  esconderia as transições, e eu ainda precisaria de algum lugar para dizer
  "bloqueada pode ir para ativa".
- **Command com handler** não resolveria a dor: mudaria como a operação é
  pedida, mas os `if` de estado continuariam dentro da conta.
- **Decorator** (uma `ContaBloqueada` que embrulha a conta) foi considerado e
  descartado: a conta *muda* de estado durante a vida, e trocar o embrulho
  exigiria que todos que têm referência à conta passassem a usar o objeto novo.
