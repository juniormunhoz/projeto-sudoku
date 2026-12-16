# -*- coding: utf-8 -*-
"""Testes automatizados para modelagem em grafos, algoritmos de coloração e visualização."""

import base64
import json
import unittest

from sudoku_core.algoritmos import (
    comparar_algoritmos,
    gerar_sudoku,
    resolver_sudoku,
    verificar_unicidade,
)
from sudoku_core.grafo import (
    cores_para_matriz,
    criar_grafo_sudoku,
    matriz_para_cores,
    obter_arestas,
    obter_vizinhos_por_tipo,
    validar_coloracao,
)
from sudoku_core.visualizacao import gerar_imagem_grafo_png
from sudoku_core.web_bridge import executar_grafo_imagem_base64, executar_rota_json


# Exemplo clássico da Figura 1 do PDF da atividade (possui solução única)
EXEMPLO_PDF = [
    [5, 3, 0, 0, 7, 0, 0, 0, 0],
    [6, 0, 0, 1, 9, 5, 0, 0, 0],
    [0, 9, 8, 0, 0, 0, 0, 6, 0],
    [8, 0, 0, 0, 6, 0, 0, 0, 3],
    [4, 0, 0, 8, 0, 3, 0, 0, 1],
    [7, 0, 0, 0, 2, 0, 0, 0, 6],
    [0, 6, 0, 0, 0, 0, 2, 8, 0],
    [0, 0, 0, 4, 1, 9, 0, 0, 5],
    [0, 0, 0, 0, 8, 0, 0, 7, 9],
]


class TestSudokuGrafos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grafo = criar_grafo_sudoku()

    def test_propriedades_do_grafo(self):
        """O grafo do Sudoku deve ter 81 vértices, grau 20 regular e 810 arestas."""
        self.assertEqual(len(self.grafo), 81)
        for v, vizinhos in self.grafo.items():
            self.assertEqual(len(vizinhos), 20)
            self.assertNotIn(v, vizinhos)
            for u in vizinhos:
                self.assertIn(v, self.grafo[u])

        arestas = obter_arestas(self.grafo)
        self.assertEqual(len(arestas), 810)

        grupos = obter_vizinhos_por_tipo((4, 4))
        self.assertEqual(len(grupos["linha"]), 8)
        self.assertEqual(len(grupos["coluna"]), 8)
        self.assertEqual(len(grupos["bloco"]), 4)

    def test_geracao_limites_pistas(self):
        """Geração deve respeitar 17..81 pistas e rejeitar valores fora do intervalo."""
        for qtd in (17, 30, 55, 81):
            cores = gerar_sudoku(self.grafo, qtd)
            matriz = cores_para_matriz(cores)
            pistas = sum(1 for linha in matriz for val in linha if val != 0)
            zeros = sum(1 for linha in matriz for val in linha if val == 0)
            self.assertEqual(pistas, qtd)
            self.assertEqual(zeros, 81 - qtd)

            # Todo tabuleiro gerado deve ser solucionável via MRV
            res = resolver_sudoku(self.grafo, cores, algoritmo="mrv")
            self.assertTrue(res["resolvido"])
            self.assertTrue(res["validacao"]["valida"])

        with self.assertRaises(ValueError):
            gerar_sudoku(self.grafo, 16)
        with self.assertRaises(ValueError):
            gerar_sudoku(self.grafo, 82)

    def test_tres_algoritmos_no_exemplo_pdf(self):
        """Todos os 3 algoritmos devem encontrar a mesma solução válida para o exemplo do PDF."""
        pistas = matriz_para_cores(EXEMPLO_PDF)
        solucoes = []

        for alg in ("mrv", "dsatur", "sequencial"):
            res = resolver_sudoku(self.grafo, pistas, algoritmo=alg, registrar_passos=True)
            self.assertTrue(res["resolvido"], f"Falha no algoritmo {alg}")
            self.assertTrue(res["validacao"]["valida"])
            self.assertGreater(res["tentativas"], 0)
            self.assertGreaterEqual(res["tempo_ms"], 0.0)
            self.assertGreater(len(res["passos"]), 0)
            solucoes.append(res["cores"])

        # Como o exemplo do PDF tem solução única, os três devem produzir a mesma matriz
        self.assertEqual(solucoes[0], solucoes[1])
        self.assertEqual(solucoes[1], solucoes[2])

    def test_unicidade_da_solucao(self):
        """Verifica detecção de solução única, múltiplas soluções e conflito."""
        # 1. Exemplo do PDF -> solução única
        pistas_unicas = matriz_para_cores(EXEMPLO_PDF)
        res_unica = verificar_unicidade(self.grafo, pistas_unicas)
        self.assertTrue(res_unica["unica"])
        self.assertEqual(res_unica["status"], "unica")

        # 2. Tabuleiro quase vazio (1 pista) -> múltiplas soluções
        matriz_multipla = [[0] * 9 for _ in range(9)]
        matriz_multipla[0][0] = 5
        res_mult = verificar_unicidade(self.grafo, matriz_para_cores(matriz_multipla))
        self.assertFalse(res_mult["unica"])
        self.assertEqual(res_mult["status"], "multiplas")

        # 3. Tabuleiro com conflito -> sem solução
        matriz_conflito = [[0] * 9 for _ in range(9)]
        matriz_conflito[0][0] = 5
        matriz_conflito[0][1] = 5
        res_conf = verificar_unicidade(self.grafo, matriz_para_cores(matriz_conflito))
        self.assertEqual(res_conf["status"], "sem_solucao")

    def test_validacao_detecta_erro_e_pista_alterada(self):
        """Validação deve identificar conflitos de adjacência e pistas modificadas."""
        pistas = matriz_para_cores(EXEMPLO_PDF)
        res = resolver_sudoku(self.grafo, pistas, algoritmo="mrv")
        solucao = dict(res["cores"])

        # Altera uma pista inicial propositalmente
        solucao[(0, 0)] = 9
        val = validar_coloracao(self.grafo, solucao, pistas)
        self.assertFalse(val["valida"])
        self.assertGreater(len(val["pistas_alteradas"]), 0)
        self.assertGreater(len(val["conflitos"]), 0)

    def test_comparacao_e_exportacao_png_networkx(self):
        """Testa comparação entre heurísticas e renderização PNG via NetworkX + Matplotlib."""
        pistas = matriz_para_cores(EXEMPLO_PDF)
        comp = comparar_algoritmos(self.grafo, pistas)
        self.assertEqual(len(comp), 3)
        self.assertTrue(all(item["resolvido"] for item in comp))

        res = resolver_sudoku(self.grafo, pistas, algoritmo="dsatur")
        for modo in ("vizinhanca", "completo"):
            png = gerar_imagem_grafo_png(
                self.grafo,
                res["cores"],
                pistas_iniciais=pistas,
                vertice_foco=(4, 4),
                modo=modo,
            )
            self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertGreater(len(png), 10000)

    def test_web_bridge_pyodide(self):
        """Valida todas as rotas JSON e exportação PNG Base64 da ponte usada pelo Pyodide."""
        info = json.loads(executar_rota_json("info", "{}"))
        self.assertTrue(info["ok"])
        self.assertEqual(info["dados"]["grafo"]["vertices"], 81)
        self.assertEqual(info["dados"]["grafo"]["arestas"], 810)

        gerar = json.loads(executar_rota_json("gerar", json.dumps({"qtd_pistas": 32})))
        self.assertTrue(gerar["ok"])
        tabuleiro = gerar["dados"]["tabuleiro"]
        self.assertEqual(sum(1 for l in tabuleiro for v in l if v != 0), 32)

        resolver = json.loads(
            executar_rota_json(
                "resolver",
                json.dumps({"tabuleiro": EXEMPLO_PDF, "algoritmo": "mrv", "registrar_passos": True}),
            )
        )
        self.assertTrue(resolver["ok"])
        self.assertTrue(resolver["dados"]["resolvido"])
        solucao = resolver["dados"]["solucao"]

        validar = json.loads(
            executar_rota_json(
                "validar",
                json.dumps({"tabuleiro": solucao, "pistas_iniciais": EXEMPLO_PDF}),
            )
        )
        self.assertTrue(validar["ok"])
        self.assertTrue(validar["dados"]["valida"])

        unicidade = json.loads(
            executar_rota_json("unicidade", json.dumps({"tabuleiro": EXEMPLO_PDF}))
        )
        self.assertTrue(unicidade["ok"])
        self.assertEqual(unicidade["dados"]["status"], "unica")

        comparar = json.loads(
            executar_rota_json("comparar", json.dumps({"tabuleiro": EXEMPLO_PDF}))
        )
        self.assertTrue(comparar["ok"])
        self.assertEqual(len(comparar["dados"]["resultados"]), 3)

        erro_pistas = json.loads(executar_rota_json("gerar", json.dumps({"qtd_pistas": 10})))
        self.assertFalse(erro_pistas["ok"])
        self.assertIn("17", erro_pistas["erro"])

        img_resp = json.loads(
            executar_grafo_imagem_base64(
                json.dumps(
                    {
                        "tabuleiro": solucao,
                        "pistas_iniciais": EXEMPLO_PDF,
                        "vertice_foco": [4, 4],
                        "modo": "vizinhanca",
                    }
                )
            )
        )
        self.assertTrue(img_resp["ok"])
        png_bytes = base64.b64decode(img_resp["imagem_base64"])
        self.assertTrue(png_bytes.startswith(b"\x89PNG\r\n\x1a\n"))


if __name__ == "__main__":
    unittest.main()
