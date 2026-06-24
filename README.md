# Simulador de Memória Virtual — Trabalho Grau B

Projeto desenvolvido em Python para a disciplina de **Análise e Aplicação de Sistemas Operacionais**, com o objetivo de simular o funcionamento de um sistema de memória virtual paginada.

O simulador demonstra como um processo acessa um endereço virtual, como a MMU realiza a tradução para endereço físico, como a tabela de páginas é consultada e como o sistema trata situações de **hit**, **page fault**, carregamento em frame livre e substituição de páginas usando **FIFO**.

---

## Objetivo do projeto

O objetivo do trabalho é aplicar conceitos fundamentais de gerenciamento de memória e processos leves por meio da implementação de um simulador de página virtual.

A proposta do simulador é representar, de forma didática, o fluxo básico de um sistema com memória virtual:

1. Um processo gera um endereço virtual.
2. A MMU identifica a página virtual e o offset.
3. A tabela de páginas do processo é consultada.
4. Se a página estiver presente, ocorre um hit.
5. Se a página não estiver presente, ocorre um page fault.
6. A página é carregada em um frame livre ou, caso a memória esteja cheia, uma página é substituída.
7. O endereço físico é calculado e o conteúdo acessado é exibido no terminal.

---

## Especificações simuladas

| Item                           | Valor utilizado |
| ------------------------------ | --------------: |
| Memória principal              |           64 KB |
| Memória virtual                |            1 MB |
| Tamanho da página              |            8 KB |
| Tamanho do frame               |            8 KB |
| Quantidade de frames físicos   |               8 |
| Quantidade de páginas virtuais |             128 |
| Processos leves                |       2 threads |
| Algoritmo de substituição      |            FIFO |

Esses valores foram definidos como constantes no código para deixar explícita a relação entre o enunciado e a implementação.

---

## Por que essa estrutura foi escolhida?

A implementação foi organizada em um único arquivo principal, `simulador_memoria_virtual.py`, para facilitar a execução, a leitura do código e a apresentação oral do projeto.

A escolha por Python foi feita porque a linguagem permite representar os conceitos de forma clara, sem exigir uma estrutura excessivamente complexa. Como o foco do trabalho é demonstrar o funcionamento da memória virtual, a prioridade foi deixar o fluxo do simulador fácil de acompanhar.

A modelagem foi feita com classes para representar os principais componentes do sistema:

| Componente            | Função no simulador                                                              |
| --------------------- | -------------------------------------------------------------------------------- |
| `Processo`            | Representa um processo com PID, nome, tamanho e tabela de páginas própria        |
| `EntradaTabelaPagina` | Guarda se uma página está presente e em qual frame ela está                      |
| `Frame`               | Representa uma posição da memória principal                                      |
| `MemoriaVirtual`      | Simula os blocos de dados da memória virtual                                     |
| `MemoriaPrincipal`    | Representa os 8 frames físicos da memória principal                              |
| `MMU`                 | Realiza tradução de endereços, consulta tabelas, trata page faults e aplica FIFO |
| `ProcessoLeve`        | Representa um processo leve executando como thread                               |

Essa estrutura deixa cada responsabilidade separada, mas mantém o projeto simples o suficiente para ser explicado em vídeo.

---

## Estruturas de dados utilizadas

O simulador utiliza estruturas simples, escolhidas por combinarem bem com o problema:

### Listas

As listas foram usadas para representar:

* os frames da memória principal;
* as entradas da tabela de páginas;
* a sequência de acessos do modo didático.

Essa escolha facilita o acesso por índice. Por exemplo, a página virtual pode ser usada diretamente como posição na tabela de páginas.

### Objetos/classes

As classes foram usadas para organizar os elementos do simulador de forma mais próxima dos conceitos de sistemas operacionais.

Em vez de tratar tudo como variáveis soltas, cada parte do sistema possui sua própria responsabilidade.

### Lock

O `threading.Lock` foi usado para proteger a MMU e a memória principal durante os acessos das threads.

Como dois processos leves acessam a mesma MMU e a mesma memória principal, o lock evita que duas threads alterem a tabela de páginas ou os frames ao mesmo tempo.

### FIFO

O FIFO foi escolhido como algoritmo de substituição de páginas.

A ideia do FIFO é simples: quando a memória principal está cheia, a página que entrou primeiro é a escolhida para sair.

Essa escolha foi adequada para o trabalho porque:

* é fácil de explicar;
* é previsível;
* permite visualizar claramente qual frame será substituído;
* atende ao requisito de implementar um algoritmo de substituição definido pelo aluno.

---

## Como a tradução de endereços funciona

Cada endereço virtual é dividido em duas partes:

```text
Página virtual + Offset
```

Como cada página tem 8 KB, ou seja, 8192 bytes, o simulador calcula:

```python
pagina = endereco_virtual // 8192
offset = endereco_virtual & 8191
```

Depois disso, a MMU consulta a tabela de páginas do processo.

Se a página estiver presente na memória principal, a tabela informa o frame físico correspondente. Então o endereço físico é calculado assim:

```python
endereco_fisico = frame * 8192 + offset
```

Ao final, o simulador mostra no terminal:

* processo;
* endereço virtual;
* página virtual;
* offset;
* hit ou page fault;
* frame físico;
* endereço físico;
* conteúdo acessado.

---

## Tratamento de page fault

Quando a página acessada não está presente na memória principal, ocorre uma falta de página.

O simulador trata esse caso em duas etapas:

### 1. Verificação de frame livre

Se houver frame livre, a página é carregada diretamente no primeiro frame disponível.

Depois disso:

* a tabela de páginas é atualizada;
* a página passa a ser marcada como presente;
* o frame correspondente é registrado.

### 2. Substituição com FIFO

Se não houver frame livre, a memória principal está cheia.

Nesse caso, o simulador aplica FIFO:

1. identifica o frame carregado há mais tempo;
2. remove a página antiga;
3. invalida a entrada antiga na tabela de páginas;
4. carrega a nova página no frame escolhido;
5. atualiza a tabela de páginas do novo processo.

---

## Simulação do conteúdo da memória virtual

O enunciado menciona o carregamento de um bloco de dados correspondente para a memória principal.

Neste projeto, esse bloco foi simulado de forma determinística pela classe `MemoriaVirtual`.

Isso significa que o conteúdo de uma página é gerado a partir do processo, da página e do offset. Assim, o simulador não depende de arquivos externos e ainda consegue demonstrar o carregamento de páginas e o acesso ao conteúdo.

A vantagem dessa abordagem é que a execução fica reproduzível: o mesmo processo, página e offset sempre geram o mesmo conteúdo.

---

## Modos de execução

O simulador possui quatro modos de execução.

### Modo didático

```bash
python3 simulador_memoria_virtual.py --modo didatico
```

Esse modo executa uma sequência fixa de acessos para demonstrar:

* page fault;
* carregamento em frame livre;
* hit;
* memória cheia;
* substituição FIFO;
* atualização da tabela de páginas;
* estatísticas finais.

É o modo principal para apresentação, porque mostra o funcionamento do simulador passo a passo.

### Modo threads

```bash
python3 simulador_memoria_virtual.py --modo threads --acessos 8 --seed 7
```

Esse modo executa dois processos leves como threads, acessando a mesma MMU e a mesma memória principal.

A semente (`--seed`) permite repetir os mesmos acessos em diferentes execuções.

### Modo ambos

```bash
python3 simulador_memoria_virtual.py --modo ambos --acessos 8 --seed 7
```

Executa o modo didático e, em seguida, o modo com threads.

### Modo testes

```bash
python3 simulador_memoria_virtual.py --modo testes
```

Executa testes internos para validar pontos importantes do simulador, como:

* valores de memória;
* quantidade de frames;
* quantidade de páginas;
* ocorrência de page fault;
* ocorrência de hit;
* substituição de páginas.

---

## Evidências de execução

A pasta `evidencias/` contém saídas geradas pelo terminal para comprovar o funcionamento do simulador.

Arquivos gerados:

```text
evidencias/
├── execucao_didatica.txt
├── execucao_threads.txt
└── testes.txt
```

Essas evidências mostram:

* configuração da memória;
* instruções geradas;
* page faults;
* hits;
* carregamentos em frames livres;
* substituições FIFO;
* tabelas de páginas;
* estado final da memória principal;
* estatísticas finais.

---

## Exemplos de saída

Durante a execução, o simulador exibe instruções no seguinte formato:

```text
[INSTRUÇÃO]
Processo: P1 - Processo-A
Endereço virtual gerado: 0x0205A
Página virtual: 1
Offset: 90
[HIT] Página 1 já está na memória principal.
[TRADUÇÃO] Endereço físico = frame 1 * 8192 + offset 90
[CONTEÚDO] Conteúdo acessado: 138 decimal / 0x8A hexadecimal
```

Em caso de page fault:

```text
[PAGE FAULT] Página 0 não está na memória principal.
[CARGA] Existe frame livre.
[CARGA] Página 0 será carregada no frame 0.
[TABELA] Tabela de páginas atualizada.
```

Em caso de substituição FIFO:

```text
[SUBSTITUIÇÃO FIFO] Memória principal cheia.
[SUBSTITUIÇÃO FIFO] Frame escolhido como vítima: 0.
[SUBSTITUIÇÃO FIFO] Removendo P1, página 0.
[TABELA] Página antiga invalidada.
[TABELA] Nova página carregada e tabela atualizada.
```

---

## Resultados observados

No modo didático, a execução foi planejada para mostrar todos os casos principais do simulador.

Resultado do modo didático:

| Métrica               |  Valor |
| --------------------- | -----: |
| Total de acessos      |     11 |
| Hits                  |      1 |
| Page faults           |     10 |
| Cargas em frame livre |      8 |
| Substituições FIFO    |      2 |
| Taxa de page fault    | 90.91% |

A taxa de page fault é alta de propósito, pois o modo didático foi montado para forçar carregamentos e substituições, facilitando a visualização do funcionamento interno da MMU.

Resultado do modo threads:

| Métrica               |  Valor |
| --------------------- | -----: |
| Total de acessos      |     16 |
| Hits                  |      3 |
| Page faults           |     13 |
| Cargas em frame livre |      8 |
| Substituições FIFO    |      5 |
| Taxa de page fault    | 81.25% |

---

## Organização do projeto

```text
simulador-memoria-virtual-gb/
├── simulador_memoria_virtual.py
├── README.md
├── .gitignore
└── evidencias/
    ├── execucao_didatica.txt
    ├── execucao_threads.txt
    └── testes.txt
```

---

## Como executar do zero

Clone o repositório:

```bash
git clone https://github.com/Lenzeira/simulador-memoria-virtual-gb.git
```

Entre na pasta:

```bash
cd simulador-memoria-virtual-gb
```

Execute o modo didático:

```bash
python3 simulador_memoria_virtual.py --modo didatico
```

Execute o modo com threads:

```bash
python3 simulador_memoria_virtual.py --modo threads --acessos 8 --seed 7
```

Execute os testes:

```bash
python3 simulador_memoria_virtual.py --modo testes
```

---

## Fechamento

O projeto implementa um simulador de memória virtual paginada com MMU, tabela de páginas, tradução de endereços, tratamento de page fault, carregamento em frames livres, substituição FIFO e processos leves.

A implementação busca equilibrar clareza, funcionamento correto e facilidade de demonstração, permitindo acompanhar no terminal cada etapa do acesso à memória.
