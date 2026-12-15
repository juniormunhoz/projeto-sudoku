# -*- coding: utf-8 -*-
"""Modelagem matemática do Sudoku como um grafo G = (V, E) e validação da coloração."""

# Conjunto fixo das 9 cores disponíveis (números de 1 a 9)
TODAS_CORES = {1, 2, 3, 4, 5, 6, 7, 8, 9}


# ==========================================================
# 1. MODELAGEM DO GRAFO G = (V, E)
# ==========================================================
def criar_grafo_sudoku():
    """Cria a lista de adjacência com os 81 vértices e suas conexões.

    Cada vértice é representado pela tupla (linha, coluna), com valores de 0 a 8.
    Dois vértices são adjacentes quando pertencem à mesma linha, mesma coluna
    ou ao mesmo bloco 3x3 (grau 20 para cada vértice, totalizando 810 arestas).
    """
    grafo = {}

    for l in range(9):
        for c in range(9):
            vizinhos = set()

            # Adiciona todos os vértices da mesma linha e da mesma coluna
            for i in range(9):
                vizinhos.add((l, i))
                vizinhos.add((i, c))

            # Adiciona todos os vértices do mesmo bloco 3x3
            inicio_l = (l // 3) * 3
            inicio_c = (c // 3) * 3
            for bl in range(inicio_l, inicio_l + 3):
                for bc in range(inicio_c, inicio_c + 3):
                    vizinhos.add((bl, bc))

            # Remove o próprio vértice (grafo simples, sem laços)
            vizinhos.remove((l, c))
            grafo[(l, c)] = vizinhos

    return grafo


def obter_vizinhos_por_tipo(vertice):
    """Separa os 20 vizinhos de um vértice entre linha, coluna e bloco 3x3 exclusivo."""
    l, c = vertice

    mesma_linha = [(l, i) for i in range(9) if i != c]
    mesma_coluna = [(i, c) for i in range(9) if i != l]

    inicio_l = (l // 3) * 3
    inicio_c = (c // 3) * 3
    mesmo_bloco_exclusivo = [
        (bl, bc)
        for bl in range(inicio_l, inicio_l + 3)
        for bc in range(inicio_c, inicio_c + 3)
        if bl != l and bc != c
    ]

    return {
        "linha": mesma_linha,
        "coluna": mesma_coluna,
        "bloco": mesmo_bloco_exclusivo,
    }


def obter_arestas(grafo):
    """Retorna a lista de arestas únicas do grafo não-direcionado (810 arestas)."""
    arestas = []
    for u, vizinhos in grafo.items():
        for v in vizinhos:
            # Garante que cada aresta não-direcionada {u, v} apareça uma única vez
            if u < v:
                arestas.append((u, v))
    return arestas


# ==========================================================
# 2. CONVERSÃO ENTRE MATRIZ 9x9 E DICIONÁRIO DE CORES
# ==========================================================
def matriz_para_cores(matriz):
    """Converte uma matriz 9x9 (0 = vazia, 1..9 = cor) para o dicionário {(l, c): cor}."""
    if not isinstance(matriz, list) or len(matriz) != 9:
        raise ValueError("A matriz do Sudoku deve conter exatamente 9 linhas.")

    cores = {}
    for l in range(9):
        if not isinstance(matriz[l], list) or len(matriz[l]) != 9:
            raise ValueError(f"A linha {l} da matriz deve conter exatamente 9 colunas.")
        for c in range(9):
            valor = int(matriz[l][c])
            if valor < 0 or valor > 9:
                raise ValueError(f"Valor inválido ({valor}) na célula ({l}, {c}). Use 0 a 9.")
            cores[(l, c)] = valor

    return cores


def cores_para_matriz(cores):
    """Converte o dicionário {(l, c): cor} de volta para uma matriz 9x9."""
    return [[int(cores[(l, c)]) for c in range(9)] for l in range(9)]


# ==========================================================
# 3. TEORIA DOS CONJUNTOS E VALIDAÇÃO DA COLORAÇÃO
# ==========================================================
def cores_disponiveis(vertice, grafo, cores):
    """Retorna as cores (1 a 9) que nenhum vizinho do vértice está usando."""
    cores_dos_vizinhos = {cores[v] for v in grafo[vertice] if cores[v] != 0}
    return TODAS_CORES - cores_dos_vizinhos


def validar_parcial(grafo, cores):
    """Verifica se um tabuleiro parcial possui conflitos entre vértices adjacentes."""
    conflitos = set()

    for u, vizinhos in grafo.items():
        cor_u = cores[u]
        if cor_u == 0:
            continue
        for v in vizinhos:
            if cores[v] == cor_u:
                conflitos.add(u)
                conflitos.add(v)

    lista_conflitos = sorted(conflitos)
    return {
        "sem_conflitos": len(lista_conflitos) == 0,
        "conflitos": [[l, c] for l, c in lista_conflitos],
    }


def validar_coloracao(grafo, cores, pistas_iniciais=None):
    """Valida se o tabuleiro representa uma coloração própria completa e válida.

    Critérios verificados:
      1. Todos os 81 vértices estão coloridos com valores de 1 a 9 (nenhum zero);
      2. Nenhum par de vértices adjacentes compartilha a mesma cor;
      3. Todas as pistas iniciais foram preservadas sem alteração.
    """
    vazios = []
    conflitos = set()
    pistas_alteradas = []

    for vertice in sorted(grafo.keys()):
        cor = cores[vertice]

        # 1. Checa células vazias ou fora do intervalo
        if cor not in TODAS_CORES:
            vazios.append([vertice[0], vertice[1]])
            continue

        # 2. Checa adjacência (coloração própria)
        for vizinho in grafo[vertice]:
            if cores[vizinho] == cor:
                conflitos.add(vertice)
                conflitos.add(vizinho)

        # 3. Checa preservação das pistas iniciais
        if pistas_iniciais is not None:
            pista = pistas_iniciais[vertice]
            if pista != 0 and cor != pista:
                pistas_alteradas.append([vertice[0], vertice[1]])

    lista_conflitos = [[l, c] for l, c in sorted(conflitos)]
    valida = (len(vazios) == 0) and (len(lista_conflitos) == 0) and (len(pistas_alteradas) == 0)

    if valida:
        mensagem = "Coloração própria válida! Todos os 81 vértices e 810 arestas respeitam as regras."
    elif len(pistas_alteradas) > 0:
        mensagem = f"{len(pistas_alteradas)} pista(s) inicial(is) foi(ram) alterada(s)."
    elif len(lista_conflitos) > 0:
        mensagem = f"Foram encontrados conflitos de adjacência em {len(lista_conflitos)} vértice(s)."
    else:
        mensagem = f"Tabuleiro incompleto: ainda restam {len(vazios)} vértice(s) sem cor."

    return {
        "valida": valida,
        "vazios": len(vazios),
        "conflitos": lista_conflitos,
        "pistas_alteradas": pistas_alteradas,
        "mensagem": mensagem,
    }
