# -*- coding: utf-8 -*-
"""Algoritmos de geração, coloração de grafos, verificação de unicidade e comparação."""

import random
import time

from sudoku_core.grafo import (
    TODAS_CORES,
    cores_disponiveis,
    validar_coloracao,
    validar_parcial,
)


# Metadados das estratégias de coloração disponíveis na aplicação
ALGORITMOS_DISPONIVEIS = {
    "mrv": {
        "id": "mrv",
        "nome": "Backtracking + MRV",
        "descricao": "Escolhe sempre o vértice não colorido com menos cores disponíveis (heurística do vértice mais restrito).",
    },
    "dsatur": {
        "id": "dsatur",
        "nome": "DSATUR + Verificação Adiante",
        "descricao": "Prioriza o vértice com maior saturação de cores (desempatando pelo maior grau de vizinhos livres) e poda becos sem saída antecipadamente.",
    },
    "sequencial": {
        "id": "sequencial",
        "nome": "Backtracking Sequencial",
        "descricao": "Percorre os vértices vazios na ordem fixa da matriz (linha por linha), sem heurística de escolha.",
    },
}


# ==========================================================
# 1. ALGORITMO 1: BACKTRACKING + MRV (MAIS RESTRITO)
# ==========================================================
def _resolver_mrv(grafo, cores, estatisticas, registrar_passos=False, limite_passos=600, limite_tentativas=200000):
    """Resolve a coloração usando a heurística MRV (Mínimos Valores Restantes) + backtracking."""
    if estatisticas["tentativas"] >= limite_tentativas:
        estatisticas["limite_atingido"] = True
        return False

    nao_coloridos = [v for v in grafo if cores[v] == 0]

    # Caso base: todos os 81 vértices receberam uma cor válida
    if not nao_coloridos:
        return True

    # Heurística MRV: seleciona o vértice com a menor quantidade de cores livres
    melhor_vertice = None
    melhores_opcoes = None
    menor_qtd = 10

    for v in nao_coloridos:
        opcoes = cores_disponiveis(v, grafo, cores)
        qtd = len(opcoes)
        if qtd == 0:
            return False  # Beco sem saída imediato
        if qtd < menor_qtd:
            menor_qtd = qtd
            melhor_vertice = v
            melhores_opcoes = opcoes
            if qtd == 1:
                break  # Não existe opção melhor que 1 cor disponível

    for cor in sorted(melhores_opcoes):
        if estatisticas["tentativas"] >= limite_tentativas:
            estatisticas["limite_atingido"] = True
            return False

        cores[melhor_vertice] = cor
        estatisticas["tentativas"] += 1

        if registrar_passos and len(estatisticas["passos"]) < limite_passos:
            estatisticas["passos"].append({
                "l": melhor_vertice[0],
                "c": melhor_vertice[1],
                "cor": cor,
                "acao": "colorir",
            })

        if _resolver_mrv(grafo, cores, estatisticas, registrar_passos, limite_passos, limite_tentativas):
            return True

        # Beco sem saída: desfaz a coloração (retrocesso / backtracking)
        cores[melhor_vertice] = 0
        estatisticas["retrocessos"] += 1

        if registrar_passos and len(estatisticas["passos"]) < limite_passos:
            estatisticas["passos"].append({
                "l": melhor_vertice[0],
                "c": melhor_vertice[1],
                "cor": 0,
                "acao": "retroceder",
            })

    return False


# ==========================================================
# 2. ALGORITMO 2: DSATUR + VERIFICAÇÃO ADIANTE (FORWARD CHECKING)
# ==========================================================
def _resolver_dsatur(grafo, cores, dominios, estatisticas, registrar_passos=False, limite_passos=600, limite_tentativas=200000):
    """Resolve a coloração com DSATUR (maior saturação + grau dinâmico) e Forward Checking."""
    if estatisticas["tentativas"] >= limite_tentativas:
        estatisticas["limite_atingido"] = True
        return False

    nao_coloridos = [v for v in grafo if cores[v] == 0]

    if not nao_coloridos:
        return True

    # DSATUR: maior grau de saturação (9 - len(dominio)), desempatando pelo
    # maior número de vizinhos ainda não coloridos (grau dinâmico).
    def chave_dsatur(v):
        saturacao = 9 - len(dominios[v])
        grau_dinamico = sum(1 for viz in grafo[v] if cores[viz] == 0)
        return (-saturacao, -grau_dinamico)

    vertice = min(nao_coloridos, key=chave_dsatur)
    opcoes = sorted(dominios[vertice])

    if not opcoes:
        return False

    # Ordena cores pela heurística LCV (valor menos restritivo para os vizinhos)
    if len(opcoes) > 1:
        opcoes.sort(
            key=lambda cor: sum(
                1 for viz in grafo[vertice]
                if cores[viz] == 0 and cor in dominios[viz]
            )
        )

    for cor in opcoes:
        if estatisticas["tentativas"] >= limite_tentativas:
            estatisticas["limite_atingido"] = True
            return False

        cores[vertice] = cor
        estatisticas["tentativas"] += 1

        if registrar_passos and len(estatisticas["passos"]) < limite_passos:
            estatisticas["passos"].append({
                "l": vertice[0],
                "c": vertice[1],
                "cor": cor,
                "acao": "colorir",
            })

        # Verificação adiante: remove 'cor' do domínio dos vizinhos livres
        removidos = []
        consistente = True
        for viz in grafo[vertice]:
            if cores[viz] == 0 and cor in dominios[viz]:
                dominios[viz].remove(cor)
                removidos.append(viz)
                if len(dominios[viz]) == 0:
                    consistente = False
                    break

        if consistente:
            if _resolver_dsatur(grafo, cores, dominios, estatisticas, registrar_passos, limite_passos, limite_tentativas):
                return True

        # Restaura os domínios e desfaz a pintura do vértice
        for viz in removidos:
            dominios[viz].add(cor)

        cores[vertice] = 0
        estatisticas["retrocessos"] += 1

        if registrar_passos and len(estatisticas["passos"]) < limite_passos:
            estatisticas["passos"].append({
                "l": vertice[0],
                "c": vertice[1],
                "cor": 0,
                "acao": "retroceder",
            })

    return False


# ==========================================================
# 3. ALGORITMO 3: BACKTRACKING SEQUENCIAL (SEM HEURÍSTICA)
# ==========================================================
def _resolver_sequencial(grafo, cores, ordem_vazios, indice, estatisticas, registrar_passos=False, limite_passos=600, limite_tentativas=150000):
    """Resolve a coloração percorrendo os vértices vazios em ordem fixa (linha por linha)."""
    if indice == len(ordem_vazios):
        return True

    if estatisticas["tentativas"] >= limite_tentativas:
        estatisticas["limite_atingido"] = True
        return False

    vertice = ordem_vazios[indice]
    opcoes = sorted(cores_disponiveis(vertice, grafo, cores))

    for cor in opcoes:
        if estatisticas["tentativas"] >= limite_tentativas:
            estatisticas["limite_atingido"] = True
            return False

        cores[vertice] = cor
        estatisticas["tentativas"] += 1

        if registrar_passos and len(estatisticas["passos"]) < limite_passos:
            estatisticas["passos"].append({
                "l": vertice[0],
                "c": vertice[1],
                "cor": cor,
                "acao": "colorir",
            })

        if _resolver_sequencial(grafo, cores, ordem_vazios, indice + 1, estatisticas, registrar_passos, limite_passos, limite_tentativas):
            return True

        cores[vertice] = 0
        estatisticas["retrocessos"] += 1

        if registrar_passos and len(estatisticas["passos"]) < limite_passos:
            estatisticas["passos"].append({
                "l": vertice[0],
                "c": vertice[1],
                "cor": 0,
                "acao": "retroceder",
            })

    return False


# ==========================================================
# 4. INTERFACE UNIFICADA DE RESOLUÇÃO E COMPARAÇÃO
# ==========================================================
def resolver_sudoku(grafo, cores_iniciais, algoritmo="mrv", registrar_passos=False, limite_passos=600, limite_tentativas=None):
    """Executa o algoritmo de coloração escolhido e retorna solução, tempo e métricas."""
    if algoritmo not in ALGORITMOS_DISPONIVEIS:
        raise ValueError(f"Algoritmo desconhecido: {algoritmo}")

    # Valida se o tabuleiro inicial já não possui conflitos antes de tentar colorir
    checagem = validar_parcial(grafo, cores_iniciais)
    if not checagem["sem_conflitos"]:
        return {
            "resolvido": False,
            "algoritmo": algoritmo,
            "nome_algoritmo": ALGORITMOS_DISPONIVEIS[algoritmo]["nome"],
            "cores": dict(cores_iniciais),
            "tempo_ms": 0.0,
            "tentativas": 0,
            "retrocessos": 0,
            "limite_atingido": False,
            "passos": [],
            "passos_truncados": False,
            "validacao": validar_coloracao(grafo, cores_iniciais, cores_iniciais),
        }

    cores = dict(cores_iniciais)
    estatisticas = {
        "tentativas": 0,
        "retrocessos": 0,
        "limite_atingido": False,
        "passos": [],
    }

    inicio = time.perf_counter()

    if algoritmo == "mrv":
        limite = limite_tentativas if limite_tentativas is not None else 250000
        resolvido = _resolver_mrv(grafo, cores, estatisticas, registrar_passos, limite_passos, limite)
    elif algoritmo == "dsatur":
        limite = limite_tentativas if limite_tentativas is not None else 250000
        dominios = {
            v: (cores_disponiveis(v, grafo, cores) if cores[v] == 0 else {cores[v]})
            for v in grafo
        }
        # Verifica se algum vértice vazio já começou sem cores disponíveis
        if any(cores[v] == 0 and len(dominios[v]) == 0 for v in grafo):
            resolvido = False
        else:
            resolvido = _resolver_dsatur(grafo, cores, dominios, estatisticas, registrar_passos, limite_passos, limite)
    else:
        limite = limite_tentativas if limite_tentativas is not None else 120000
        ordem_vazios = [v for v in sorted(grafo.keys()) if cores[v] == 0]
        resolvido = _resolver_sequencial(grafo, cores, ordem_vazios, 0, estatisticas, registrar_passos, limite_passos, limite)

    fim = time.perf_counter()
    tempo_ms = round((fim - inicio) * 1000, 3)

    validacao = validar_coloracao(grafo, cores, cores_iniciais)
    total_eventos = estatisticas["tentativas"] + estatisticas["retrocessos"]

    return {
        "resolvido": resolvido and validacao["valida"],
        "algoritmo": algoritmo,
        "nome_algoritmo": ALGORITMOS_DISPONIVEIS[algoritmo]["nome"],
        "cores": cores,
        "tempo_ms": tempo_ms,
        "tentativas": estatisticas["tentativas"],
        "retrocessos": estatisticas["retrocessos"],
        "limite_atingido": estatisticas["limite_atingido"],
        "passos": estatisticas["passos"],
        "passos_truncados": registrar_passos and total_eventos > len(estatisticas["passos"]),
        "validacao": validacao,
    }


def comparar_algoritmos(grafo, cores_iniciais):
    """Executa todas as estratégias de coloração no mesmo tabuleiro para comparação."""
    resultados = []
    for chave in ("mrv", "dsatur", "sequencial"):
        res = resolver_sudoku(
            grafo,
            cores_iniciais,
            algoritmo=chave,
            registrar_passos=False,
        )
        resultados.append({
            "algoritmo": res["algoritmo"],
            "nome": res["nome_algoritmo"],
            "descricao": ALGORITMOS_DISPONIVEIS[chave]["descricao"],
            "resolvido": res["resolvido"],
            "tempo_ms": res["tempo_ms"],
            "tentativas": res["tentativas"],
            "retrocessos": res["retrocessos"],
            "limite_atingido": res["limite_atingido"],
        })
    return resultados


# ==========================================================
# 5. GERADOR ALEATÓRIO DE TABULEIRO VÁLIDO (17 A 81 PISTAS)
# ==========================================================
def _preencher_aleatorio(grafo, cores):
    """Preenche um tabuleiro vazio com uma coloração válida aleatória via MRV."""
    nao_coloridos = [v for v in grafo if cores[v] == 0]
    if not nao_coloridos:
        return True

    vertice = min(nao_coloridos, key=lambda v: len(cores_disponiveis(v, grafo, cores)))
    opcoes = list(cores_disponiveis(vertice, grafo, cores))
    random.shuffle(opcoes)

    for cor in opcoes:
        cores[vertice] = cor
        if _preencher_aleatorio(grafo, cores):
            return True
        cores[vertice] = 0

    return False


def gerar_sudoku(grafo, qtd_pistas):
    """Gera um Sudoku válido com 'qtd_pistas' (entre 17 e 81) distribuídas aleatoriamente.

    Como parte de uma coloração completa válida e remove (81 - qtd_pistas) vértices,
    o tabuleiro gerado tem garantia matemática de possuir pelo menos uma solução válida.
    """
    if qtd_pistas < 17 or qtd_pistas > 81:
        raise ValueError("A quantidade de pistas deve estar entre 17 e 81.")

    cores = {v: 0 for v in grafo}
    _preencher_aleatorio(grafo, cores)

    # Escolhe aleatoriamente quais vértices terão sua cor removida (valor 0)
    vertices_para_apagar = random.sample(list(grafo.keys()), 81 - qtd_pistas)
    for v in vertices_para_apagar:
        cores[v] = 0

    return cores


# ==========================================================
# 6. VERIFICAÇÃO DA UNICIDADE DA SOLUÇÃO
# ==========================================================
def verificar_unicidade(grafo, cores_iniciais, limite_tentativas=60000):
    """Verifica se o tabuleiro possui solução única, múltiplas soluções ou nenhuma solução.

    A busca interrompe assim que encontra a segunda solução distinta, tornando
    a verificação muito rápida na prática.
    """
    checagem = validar_parcial(grafo, cores_iniciais)
    if not checagem["sem_conflitos"]:
        return {
            "status": "sem_solucao",
            "solucoes_encontradas": 0,
            "unica": False,
            "tentativas": 0,
            "tempo_ms": 0.0,
            "mensagem": "O tabuleiro contém conflitos e não possui solução válida.",
        }

    cores = dict(cores_iniciais)
    estado = {
        "solucoes": 0,
        "tentativas": 0,
        "limite_atingido": False,
    }

    def contar_ate_duas():
        if estado["solucoes"] >= 2:
            return
        if estado["tentativas"] >= limite_tentativas:
            estado["limite_atingido"] = True
            return

        nao_coloridos = [v for v in grafo if cores[v] == 0]
        if not nao_coloridos:
            estado["solucoes"] += 1
            return

        # MRV rápido para podar ramos inviáveis
        melhor_v = None
        melhores_opcoes = None
        menor_qtd = 10
        for v in nao_coloridos:
            opcoes = cores_disponiveis(v, grafo, cores)
            qtd = len(opcoes)
            if qtd == 0:
                return
            if qtd < menor_qtd:
                menor_qtd = qtd
                melhor_v = v
                melhores_opcoes = opcoes
                if qtd == 1:
                    break

        for cor in melhores_opcoes:
            if estado["solucoes"] >= 2 or estado["tentativas"] >= limite_tentativas:
                if estado["tentativas"] >= limite_tentativas:
                    estado["limite_atingido"] = True
                return
            cores[melhor_v] = cor
            estado["tentativas"] += 1
            contar_ate_duas()
            cores[melhor_v] = 0

    inicio = time.perf_counter()
    contar_ate_duas()
    fim = time.perf_counter()
    tempo_ms = round((fim - inicio) * 1000, 3)

    if estado["solucoes"] >= 2:
        status = "multiplas"
        unica = False
        mensagem = "Múltiplas soluções encontradas (pelo menos 2 colorações válidas distintas)."
    elif estado["limite_atingido"]:
        status = "indeterminado"
        unica = None
        mensagem = f"Limite de {limite_tentativas} tentativas atingido antes de concluir a prova de unicidade."
    elif estado["solucoes"] == 1:
        status = "unica"
        unica = True
        mensagem = "Solução única! Existe exatamente 1 coloração própria válida para estas pistas."
    else:
        status = "sem_solucao"
        unica = False
        mensagem = "Nenhuma solução válida encontrada para este tabuleiro."

    return {
        "status": status,
        "solucoes_encontradas": estado["solucoes"],
        "unica": unica,
        "tentativas": estado["tentativas"],
        "tempo_ms": tempo_ms,
        "mensagem": mensagem,
    }
