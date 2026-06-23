"""
Simulador de Memória Virtual - Trabalho GB
Disciplina: Análise e Aplicação de Sistemas Operacionais

Implementação original em Python.

O simulador atende aos pontos principais do enunciado:
- memória principal de 64 KB;
- memória virtual de 1 MB;
- páginas e frames de 8 KB;
- 8 frames na memória principal;
- 128 páginas na memória virtual;
- no mínimo 2 processos leves;
- MMU com tabela de páginas;
- tradução de endereço virtual para físico;
- detecção de page fault;
- carregamento em frame livre;
- substituição de página usando FIFO.
"""

import argparse
import random
import threading
import time
from dataclasses import dataclass, field


# ============================================================
# CONSTANTES DO SISTEMA
# ============================================================

KB = 1024

TAMANHO_MEMORIA_PRINCIPAL = 64 * KB
TAMANHO_MEMORIA_VIRTUAL = 1 * 1024 * KB
TAMANHO_PAGINA = 8 * KB

NUM_FRAMES = TAMANHO_MEMORIA_PRINCIPAL // TAMANHO_PAGINA
NUM_PAGINAS = TAMANHO_MEMORIA_VIRTUAL // TAMANHO_PAGINA

MASCARA_OFFSET = TAMANHO_PAGINA - 1


# ============================================================
# ESTRUTURAS BÁSICAS
# ============================================================

@dataclass
class EntradaTabelaPagina:
    presente: bool = False
    frame: int = -1


@dataclass
class Frame:
    numero: int
    ocupado: bool = False
    processo_id: int = -1
    pagina: int = -1
    dados: bytearray = field(default_factory=lambda: bytearray(TAMANHO_PAGINA))
    instante_carga: int = 0
    ultimo_acesso: int = 0


class Processo:
    """
    Representa um processo leve.

    Cada processo possui:
    - PID;
    - nome;
    - tamanho em bytes;
    - tabela de páginas própria.
    """

    def __init__(self, pid, nome, tamanho_bytes):
        self.pid = pid
        self.nome = nome

        if tamanho_bytes < 1:
            tamanho_bytes = 1

        if tamanho_bytes > TAMANHO_MEMORIA_VIRTUAL:
            tamanho_bytes = TAMANHO_MEMORIA_VIRTUAL

        self.tamanho_bytes = tamanho_bytes

        self.tabela_paginas = []

        for _ in range(NUM_PAGINAS):
            self.tabela_paginas.append(EntradaTabelaPagina())

    def quantidade_paginas_usadas(self):
        return (self.tamanho_bytes + TAMANHO_PAGINA - 1) // TAMANHO_PAGINA


# ============================================================
# MEMÓRIA VIRTUAL
# ============================================================

class MemoriaVirtual:
    """
    Simula a memória virtual.

    O enunciado fala em copiar o bloco correspondente para a memória principal.
    Aqui o conteúdo da página é gerado de forma determinística, sem depender
    de arquivos externos.

    Isso significa que o mesmo processo, página e offset sempre geram
    o mesmo conteúdo.
    """

    def gerar_bloco_pagina(self, processo_id, pagina):
        bloco = bytearray(TAMANHO_PAGINA)

        for offset in range(TAMANHO_PAGINA):
            bloco[offset] = (processo_id * 31 + pagina * 17 + offset) % 256

        return bloco


# ============================================================
# MEMÓRIA PRINCIPAL
# ============================================================

class MemoriaPrincipal:
    """
    Memória principal de 64 KB dividida em 8 frames de 8 KB.
    """

    def __init__(self):
        self.frames = []

        for i in range(NUM_FRAMES):
            self.frames.append(Frame(numero=i))

    def buscar_frame_livre(self):
        for frame in self.frames:
            if not frame.ocupado:
                return frame.numero

        return -1

    def carregar_pagina(self, frame_numero, processo_id, pagina, dados, relogio):
        frame = self.frames[frame_numero]

        frame.ocupado = True
        frame.processo_id = processo_id
        frame.pagina = pagina
        frame.dados = dados
        frame.instante_carga = relogio
        frame.ultimo_acesso = relogio

    def ler_conteudo(self, frame_numero, offset):
        return self.frames[frame_numero].dados[offset]

    def imprimir_estado(self):
        print()
        print("ESTADO DA MEMÓRIA PRINCIPAL")
        print("-" * 70)
        print(f"{'Frame':<8}{'Status':<12}{'Processo':<12}{'Página':<10}{'Carga':<10}{'Último':<10}")
        print("-" * 70)

        for frame in self.frames:
            if frame.ocupado:
                print(
                    f"{frame.numero:<8}"
                    f"{'ocupado':<12}"
                    f"{'P' + str(frame.processo_id):<12}"
                    f"{frame.pagina:<10}"
                    f"{frame.instante_carga:<10}"
                    f"{frame.ultimo_acesso:<10}"
                )
            else:
                print(
                    f"{frame.numero:<8}"
                    f"{'livre':<12}"
                    f"{'-':<12}"
                    f"{'-':<10}"
                    f"{'-':<10}"
                    f"{'-':<10}"
                )

        print("-" * 70)


# ============================================================
# MMU
# ============================================================

class MMU:
    """
    MMU - Memory Management Unit.

    Responsabilidades:
    - manter os processos;
    - consultar a tabela de páginas;
    - traduzir endereço virtual para físico;
    - detectar page fault;
    - carregar página em frame livre;
    - substituir página usando FIFO quando a memória está cheia.
    """

    def __init__(self):
        self.memoria_principal = MemoriaPrincipal()
        self.memoria_virtual = MemoriaVirtual()

        self.processos = {}

        self.relogio = 0

        self.total_acessos = 0
        self.total_hits = 0
        self.total_page_faults = 0
        self.total_cargas_livres = 0
        self.total_substituicoes = 0

        self.lock = threading.Lock()

    def registrar_processo(self, processo):
        self.processos[processo.pid] = processo

    def acessar(self, processo_id, endereco_virtual):
        with self.lock:
            if processo_id not in self.processos:
                print(f"[ERRO] Processo P{processo_id} não existe.")
                return

            processo = self.processos[processo_id]

            if endereco_virtual < 0 or endereco_virtual >= processo.tamanho_bytes:
                print(f"[ERRO] Endereço virtual fora do espaço do processo P{processo_id}.")
                return

            self.relogio += 1
            self.total_acessos += 1

            pagina = endereco_virtual // TAMANHO_PAGINA
            offset = endereco_virtual & MASCARA_OFFSET

            entrada = processo.tabela_paginas[pagina]

            print()
            print("[INSTRUÇÃO]")
            print(f"Processo: P{processo_id} - {processo.nome}")
            print(f"Endereço virtual gerado: 0x{endereco_virtual:05X}")
            print(f"Página virtual: {pagina}")
            print(f"Offset: {offset}")

            if entrada.presente:
                self.total_hits += 1

                frame = entrada.frame

                print(f"[HIT] Página {pagina} já está na memória principal.")
                print(f"[HIT] Página encontrada no frame {frame}.")

            else:
                self.total_page_faults += 1

                print(f"[PAGE FAULT] Página {pagina} não está na memória principal.")

                frame = self.tratar_page_fault(processo, pagina)

            self.memoria_principal.frames[frame].ultimo_acesso = self.relogio

            endereco_fisico = frame * TAMANHO_PAGINA + offset
            conteudo = self.memoria_principal.ler_conteudo(frame, offset)

            print(f"[TRADUÇÃO] Endereço físico = frame {frame} * 8192 + offset {offset}")
            print(f"[TRADUÇÃO] Endereço físico gerado: 0x{endereco_fisico:04X}")
            print(f"[CONTEÚDO] Conteúdo acessado: {conteudo} decimal / 0x{conteudo:02X} hexadecimal")

    def tratar_page_fault(self, processo, pagina):
        frame_livre = self.memoria_principal.buscar_frame_livre()

        if frame_livre != -1:
            self.total_cargas_livres += 1

            print(f"[CARGA] Existe frame livre.")
            print(f"[CARGA] Página {pagina} será carregada no frame {frame_livre}.")

            dados = self.memoria_virtual.gerar_bloco_pagina(processo.pid, pagina)

            self.memoria_principal.carregar_pagina(
                frame_numero=frame_livre,
                processo_id=processo.pid,
                pagina=pagina,
                dados=dados,
                relogio=self.relogio
            )

            processo.tabela_paginas[pagina].presente = True
            processo.tabela_paginas[pagina].frame = frame_livre

            print("[TABELA] Tabela de páginas atualizada.")

            return frame_livre

        self.total_substituicoes += 1

        frame_vitima = self.escolher_vitima_fifo()

        pagina_antiga = self.memoria_principal.frames[frame_vitima].pagina
        processo_antigo_id = self.memoria_principal.frames[frame_vitima].processo_id

        print("[SUBSTITUIÇÃO FIFO] Memória principal cheia.")
        print(f"[SUBSTITUIÇÃO FIFO] Frame escolhido como vítima: {frame_vitima}.")
        print(f"[SUBSTITUIÇÃO FIFO] Removendo P{processo_antigo_id}, página {pagina_antiga}.")

        processo_antigo = self.processos[processo_antigo_id]
        processo_antigo.tabela_paginas[pagina_antiga].presente = False
        processo_antigo.tabela_paginas[pagina_antiga].frame = -1

        dados = self.memoria_virtual.gerar_bloco_pagina(processo.pid, pagina)

        self.memoria_principal.carregar_pagina(
            frame_numero=frame_vitima,
            processo_id=processo.pid,
            pagina=pagina,
            dados=dados,
            relogio=self.relogio
        )

        processo.tabela_paginas[pagina].presente = True
        processo.tabela_paginas[pagina].frame = frame_vitima

        print("[TABELA] Página antiga invalidada.")
        print("[TABELA] Nova página carregada e tabela atualizada.")

        return frame_vitima

    def escolher_vitima_fifo(self):
        menor_instante = self.memoria_principal.frames[0].instante_carga
        frame_escolhido = self.memoria_principal.frames[0].numero

        for frame in self.memoria_principal.frames:
            if frame.instante_carga < menor_instante:
                menor_instante = frame.instante_carga
                frame_escolhido = frame.numero

        return frame_escolhido

    def imprimir_tabelas_paginas(self):
        print()
        print("TABELAS DE PÁGINAS")
        print("=" * 70)

        for processo_id in sorted(self.processos):
            processo = self.processos[processo_id]

            print()
            print(f"Processo P{processo_id} - {processo.nome}")
            print(f"Tamanho: {processo.tamanho_bytes} bytes")
            print(f"Páginas usadas: {processo.quantidade_paginas_usadas()}")
            print("-" * 36)
            print(f"{'Página':<10}{'Presente':<12}{'Frame':<8}")
            print("-" * 36)

            for pagina in range(processo.quantidade_paginas_usadas()):
                entrada = processo.tabela_paginas[pagina]

                if entrada.presente:
                    presente = "sim"
                    frame = entrada.frame
                else:
                    presente = "não"
                    frame = "-"

                print(f"{pagina:<10}{presente:<12}{frame:<8}")

    def imprimir_estatisticas(self):
        print()
        print("ESTATÍSTICAS FINAIS")
        print("=" * 70)

        taxa_falta = 0

        if self.total_acessos > 0:
            taxa_falta = (self.total_page_faults / self.total_acessos) * 100

        print(f"Total de acessos: {self.total_acessos}")
        print(f"Hits: {self.total_hits}")
        print(f"Page faults: {self.total_page_faults}")
        print(f"Cargas em frame livre: {self.total_cargas_livres}")
        print(f"Substituições FIFO: {self.total_substituicoes}")
        print(f"Taxa de page fault: {taxa_falta:.2f}%")
        print("=" * 70)


# ============================================================
# PROCESSO LEVE
# ============================================================

class ProcessoLeve(threading.Thread):
    """
    Processo leve implementado como thread.
    """

    def __init__(self, processo, mmu, quantidade_acessos, seed):
        super().__init__()

        self.processo = processo
        self.mmu = mmu
        self.quantidade_acessos = quantidade_acessos
        self.seed = seed

    def run(self):
        gerador = random.Random(self.seed)

        print()
        print(f"[THREAD] {self.processo.nome} iniciou.")

        for _ in range(self.quantidade_acessos):
            endereco = gerador.randint(0, self.processo.tamanho_bytes - 1)
            self.mmu.acessar(self.processo.pid, endereco)
            time.sleep(0.05)

        print()
        print(f"[THREAD] {self.processo.nome} finalizou.")


# ============================================================
# EXECUÇÕES
# ============================================================

def imprimir_cabecalho():
    print("=" * 70)
    print("SIMULADOR DE MEMÓRIA VIRTUAL - TRABALHO GB")
    print("=" * 70)
    print(f"Memória principal: {TAMANHO_MEMORIA_PRINCIPAL // KB} KB")
    print(f"Memória virtual: {TAMANHO_MEMORIA_VIRTUAL // KB} KB")
    print(f"Tamanho da página/frame: {TAMANHO_PAGINA // KB} KB")
    print(f"Quantidade de frames físicos: {NUM_FRAMES}")
    print(f"Quantidade de páginas virtuais: {NUM_PAGINAS}")
    print("Algoritmo de substituição: FIFO")
    print("=" * 70)


def criar_processos(mmu):
    processo_1 = Processo(pid=1, nome="Processo-A", tamanho_bytes=96 * KB)
    processo_2 = Processo(pid=2, nome="Processo-B", tamanho_bytes=80 * KB)

    mmu.registrar_processo(processo_1)
    mmu.registrar_processo(processo_2)

    return processo_1, processo_2


def executar_modo_didatico():
    print()
    print("MODO DIDÁTICO")
    print("Este modo mostra page fault, frame livre, hit e substituição FIFO.")

    mmu = MMU()
    criar_processos(mmu)

    acessos = [
        (1, 0 * TAMANHO_PAGINA + 10),
        (1, 1 * TAMANHO_PAGINA + 20),
        (1, 2 * TAMANHO_PAGINA + 30),
        (1, 3 * TAMANHO_PAGINA + 40),
        (2, 0 * TAMANHO_PAGINA + 50),
        (2, 1 * TAMANHO_PAGINA + 60),
        (2, 2 * TAMANHO_PAGINA + 70),
        (2, 3 * TAMANHO_PAGINA + 80),
        (1, 1 * TAMANHO_PAGINA + 90),
        (2, 4 * TAMANHO_PAGINA + 100),
        (1, 4 * TAMANHO_PAGINA + 110),
    ]

    for processo_id, endereco in acessos:
        mmu.acessar(processo_id, endereco)

    mmu.memoria_principal.imprimir_estado()
    mmu.imprimir_tabelas_paginas()
    mmu.imprimir_estatisticas()


def executar_modo_threads(acessos, seed):
    print()
    print("MODO THREADS")
    print("Este modo executa dois processos leves acessando a mesma MMU.")

    mmu = MMU()
    processo_1, processo_2 = criar_processos(mmu)

    thread_1 = ProcessoLeve(processo_1, mmu, acessos, seed)
    thread_2 = ProcessoLeve(processo_2, mmu, acessos, seed + 100)

    thread_1.start()
    thread_2.start()

    thread_1.join()
    thread_2.join()

    mmu.memoria_principal.imprimir_estado()
    mmu.imprimir_tabelas_paginas()
    mmu.imprimir_estatisticas()


def executar_testes():
    print("Executando testes internos...")

    assert TAMANHO_MEMORIA_PRINCIPAL == 64 * KB
    assert TAMANHO_MEMORIA_VIRTUAL == 1024 * KB
    assert TAMANHO_PAGINA == 8 * KB
    assert NUM_FRAMES == 8
    assert NUM_PAGINAS == 128
    assert MASCARA_OFFSET == 8191

    mmu = MMU()
    processo = Processo(pid=1, nome="Teste", tamanho_bytes=96 * KB)
    mmu.registrar_processo(processo)

    endereco = 3 * TAMANHO_PAGINA + 123

    mmu.acessar(1, endereco)
    assert mmu.total_page_faults == 1

    mmu.acessar(1, endereco)
    assert mmu.total_hits == 1

    for pagina in range(9):
        mmu.acessar(1, pagina * TAMANHO_PAGINA)

    assert mmu.total_substituicoes >= 1

    print("TODOS OS TESTES PASSARAM.")


def main():
    parser = argparse.ArgumentParser(
        description="Simulador de memória virtual com MMU, page fault e FIFO."
    )

    parser.add_argument(
        "--modo",
        choices=["didatico", "threads", "ambos", "testes"],
        default="ambos",
        help="Escolhe o modo de execução."
    )

    parser.add_argument(
        "--acessos",
        type=int,
        default=8,
        help="Quantidade de acessos por processo no modo threads."
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=7,
        help="Semente para repetir os mesmos acessos aleatórios."
    )

    args = parser.parse_args()

    if args.modo == "testes":
        executar_testes()
        return

    imprimir_cabecalho()

    if args.modo == "didatico":
        executar_modo_didatico()

    elif args.modo == "threads":
        executar_modo_threads(args.acessos, args.seed)

    elif args.modo == "ambos":
        executar_modo_didatico()
        executar_modo_threads(args.acessos, args.seed)


if __name__ == "__main__":
    main()
