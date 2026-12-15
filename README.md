# Sudoku por Coloração de Grafos — $G = (V, E)$

Projeto desenvolvido em Python para a **Atividade 4: Sudoku** (Teoria dos Grafos), modelando o tabuleiro $9 \times 9$ como um grafo simples de **81 vértices**, **810 arestas** e **grau regular 20**, resolvido por algoritmos de **coloração própria com 9 cores**.

> O relatório técnico exigido pela atividade está disponível em **[`RELATORIO.md`](RELATORIO.md)**.

---

## Funcionalidades Implementadas

### Requisitos obrigatórios
- Escolha da quantidade de pistas iniciais entre **17 e 81** (com controle deslizante, campo numérico e atalhos rápidos).
- Geração aleatória de tabuleiros $9 \times 9$ válidos (células vazias representadas por `0`) com garantia matemática de solução.
- Resolução automática por **coloração de grafos** preservando integralmente as pistas iniciais.
- **Distinção visual clara** entre pistas iniciais, números encontrados pelo algoritmo, jogadas manuais e conflitos — além do alternador **Cores do grafo** (9 cores aplicadas diretamente nas células).
- Exibição precisa do **tempo de execução (ms)** medido com `time.perf_counter()`.
- Interface web **responsiva**, funcional tanto no **computador** quanto no **celular**.

### Funcionalidades adicionais
- **Visualização passo a passo (animação)** do processo de coloração e retrocesso (*backtracking*), com controle de velocidade.
- **Representação gráfica interativa dos vértices e arestas** (SVG clicável com modo *Vizinhança de 20 arestas* e *Grafo completo de 810 arestas*).
- **Exportação de imagem em alta resolução (PNG)** gerada no servidor Python com **NetworkX + Matplotlib**.
- **Contagem de tentativas e retrocessos** realizados pelo algoritmo.
- **Verificação da unicidade da solução** (detecta se o tabuleiro tem solução única ou múltiplas soluções).
- **Modo manual completo** com teclado numérico integrado (toque no celular e teclado físico no PC) e detecção de conflitos em tempo real.
- **Comparação entre três heurísticas de coloração** no mesmo tabuleiro:
  1. **Backtracking + MRV** (vértice mais restrito)
  2. **DSATUR + Verificação Adiante + LCV**
  3. **Backtracking Sequencial** (ordem fixa sem heurística)

---

## Visualização do Grafo (NetworkX + Matplotlib)

![Grafo do Sudoku - Vizinhança](docs/grafo_vizinhanca.png)

---

## Estrutura do Projeto

```text
projeto-sudoku/
├── app.py                     # Servidor web FastAPI e endpoints da API
├── sudoku_core/
│   ├── __init__.py
│   ├── grafo.py               # Modelagem G = (V, E), matriz 9x9 e validação
│   ├── algoritmos.py          # Gerador, MRV, DSATUR+FC, Sequencial e unicidade
│   └── visualizacao.py        # Renderização do grafo em PNG (NetworkX + Matplotlib)
├── static/
│   ├── index.html             # Interface web responsiva (PC e celular)
│   ├── style.css              # Design editorial claro e responsivo
│   └── app.js                 # Interatividade, modo manual, animação e grafo SVG
├── tests/
│   └── test_sudoku.py         # Testes automatizados do núcleo e visualização
├── docs/
│   ├── grafo_vizinhanca.png   # Exemplo de vizinhança gerado via NetworkX
│   └── grafo_completo.png     # Exemplo do grafo completo (810 arestas)
├── teste_grafo_sudoku.py      # Protótipo original mantido intacto
├── RELATORIO.md               # Relatório explicativo da atividade
├── requirements.txt           # Dependências Python
└── render.yaml                # Manifesto de deploy gratuito no Render
```

---

## Como Executar Localmente

1. **Instale as dependências:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Inicie a aplicação:**
   ```bash
   python3 app.py
   ```
   *(ou `uvicorn app:app --reload`)*

3. **Acesse no navegador:**
   - Computador: `http://localhost:8000`
   - Celular na mesma rede Wi-Fi: `http://<IP-DO-SEU-PC>:8000`

4. **Executar os testes automatizados:**
   ```bash
   python3 -m unittest discover -s tests -v
   ```

---

## Como Publicar Gratuitamente (Link de Acesso para Entrega)

O repositório já inclui [`render.yaml`](render.yaml) configurado para publicação em nuvem:

1. Acesse [render.com](https://render.com) e faça login com sua conta do GitHub.
2. Clique em **New → Blueprint** (ou **Web Service**) e selecione o repositório `juniormunhoz/projeto-sudoku`.
3. O Render detectará automaticamente o `render.yaml` (`pip install -r requirements.txt` e `uvicorn app:app --host 0.0.0.0 --port $PORT`).
4. Ao concluir o deploy, você receberá um link público HTTPS acessível tanto pelo computador quanto pelo celular para entregar na atividade.
