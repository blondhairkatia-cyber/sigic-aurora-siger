# -*- coding: utf-8 -*-
"""
=====================================================================
 SIGIC - Sistema Inteligente de Gerenciamento da Infraestrutura da Colonia
 Base marciana: AURORA SIGER
 Autor: Fhilipe Gasques Gregorio - RM 574609
=====================================================================
 ARQUIVO PRINCIPAL DO SISTEMA (execute este arquivo):

        python codigo_fonte.py

 Usa SOMENTE a biblioteca padrao do Python (math e os). Nenhuma
 biblioteca externa precisa ser instalada.

 O que o sistema faz:
   1. Representa a infraestrutura da colonia como um GRAFO
      (modulos = vertices, conexoes = arestas com pesos).
   2. Guarda os dados em listas, matrizes, tuplas e dicionarios.
   3. Calcula caminhos minimos com DIJKSTRA (por distancia, perda de
      energia ou tempo de transmissao).
   4. Explora a rede com BFS (busca em largura) e DFS (busca em
      profundidade).
   5. Detecta conexoes criticas (pontes) e modulos criticos (pontos
      de articulacao).
   6. Analisa a eficiencia da rede e simula situacoes operacionais
      (manutencao, falha de cabo, tempestade de poeira, crescimento).
   7. Aplica modelagem matematica e otimizacao (derivadas).
=====================================================================
"""

import math
import os

# ---------------------------------------------------------------------
# 1. DADOS DA COLONIA
# ---------------------------------------------------------------------

# Duracao de um "sol" (dia marciano) em horas.
HORAS_POR_SOL = 24.6

# TUPLAS: informacoes FIXAS de cada modulo (nao mudam durante a execucao).
# Formato: sigla -> (nome, funcao principal, setor)
# Usamos tupla porque e imutavel: protege dados que nunca devem ser alterados.
MODULOS_FIXOS = {
    "SOL": ("Usina Solar", "Gera energia para a base", "Energia"),
    "ARM": ("Armazenamento de Energia", "Guarda e distribui a energia gerada", "Energia"),
    "CTL": ("Centro de Controle", "Monitora e coordena as operacoes", "Operacao"),
    "HAB": ("Habitacao", "Acomodacao e suporte a vida da tripulacao", "Vida"),
    "OXI": ("Producao de Oxigenio", "Gera e distribui oxigenio", "Vida"),
    "AGR": ("Agricultura", "Producao de alimentos", "Vida"),
    "MED": ("Suporte Medico", "Atendimento e monitoramento de saude", "Vida"),
    "COM": ("Comunicacao", "Troca de dados entre modulos e com a Terra", "Operacao"),
    "LAB": ("Laboratorio Cientifico", "Pesquisa de materiais e condicoes marcianas", "Ciencia"),
}

# DICIONARIO de dicionarios: dados que MUDAM durante a operacao.
# consumo_kw       -> consumo normal do modulo (kW)
# consumo_min_kw   -> consumo minimo em modo de sobrevivencia (kW)
# prioridade       -> 1 (baixa) a 5 (vital para a sobrevivencia)
# capacidade_kwh   -> energia que o modulo consegue armazenar (kWh)
# comunicacao      -> mensagens trocadas por hora com o resto da rede
# status           -> "ativo", "manutencao" ou "alerta"
DADOS_INICIAIS = {
    "SOL": {"consumo_kw": 2, "consumo_min_kw": 2, "prioridade": 5, "capacidade_kwh": 0, "comunicacao": 10, "status": "ativo"},
    "ARM": {"consumo_kw": 5, "consumo_min_kw": 3, "prioridade": 5, "capacidade_kwh": 2000, "comunicacao": 20, "status": "ativo"},
    "CTL": {"consumo_kw": 30, "consumo_min_kw": 15, "prioridade": 5, "capacidade_kwh": 10, "comunicacao": 120, "status": "ativo"},
    "HAB": {"consumo_kw": 45, "consumo_min_kw": 25, "prioridade": 5, "capacidade_kwh": 20, "comunicacao": 30, "status": "ativo"},
    "OXI": {"consumo_kw": 50, "consumo_min_kw": 35, "prioridade": 5, "capacidade_kwh": 100, "comunicacao": 25, "status": "ativo"},
    "AGR": {"consumo_kw": 40, "consumo_min_kw": 20, "prioridade": 4, "capacidade_kwh": 50, "comunicacao": 15, "status": "ativo"},
    "MED": {"consumo_kw": 20, "consumo_min_kw": 10, "prioridade": 5, "capacidade_kwh": 30, "comunicacao": 40, "status": "ativo"},
    "COM": {"consumo_kw": 25, "consumo_min_kw": 8, "prioridade": 4, "capacidade_kwh": 10, "comunicacao": 200, "status": "ativo"},
    "LAB": {"consumo_kw": 35, "consumo_min_kw": 0, "prioridade": 2, "capacidade_kwh": 15, "comunicacao": 60, "status": "ativo"},
}

# Potencia que a usina solar gera em condicoes normais (kW).
GERACAO_SOLAR_KW = 320

# DICIONARIO: tipo de cabo -> coeficiente de perda k (por metro).
# A perda de energia num cabo de comprimento d segue p(d) = 1 - e^(-k*d).
CABOS = {
    "reforcado": 0.0001,  # cabo novo e blindado: perde pouco
    "padrao": 0.0002,     # cabo comum
    "antigo": 0.0005,     # cabo da primeira fase da colonia: perde mais
}

# LISTA de TUPLAS: as conexoes (arestas) do grafo.
# Formato: (modulo A, modulo B, distancia em metros, tipo de cabo)
CONEXOES = [
    ("SOL", "ARM", 400, "reforcado"),
    ("ARM", "CTL", 150, "padrao"),
    ("ARM", "OXI", 120, "reforcado"),
    ("ARM", "HAB", 200, "antigo"),
    ("CTL", "HAB", 100, "padrao"),
    ("CTL", "COM", 80, "padrao"),
    ("CTL", "MED", 130, "padrao"),
    ("HAB", "MED", 90, "padrao"),
    ("HAB", "AGR", 160, "padrao"),
    ("OXI", "HAB", 110, "reforcado"),
    ("OXI", "AGR", 140, "padrao"),
    ("COM", "MED", 170, "antigo"),
    ("COM", "LAB", 220, "padrao"),
]

# LISTA com a ordem dos modulos: define o indice de cada um na matriz.
ORDEM = ["SOL", "ARM", "CTL", "HAB", "OXI", "AGR", "MED", "COM", "LAB"]

# Criterios de peso que o Dijkstra pode usar.
CRITERIOS = {
    "1": ("distancia", "Distancia (metros)"),
    "2": ("perda", "Perda de energia (cabos)"),
    "3": ("tempo", "Tempo de transmissao (ms)"),
}

PASTA_AUX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arquivos_auxiliares")
ARQUIVO_HISTORICO = os.path.join(PASTA_AUX, "historico_simulacoes.txt")

# Estado da simulacao (comeca igual aos dados iniciais).
modulos = {}            # dicionario: sigla -> dados que mudam
conexoes_cortadas = []  # lista de conexoes desligadas por falha (pares ordenados)
geracao_atual_kw = GERACAO_SOLAR_KW


def restaurar_estado():
    """Volta a colonia ao estado inicial (copia os dicionarios)."""
    global geracao_atual_kw
    modulos.clear()
    for sigla, dados in DADOS_INICIAIS.items():
        modulos[sigla] = dict(dados)  # copia para nao alterar os dados originais
    conexoes_cortadas.clear()
    geracao_atual_kw = GERACAO_SOLAR_KW


# ---------------------------------------------------------------------
# 2. REPRESENTACAO DO GRAFO (lista e matriz de adjacencia)
# ---------------------------------------------------------------------

def nome(sigla):
    """Nome completo do modulo a partir da sigla (le a tupla fixa)."""
    return MODULOS_FIXOS[sigla][0]


def par(a, b):
    """Par ordenado (a, b) usado para identificar uma conexao sem depender da ordem."""
    return (a, b) if a < b else (b, a)


def perda_da_conexao(distancia, tipo):
    """Fracao da energia perdida no cabo: p(d) = 1 - e^(-k*d)."""
    return 1 - math.exp(-CABOS[tipo] * distancia)


def tempo_da_conexao(distancia):
    """Tempo de transmissao de dados (ms): 0,5 ms do equipamento + 1 ms a cada 100 m."""
    return 0.5 + distancia / 100


def montar_lista_adjacencia():
    """
    LISTA DE ADJACENCIA (dicionario de listas): para cada modulo, a lista dos
    vizinhos com os pesos da conexao. E a estrutura usada pelos algoritmos,
    porque percorrer so os vizinhos de verdade e mais rapido que varrer a matriz.
    Conexoes cortadas por falha ficam de fora.
    """
    adjacencia = {sigla: [] for sigla in ORDEM}
    for a, b, distancia, tipo in CONEXOES:
        if par(a, b) in conexoes_cortadas:
            continue
        dados = {"distancia": distancia, "tipo": tipo,
                 "perda": CABOS[tipo] * distancia,  # peso aditivo: -ln(1 - p) = k*d
                 "tempo": tempo_da_conexao(distancia)}
        adjacencia[a].append((b, dados))
        adjacencia[b].append((a, dados))
    return adjacencia


def montar_matriz_adjacencia():
    """
    MATRIZ DE ADJACENCIA (lista de listas): matriz[i][j] = distancia entre os
    modulos ORDEM[i] e ORDEM[j] (0 = sem conexao direta). Facilita ver todas
    as relacoes de uma vez e consultar uma conexao em tempo constante.
    """
    n = len(ORDEM)
    matriz = [[0] * n for _ in range(n)]
    for a, b, distancia, _tipo in CONEXOES:
        if par(a, b) in conexoes_cortadas:
            continue
        i, j = ORDEM.index(a), ORDEM.index(b)
        matriz[i][j] = distancia
        matriz[j][i] = distancia
    return matriz


# ---------------------------------------------------------------------
# 3. ALGORITMOS DE REDES
# ---------------------------------------------------------------------

def pode_passar(sigla, origem, destino):
    """Modulo em manutencao nao repassa energia/dados (so pode ser origem ou destino)."""
    return modulos[sigla]["status"] != "manutencao" or sigla in (origem, destino)


def dijkstra(origem, criterio, destino=None):
    """
    ALGORITMO DE DIJKSTRA: menor custo da origem ate todos os modulos.
    criterio: "distancia", "perda" ou "tempo" (o peso usado nas arestas).
    Devolve dois dicionarios: custo[modulo] e anterior[modulo] (para montar a rota).
    Implementacao simples com listas, como visto em aula: a cada passo escolhe
    o modulo ainda nao visitado de menor custo.
    """
    adjacencia = montar_lista_adjacencia()
    custo = {sigla: math.inf for sigla in ORDEM}
    anterior = {sigla: None for sigla in ORDEM}
    custo[origem] = 0
    visitados = []

    while len(visitados) < len(ORDEM):
        # escolhe o nao visitado de menor custo
        atual, menor = None, math.inf
        for sigla in ORDEM:
            if sigla not in visitados and custo[sigla] < menor:
                atual, menor = sigla, custo[sigla]
        if atual is None:          # o resto e inalcancavel
            break
        visitados.append(atual)
        if atual != origem and not pode_passar(atual, origem, destino):
            continue               # chegou nele, mas ele nao repassa
        for vizinho, dados in adjacencia[atual]:
            novo = custo[atual] + dados[criterio]
            if novo < custo[vizinho]:
                custo[vizinho] = novo
                anterior[vizinho] = atual
    return custo, anterior


def montar_caminho(anterior, destino):
    """Reconstroi a rota andando de tras para frente pelo dicionario 'anterior'."""
    caminho = []
    atual = destino
    while atual is not None:
        caminho.insert(0, atual)
        atual = anterior[atual]
    return caminho


def resumo_do_caminho(caminho):
    """Distancia total, eficiencia de entrega de energia e tempo de uma rota."""
    adjacencia = montar_lista_adjacencia()
    distancia, soma_kd, tempo = 0, 0.0, 0.0
    for i in range(len(caminho) - 1):
        for vizinho, dados in adjacencia[caminho[i]]:
            if vizinho == caminho[i + 1]:
                distancia += dados["distancia"]
                soma_kd += dados["perda"]
                tempo += dados["tempo"]
                break
    eficiencia = math.exp(-soma_kd)  # fracao da energia que chega ao destino
    return distancia, eficiencia, tempo


def bfs(origem):
    """
    BUSCA EM LARGURA (BFS): visita a rede por "camadas" (quantos saltos de
    distancia da origem). Usa uma LISTA como fila (primeiro a entrar, primeiro a sair).
    Devolve a ordem de visita e o numero de saltos ate cada modulo.
    """
    adjacencia = montar_lista_adjacencia()
    saltos = {origem: 0}
    fila = [origem]
    ordem = []
    while fila:
        atual = fila.pop(0)
        ordem.append(atual)
        if not pode_passar(atual, origem, None):
            continue  # modulo em manutencao: e alcancado, mas nao repassa adiante
        for vizinho, _dados in adjacencia[atual]:
            if vizinho not in saltos:
                saltos[vizinho] = saltos[atual] + 1
                fila.append(vizinho)
    return ordem, saltos


def dfs(origem, adjacencia=None, visitados=None):
    """
    BUSCA EM PROFUNDIDADE (DFS), recursiva: segue um caminho ate o fim antes
    de voltar. Mostra como os modulos estao encadeados e serve para achar
    componentes conectados.
    """
    if adjacencia is None:
        adjacencia = montar_lista_adjacencia()
    if visitados is None:
        visitados = []
    visitados.append(origem)
    for vizinho, _dados in adjacencia[origem]:
        if vizinho not in visitados:
            dfs(vizinho, adjacencia, visitados)
    return visitados


def alcancaveis_sem(origem, aresta_removida=None, vertice_removido=None):
    """Quais modulos a origem alcanca se tirarmos uma conexao ou um modulo (usa BFS)."""
    adjacencia = montar_lista_adjacencia()
    visitados = [origem]
    fila = [origem]
    while fila:
        atual = fila.pop(0)
        for vizinho, _dados in adjacencia[atual]:
            if vizinho == vertice_removido or vizinho in visitados:
                continue
            if aresta_removida and par(atual, vizinho) == aresta_removida:
                continue
            visitados.append(vizinho)
            fila.append(vizinho)
    return visitados


def conexoes_criticas():
    """
    PONTES: conexoes que, se falharem, dividem a rede em duas partes.
    Para cada conexao ativa: tira ela e verifica (BFS) se ainda da para chegar a todos.
    """
    criticas = []
    for a, b, distancia, _tipo in CONEXOES:
        if par(a, b) in conexoes_cortadas:
            continue
        alcance = alcancaveis_sem(a, aresta_removida=par(a, b))
        if b not in alcance:
            isolados = [s for s in ORDEM if s not in alcance]
            criticas.append((a, b, distancia, isolados))
    return criticas


def modulos_criticos():
    """
    PONTOS DE ARTICULACAO: modulos cuja parada desconecta outros modulos.
    Para cada modulo: tira ele e conta quantos os outros ainda alcancam.
    """
    criticos = []
    for sigla in ORDEM:
        outros = [s for s in ORDEM if s != sigla]
        alcance = alcancaveis_sem(outros[0], vertice_removido=sigla)
        if len(alcance) < len(outros):
            isolados = [s for s in outros if s not in alcance]
            criticos.append((sigla, isolados))
    return criticos


# ---------------------------------------------------------------------
# 4. ANALISE DE EFICIENCIA E DISTRIBUICAO DE ENERGIA
# ---------------------------------------------------------------------

def rotas_de_energia():
    """Melhor rota (menor perda) do Armazenamento ate cada modulo: lista de tuplas."""
    custo, anterior = dijkstra("ARM", "perda")
    rotas = []
    for sigla in ORDEM:
        if sigla == "ARM":
            continue
        if custo[sigla] == math.inf:
            rotas.append((sigla, None, 0.0))
        else:
            rotas.append((sigla, montar_caminho(anterior, sigla), math.exp(-custo[sigla])))
    return rotas


def perda_total_kw():
    """Energia perdida nos cabos (kW) para atender o consumo normal dos modulos ativos."""
    total = 0.0
    for sigla, caminho, eficiencia in rotas_de_energia():
        if caminho and modulos[sigla]["status"] != "manutencao":
            consumo = modulos[sigla]["consumo_kw"]
            total += consumo / eficiencia - consumo
    return total


def distribuir_energia(potencia_disponivel):
    """
    OTIMIZACAO GULOSA por prioridade (usada em emergencias):
      1a rodada: garante o consumo MINIMO dos modulos, do mais prioritario ao menos.
      2a rodada: completa ate o consumo NORMAL, na mesma ordem.
    A energia que cada modulo "custa" inclui a perda da rota (Dijkstra por perda).
    Devolve um dicionario sigla -> (kW entregue, situacao) e a sobra.
    """
    eficiencia = {sigla: ef for sigla, caminho, ef in rotas_de_energia() if caminho}
    eficiencia["ARM"] = 1.0
    ordem = sorted([s for s in ORDEM if modulos[s]["status"] != "manutencao" and s in eficiencia],
                   key=lambda s: (-modulos[s]["prioridade"], -modulos[s]["consumo_min_kw"]))
    entregue = {s: 0.0 for s in ordem}
    sobra = potencia_disponivel

    for s in ordem:  # 1a rodada: minimo de sobrevivencia
        precisa = modulos[s]["consumo_min_kw"] / eficiencia[s]
        if precisa <= sobra:
            entregue[s] = modulos[s]["consumo_min_kw"]
            sobra -= precisa
    for s in ordem:  # 2a rodada: completa ate o normal
        if entregue[s] == 0 and modulos[s]["consumo_min_kw"] > 0:
            continue  # nem o minimo coube: fica desligado
        falta = modulos[s]["consumo_kw"] - entregue[s]
        custo = falta / eficiencia[s]
        if custo <= sobra:
            entregue[s] += falta
            sobra -= custo
        else:  # entrega o que der
            entregue[s] += sobra * eficiencia[s]
            sobra = 0

    resultado = {}
    for s in ordem:
        if entregue[s] >= modulos[s]["consumo_kw"] - 1e-9:
            situacao = "normal"
        elif entregue[s] >= modulos[s]["consumo_min_kw"] and entregue[s] > 0:
            situacao = "economia"
        else:
            situacao = "DESLIGADO"
        resultado[s] = (entregue[s], situacao)
    return resultado, sobra


# ---------------------------------------------------------------------
# 5. MODELAGEM MATEMATICA
# ---------------------------------------------------------------------

def consumo_total_kw():
    return sum(d["consumo_kw"] for s, d in modulos.items() if d["status"] != "manutencao")


def modelo_crescimento(c0, r, t):
    """Consumo da base apos t sols: C(t) = C0 * e^(r*t). Derivada: C'(t) = r * C(t)."""
    c = c0 * math.exp(r * t)
    return c, r * c


def sol_do_limite(c0, r, geracao):
    """Quando o consumo alcanca a geracao: C(t*) = G  ->  t* = ln(G / C0) / r."""
    if c0 >= geracao:
        return 0.0
    return math.log(geracao / c0) / r


def custo_armazenamento(n, a, b):
    """f(n) = A*n + B/n : manter n baterias (A cada) + perdas que caem com baterias mais perto (B/n)."""
    return a * n + b / n


# ---------------------------------------------------------------------
# 6. TELAS DO MENU (entrada e saida)
# ---------------------------------------------------------------------

def linha(caractere="-", tamanho=70):
    print(caractere * tamanho)


def titulo(texto):
    print()
    linha("=")
    print(" " + texto)
    linha("=")


def pausa():
    input("\n[Enter] para voltar ao menu...")


def escolher_modulo(pergunta):
    """Mostra os modulos numerados e devolve a sigla escolhida (ou None)."""
    for i, sigla in enumerate(ORDEM, start=1):
        print(f"  {i}. {nome(sigla)} ({sigla})")
    resposta = input(pergunta).strip().upper()
    if not resposta:
        return None
    if resposta.isdigit() and 1 <= int(resposta) <= len(ORDEM):
        return ORDEM[int(resposta) - 1]
    if resposta in MODULOS_FIXOS:
        return resposta
    print("  Opcao invalida.")
    return None


def escolher_criterio():
    print("Criterio do caminho minimo:")
    for chave, (_c, descricao) in CRITERIOS.items():
        print(f"  {chave}. {descricao}")
    resposta = input("Escolha (1-3) [1]: ").strip() or "1"
    return CRITERIOS.get(resposta, CRITERIOS["1"])[0]


def ler_numero(pergunta, padrao):
    texto = input(f"{pergunta} [{padrao}]: ").strip().replace(",", ".")
    if not texto:
        return padrao
    try:
        return float(texto)
    except ValueError:
        print(f"  Valor invalido, usando {padrao}.")
        return padrao


def registrar(texto):
    """Guarda o resultado das simulacoes em arquivos_auxiliares/historico_simulacoes.txt."""
    os.makedirs(PASTA_AUX, exist_ok=True)
    with open(ARQUIVO_HISTORICO, "a", encoding="utf-8") as arquivo:
        arquivo.write(texto + "\n")


def tela_visualizar():
    titulo("1. MAPA DA REDE DA AURORA SIGER")
    print(r"""
                                     [SOL] Usina Solar
                                       |  400 m
 [LAB]--220--[COM]--80--[CTL]--150--[ARM]--120--[OXI]
                \        /   \         |       /    \
             170 \  130 /     \ 100    | 200  / 110  \ 140
                  \    /       \       |     /        \
                  [MED]---------90----[HAB]----160----[AGR]
""")
    print("LISTA DE ADJACENCIA (vizinho: distancia | perda no cabo | tempo):")
    adjacencia = montar_lista_adjacencia()
    for sigla in ORDEM:
        vizinhos = ", ".join(
            f"{v} ({d['distancia']} m | {perda_da_conexao(d['distancia'], d['tipo']) * 100:.1f}% | {d['tempo']:.1f} ms)"
            for v, d in adjacencia[sigla])
        print(f"  {sigla}: {vizinhos or '(sem conexao)'}")
    print("\nMATRIZ DE ADJACENCIA (distancia em metros; 0 = sem conexao direta):")
    matriz = montar_matriz_adjacencia()
    print("      " + "".join(f"{s:>6}" for s in ORDEM))
    for i, sigla in enumerate(ORDEM):
        print(f"  {sigla} " + "".join(f"{valor:>6}" for valor in matriz[i]))
    if conexoes_cortadas:
        print("\n  ATENCAO: conexoes cortadas por falha: " + ", ".join(f"{a}-{b}" for a, b in conexoes_cortadas))
    pausa()


def tela_consultar():
    titulo("2. CONSULTAR MODULO")
    sigla = escolher_modulo("Qual modulo? (numero ou sigla): ")
    if not sigla:
        return pausa()
    nome_modulo, funcao, setor = MODULOS_FIXOS[sigla]  # desempacotando a tupla
    d = modulos[sigla]
    adjacencia = montar_lista_adjacencia()
    linha()
    print(f" {nome_modulo} ({sigla}) - setor {setor}")
    print(f" Funcao.................: {funcao}")
    print(f" Status.................: {d['status']}")
    print(f" Prioridade operacional.: {d['prioridade']} de 5")
    print(f" Consumo normal.........: {d['consumo_kw']} kW (minimo {d['consumo_min_kw']} kW)")
    print(f" Capacidade armazenam...: {d['capacidade_kwh']} kWh")
    print(f" Necessidade comunicacao: {d['comunicacao']} mensagens/hora")
    print(f" Conexoes diretas.......: " + ", ".join(f"{v} ({x['distancia']} m)" for v, x in adjacencia[sigla]))
    if sigla != "ARM":
        custo, anterior = dijkstra("ARM", "perda", sigla)
        if custo[sigla] < math.inf:
            caminho = montar_caminho(anterior, sigla)
            print(f" Energia vem por........: {' -> '.join(caminho)} "
                  f"(chega {math.exp(-custo[sigla]) * 100:.1f}% da energia enviada)")
    linha()
    pausa()


def tela_caminho_minimo():
    titulo("3. CAMINHO MINIMO (DIJKSTRA)")
    origem = escolher_modulo("Origem (numero ou sigla): ")
    if not origem:
        return pausa()
    destino = escolher_modulo("Destino (numero ou sigla): ")
    if not destino:
        return pausa()
    criterio = escolher_criterio()
    custo, anterior = dijkstra(origem, criterio, destino)
    if custo[destino] == math.inf:
        print(f"\n  Nao existe rota de {nome(origem)} ate {nome(destino)} com a rede atual.")
        return pausa()
    caminho = montar_caminho(anterior, destino)
    distancia, eficiencia, tempo = resumo_do_caminho(caminho)
    print(f"\n Melhor rota por {criterio}: {' -> '.join(caminho)}")
    print("   " + " -> ".join(nome(s) for s in caminho))
    print(f"   Distancia total......: {distancia} m")
    print(f"   Energia que chega....: {eficiencia * 100:.2f}% (perde {100 - eficiencia * 100:.2f}% nos cabos)")
    print(f"   Tempo de transmissao.: {tempo:.1f} ms")
    print(f"   Saltos...............: {len(caminho) - 1}")
    # comparacao com os outros criterios (otimizacao de rotas)
    print("\n Comparando os 3 criterios:")
    for _chave, (c, descricao) in CRITERIOS.items():
        _custo, ant = dijkstra(origem, c, destino)
        rota = montar_caminho(ant, destino)
        dist, ef, tmp = resumo_do_caminho(rota)
        print(f"   {descricao:<28} {' -> '.join(rota):<26} {dist:>5} m  {ef * 100:6.2f}%  {tmp:5.1f} ms")
    pausa()


def tela_energia_medico():
    titulo("4. EXEMPLO: ENERGIA DO ARMAZENAMENTO ATE O SUPORTE MEDICO")
    custo, anterior = dijkstra("ARM", "perda", "MED")
    if custo["MED"] == math.inf:
        print("  O Suporte Medico esta sem rota de energia! Verifique as falhas simuladas.")
        return pausa()
    caminho = montar_caminho(anterior, "MED")
    distancia, eficiencia, tempo = resumo_do_caminho(caminho)
    consumo = modulos["MED"]["consumo_kw"]
    print(f" Rota de menor perda: {' -> '.join(nome(s) for s in caminho)}")
    print(f" Distancia: {distancia} m | energia que chega: {eficiencia * 100:.2f}%")
    print(f" Para entregar {consumo} kW, o Armazenamento envia {consumo / eficiencia:.2f} kW "
          f"(perda de {consumo / eficiencia - consumo:.2f} kW).")
    _c, ant = dijkstra("ARM", "distancia", "MED")
    curta = montar_caminho(ant, "MED")
    d2, e2, _t = resumo_do_caminho(curta)
    if curta != caminho:
        print(f"\n Obs.: a rota MAIS CURTA seria {' -> '.join(curta)} ({d2} m), mas perde mais "
              f"({100 - e2 * 100:.2f}% contra {100 - eficiencia * 100:.2f}%) por causa do cabo.")
    pausa()


def tela_explorar():
    titulo("5. EXPLORAR A REDE (BFS e DFS)")
    origem = escolher_modulo("Comecar por qual modulo? (numero ou sigla) [ARM]: ") or "ARM"
    ordem, saltos = bfs(origem)
    print(f"\n BFS (busca em largura) a partir de {origem}:")
    print("   Ordem de visita: " + " -> ".join(ordem))
    maior = max(saltos.values())
    for nivel in range(maior + 1):
        camada = [s for s in ordem if saltos[s] == nivel]
        print(f"   {nivel} salto(s): {', '.join(camada)}")
    print(f"\n DFS (busca em profundidade) a partir de {origem}:")
    print("   Ordem de visita: " + " -> ".join(dfs(origem)))
    sem_acesso = [s for s in ORDEM if s not in saltos]
    if sem_acesso:
        print(f"\n ATENCAO: sem ligacao com {origem}: {', '.join(sem_acesso)}")
    else:
        print(f"\n Todos os {len(ORDEM)} modulos estao conectados a {origem}.")
    pausa()


def tela_criticas():
    titulo("6. CONEXOES E MODULOS CRITICOS")
    pontes = conexoes_criticas()
    print(" Conexoes criticas (se o cabo falhar, a rede se divide):")
    if not pontes:
        print("   Nenhuma: toda conexao tem um caminho alternativo.")
    for a, b, distancia, isolados in pontes:
        print(f"   {a} - {b} ({distancia} m): isola {', '.join(nome(s) for s in isolados)}")
    print("\n Modulos criticos (se pararem, outros ficam isolados):")
    criticos = modulos_criticos()
    if not criticos:
        print("   Nenhum.")
    for sigla, isolados in criticos:
        print(f"   {nome(sigla)} ({sigla}): isola {', '.join(nome(s) for s in isolados)}")
    print("\n Sugestao: duplicar (redundancia) as conexoes criticas, comecando pela que")
    print(" isola o modulo de maior prioridade.")
    pausa()


def tela_eficiencia():
    titulo("7. EFICIENCIA OPERACIONAL DA REDE")
    n_v = len(ORDEM)
    ativas = [c for c in CONEXOES if par(c[0], c[1]) not in conexoes_cortadas]
    n_a = len(ativas)
    print(f" Modulos (vertices): {n_v} | conexoes ativas (arestas): {n_a}")
    print(f" Grau medio: {2 * n_a / n_v:.2f} conexoes por modulo")
    print(f" Densidade: {2 * n_a / (n_v * (n_v - 1)) * 100:.1f}% das ligacoes possiveis")
    # diametro em saltos (maior BFS)
    diametro = 0
    for s in ORDEM:
        _o, saltos = bfs(s)
        diametro = max(diametro, max(saltos.values()))
    print(f" Diametro da rede: {diametro} saltos (pior caso entre dois modulos)")
    print("\n Energia do Armazenamento ate cada modulo (rota de menor perda):")
    print(f"   {'Modulo':<26}{'Rota':<22}{'Chega':>8}{'Perda kW':>10}")
    for sigla, caminho, eficiencia in rotas_de_energia():
        if not caminho:
            print(f"   {nome(sigla):<26}{'SEM ROTA':<22}")
            continue
        consumo = modulos[sigla]["consumo_kw"] if modulos[sigla]["status"] != "manutencao" else 0
        print(f"   {nome(sigla):<26}{'-'.join(caminho):<22}{eficiencia * 100:7.2f}%{consumo / eficiencia - consumo:10.2f}")
    consumo = consumo_total_kw()
    perda = perda_total_kw()
    print(f"\n Consumo total: {consumo:.1f} kW | perda nos cabos: {perda:.2f} kW")
    print(f" Eficiencia global de distribuicao: {consumo / (consumo + perda) * 100:.2f}%")
    print(f" Geracao solar: {geracao_atual_kw:.0f} kW | folga: {geracao_atual_kw - consumo - perda:.1f} kW")
    pausa()


def tela_modelagem():
    titulo("8. MODELAGEM MATEMATICA E OTIMIZACAO")
    print(" (A) CRESCIMENTO DO CONSUMO ENERGETICO")
    print("     C(t) = C0 * e^(r*t)      C'(t) = r * C(t)")
    c0 = consumo_total_kw() + perda_total_kw()
    r = ler_numero("     Taxa de crescimento r por sol", 0.002)
    if r <= 0:
        print("     r precisa ser maior que zero; usando 0.002.")
        r = 0.002
    print(f"     C0 = {c0:.1f} kW (consumo + perdas hoje) | geracao G = {geracao_atual_kw:.0f} kW")
    print(f"     {'sol':>6}{'C(t) kW':>12}{'C`(t) kW/sol':>16}")
    for t in (0, 25, 50, 75, 100, 150):
        c, derivada = modelo_crescimento(c0, r, t)
        aviso = "  <- passou da geracao!" if c > geracao_atual_kw else ""
        print(f"     {t:>6}{c:>12.1f}{derivada:>16.3f}{aviso}")
    t_limite = sol_do_limite(c0, r, geracao_atual_kw)
    print(f"     A geracao acaba no sol t* = ln(G/C0)/r = {t_limite:.0f} (~{t_limite / 30:.1f} meses marcianos de 30 sols).")
    print("     Antes disso a colonia precisa ampliar a usina ou reduzir consumo.")

    print("\n (B) OTIMIZACAO: QUANTAS BATERIAS DISTRIBUIDAS?")
    print("     f(n) = A*n + B/n      f'(n) = A - B/n^2 = 0  ->  n* = raiz(B/A)")
    a = ler_numero("     A = custo de manter uma bateria (kWh/sol, aquecimento e manutencao)", 15.0)
    b = perda_total_kw() * HORAS_POR_SOL
    print(f"     B = perda diaria com 1 armazenamento central = {perda_total_kw():.2f} kW x {HORAS_POR_SOL} h = {b:.1f} kWh/sol")
    n_otimo = math.sqrt(b / a)
    candidatos = [max(1, math.floor(n_otimo)), max(1, math.ceil(n_otimo))]
    melhor = min(candidatos, key=lambda n: custo_armazenamento(n, a, b))
    print(f"     n* = raiz({b:.1f}/{a:.1f}) = {n_otimo:.2f}  ->  f''(n) = 2B/n^3 > 0, entao e um MINIMO")
    for n in sorted(set([1, 2] + candidatos + [candidatos[-1] + 2])):
        marca = "  <- melhor numero inteiro" if n == melhor else ""
        print(f"     n = {n}: f(n) = {custo_armazenamento(n, a, b):7.1f} kWh/sol{marca}")
    economia = custo_armazenamento(1, a, b) - custo_armazenamento(melhor, a, b)
    print(f"     Com {melhor} baterias a colonia economiza {economia:.1f} kWh por sol em relacao a 1 central.")
    registrar(f"[modelagem] r={r} t*={t_limite:.0f} sols | A={a} B={b:.1f} n*={n_otimo:.2f} melhor={melhor}")
    pausa()


def tela_simulacoes():
    global geracao_atual_kw
    while True:
        titulo("9. SIMULAR SITUACOES OPERACIONAIS")
        print("  1. Colocar um modulo em manutencao / reativar")
        print("  2. Falha em uma conexao (cabo rompido) / consertar")
        print("  3. Tempestade de poeira (geracao solar cai)")
        print("  4. Marcar modulo em ALERTA")
        print("  5. Restaurar a colonia ao estado inicial")
        print("  0. Voltar")
        opcao = input("Escolha: ").strip()
        if opcao == "0":
            return
        if opcao == "1":
            sigla = escolher_modulo("Modulo: ")
            if sigla:
                novo = "ativo" if modulos[sigla]["status"] == "manutencao" else "manutencao"
                modulos[sigla]["status"] = novo
                print(f"\n  {nome(sigla)} agora esta: {novo}.")
                mostrar_impacto(f"{sigla} -> {novo}")
        elif opcao == "2":
            print("Conexoes:")
            for i, (a, b, d, t) in enumerate(CONEXOES, start=1):
                estado = "CORTADA" if par(a, b) in conexoes_cortadas else "ok"
                print(f"  {i:>2}. {a}-{b} ({d} m, cabo {t}) [{estado}]")
            resposta = input("Numero da conexao: ").strip()
            if resposta.isdigit() and 1 <= int(resposta) <= len(CONEXOES):
                a, b, _d, _t = CONEXOES[int(resposta) - 1]
                if par(a, b) in conexoes_cortadas:
                    conexoes_cortadas.remove(par(a, b))
                    print(f"\n  Conexao {a}-{b} consertada.")
                else:
                    conexoes_cortadas.append(par(a, b))
                    print(f"\n  Conexao {a}-{b} ROMPIDA.")
                mostrar_impacto(f"conexao {a}-{b}")
            else:
                print("  Opcao invalida.")
        elif opcao == "3":
            simular_tempestade()
        elif opcao == "4":
            sigla = escolher_modulo("Modulo: ")
            if sigla:
                modulos[sigla]["status"] = "alerta" if modulos[sigla]["status"] != "alerta" else "ativo"
                print(f"\n  {nome(sigla)}: {modulos[sigla]['status']}. Em alerta o modulo continua ligado,")
                print("  mas o Centro de Controle deve acompanha-lo (aparece no painel de status).")
        elif opcao == "5":
            restaurar_estado()
            print("\n  Colonia restaurada ao estado inicial.")
        else:
            print("  Opcao invalida.")
        input("\n[Enter] para continuar...")


def mostrar_impacto(evento):
    """Depois de uma falha: quem ficou sem energia e como ficaram as rotas."""
    sem_rota = []
    print("\n  Novas rotas de energia a partir do Armazenamento:")
    for sigla, caminho, eficiencia in rotas_de_energia():
        if not caminho:
            sem_rota.append(sigla)
            print(f"    {nome(sigla):<26} SEM ENERGIA")
        else:
            print(f"    {nome(sigla):<26} {'-'.join(caminho):<22} {eficiencia * 100:6.2f}%")
    vitais = [s for s in sem_rota if modulos[s]["prioridade"] >= 5]
    if vitais:
        print("  ALERTA VITAL: modulos de prioridade 5 sem energia: " + ", ".join(nome(s) for s in vitais))
    print(f"  Perda total nos cabos agora: {perda_total_kw():.2f} kW")
    registrar(f"[falha] {evento} | sem energia: {', '.join(sem_rota) or 'nenhum'} | perda {perda_total_kw():.2f} kW")


def simular_tempestade():
    """Tempestade de poeira: a usina gera menos; a energia vai primeiro para o que e vital."""
    global geracao_atual_kw
    reducao = ler_numero("Quanto a geracao solar cai (%)", 70.0)
    horas = ler_numero("Duracao da tempestade (horas)", 48.0)
    reducao = min(max(reducao, 0.0), 100.0)
    horas = max(horas, 1.0)
    geracao_atual_kw = GERACAO_SOLAR_KW * (1 - reducao / 100)
    bateria = modulos["ARM"]["capacidade_kwh"]
    disponivel = geracao_atual_kw + bateria / horas  # potencia media que da para sustentar
    print(f"\n  Geracao: {geracao_atual_kw:.0f} kW + bateria {bateria} kWh / {horas:.0f} h = {disponivel:.1f} kW disponiveis")
    resultado, sobra = distribuir_energia(disponivel)
    print(f"\n  {'Modulo':<26}{'Prior.':>7}{'Recebe kW':>11}{'Normal kW':>11}  Situacao")
    for sigla, (kw, situacao) in resultado.items():
        print(f"  {nome(sigla):<26}{modulos[sigla]['prioridade']:>7}{kw:>11.1f}{modulos[sigla]['consumo_kw']:>11}  {situacao}")
    for sigla in ORDEM:  # quem ficou de fora da distribuicao e por que
        if sigla not in resultado:
            motivo = "em manutencao" if modulos[sigla]["status"] == "manutencao" else "SEM ROTA de energia"
            print(f"  {nome(sigla):<26}{modulos[sigla]['prioridade']:>7}{0:>11.1f}{modulos[sigla]['consumo_kw']:>11}  {motivo}")
    print(f"\n  Sobra: {sobra:.1f} kW")
    desligados = [s for s, (_kw, sit) in resultado.items() if sit == "DESLIGADO"]
    registrar(f"[tempestade] queda {reducao:.0f}% por {horas:.0f} h | disponivel {disponivel:.1f} kW | "
              f"desligados: {', '.join(desligados) or 'nenhum'}")
    print("  (A geracao volta ao normal na opcao 5 - Restaurar.)")


def tela_status():
    titulo("10. PAINEL DE STATUS E GOVERNANCA (ESG)")
    print(f"  {'Modulo':<26}{'Status':<12}{'Prior.':>7}{'kW':>6}")
    for sigla in sorted(ORDEM, key=lambda s: -modulos[s]["prioridade"]):
        d = modulos[sigla]
        print(f"  {nome(sigla):<26}{d['status']:<12}{d['prioridade']:>7}{d['consumo_kw']:>6}")
    alertas = [s for s in ORDEM if modulos[s]["status"] != "ativo"]
    print("\n  Regras de governanca aplicadas pelo sistema:")
    print("   - Modulos de prioridade 5 (vida) recebem energia primeiro em emergencias.")
    print("   - Toda simulacao e registrada em arquivos_auxiliares/historico_simulacoes.txt (rastreabilidade).")
    print("   - Rotas de energia escolhidas pela MENOR PERDA (uso sustentavel).")
    print("   - Conexoes criticas sao apontadas para receber redundancia.")
    if alertas:
        print("\n  Precisam de atencao: " + ", ".join(f"{nome(s)} ({modulos[s]['status']})" for s in alertas))
    pausa()


def menu():
    restaurar_estado()
    while True:
        titulo("SIGIC - AURORA SIGER | Menu principal")
        print("  1. Visualizar a rede da colonia")
        print("  2. Consultar um modulo")
        print("  3. Caminho minimo entre dois modulos (Dijkstra)")
        print("  4. Exemplo: energia do Armazenamento ate o Suporte Medico")
        print("  5. Explorar a rede (BFS e DFS)")
        print("  6. Conexoes e modulos criticos")
        print("  7. Eficiencia operacional da rede")
        print("  8. Modelagem matematica e otimizacao")
        print("  9. Simular situacoes operacionais")
        print(" 10. Painel de status e governanca (ESG)")
        print("  0. Sair")
        opcao = input("Escolha uma opcao: ").strip()
        acoes = {"1": tela_visualizar, "2": tela_consultar, "3": tela_caminho_minimo, "4": tela_energia_medico,
                 "5": tela_explorar, "6": tela_criticas, "7": tela_eficiencia, "8": tela_modelagem,
                 "9": tela_simulacoes, "10": tela_status}
        if opcao == "0":
            print("\nEncerrando o SIGIC. Boa missao, Aurora Siger!")
            break
        if opcao in acoes:
            acoes[opcao]()
        else:
            print("  Opcao invalida. Digite um numero do menu.")


if __name__ == "__main__":
    menu()
