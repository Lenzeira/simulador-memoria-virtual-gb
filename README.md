# Simulador de Memória Virtual — Trabalho GB

Projeto desenvolvido em Python para a disciplina de Análise e Aplicação de Sistemas Operacionais.

## Objetivo

O objetivo do projeto é simular o funcionamento de um sistema de memória virtual paginada, com MMU, tabela de páginas, tradução de endereços virtuais para físicos, tratamento de falta de página e substituição de páginas.

## Especificações do sistema

| Item | Valor |
|---|---:|
| Memória principal | 64 KB |
| Memória virtual | 1 MB |
| Tamanho da página | 8 KB |
| Tamanho do frame | 8 KB |
| Frames físicos | 8 |
| Páginas virtuais | 128 |
| Processos leves | 2 threads |
| Algoritmo de substituição | FIFO |

## Arquivo principal

```bash
simulador_memoria_virtual.py
