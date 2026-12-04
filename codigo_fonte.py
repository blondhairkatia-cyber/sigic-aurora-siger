"""
SIGIC - Sistema Inteligente de Gerenciamento da Infraestrutura da Colonia
Colonia marciana Aurora Siger
Aluno: Fhilipe Gasques Gregorio - RM 574609 (trabalho individual)
Video: https://youtu.be/joafjExsrzM
Repositorio: https://github.com/blondhairkatia-cyber/sigic-aurora-siger

ARQUIVO PRINCIPAL DO SISTEMA. Para executar:
    python codigo_fonte.py

Usa apenas Python puro (sem bibliotecas externas).
Os dados sao ficticios e servem apenas para a simulacao academica.

Organizacao do codigo:
    1. Dados da colonia (tuplas, dicionarios e listas)
    2. Construcao do grafo (lista de adjacencia e matriz de adjacencia)
    3. Algoritmos de redes (BFS, DFS, Dijkstra, conexoes criticas)
    4. Modelagem matematica (perda de energia nos cabos)
    5. Simulacoes operacionais
    6. Sustentabilidade e governanca (ESG)
    7. Menu no terminal
"""

import math
import os
from collections import deque  # fila eficiente (vem com o Python)


# =====================================================================
# 1. DADOS DA COLONIA
# =====================================================================

# TUPLAS: informacoes FIXAS de cada modulo (codigo, nome, funcao).
# Usamos tupla porque esses dados nao devem mudar durante a execucao.
MODULOS_FIXOS = [
    ("SOL", "Usina Solar", "Gera a energia da base com paineis solares"),
    ("ENE", "Armazenamento de Energia", "Baterias que guardam a energia gerada"),
    ("CTL", "Centro de Controle", "Monitora e comanda as operacoes"),
    ("HAB", "Habitacao", "Acomodacao e suporte de vida da tripulacao"),
    ("OXI", "Producao de Oxigenio", "Gera e distribui oxigenio para a base"),
    ("MED", "Suporte Medico", "Atendimento e monitoramento de saude"),
    ("AGR", "Agricultura", "Producao de alimentos em estufas"),
    ("COM", "Comunicacao", "Troca de dados entre modulos e com a Terra"),
    ("LAB", "Laboratorio Cientifico", "Pesquisa de materiais marcianos"),
]

# DICIONARIO: informacoes que MUDAM (consumo, status...).
# Chave = codigo do modulo -> acesso direto, sem procurar um por um.
#   consumo_kw    : energia que o modulo precisa para funcionar
#   prioridade    : 5 = vital para sobreviver ... 1 = pode esperar
#   capacidade_kwh: energia que o modulo consegue guardar (bateria local)
#   comunicacao   : necessidade de troca de dados (1 = baixa ... 5 = constante)
#   status        : "ativo", "em manutencao", "em alerta" ou "desligado"
dados_modulos = {
    "SOL": {"consumo_kw": 5, "prioridade": 5, "capacidade_kwh": 0, "comunicacao": 2, "status": "ativo"},
    "ENE": {"consumo_kw": 8, "prioridade": 5, "capacidade_kwh": 2000, "comunicacao": 3, "status": "ativo"},
    "CTL": {"consumo_kw": 12, "prioridade": 4, "capacidade_kwh": 100, "comunicacao": 5, "status": "ativo"},
    "HAB": {"consumo_kw": 25, "prioridade": 5, "capacidade_kwh": 150, "comunicacao": 3, "status": "ativo"},
    "OXI": {"consumo_kw": 35, "prioridade": 5, "capacidade_kwh": 300, "comunicacao": 4, "status": "ativo"},
    "MED": {"consumo_kw": 15, "prioridade": 5, "capacidade_kwh": 120, "comunicacao": 4, "status": "ativo"},
    "AGR": {"consumo_kw": 30, "prioridade": 3, "capacidade_kwh": 200, "comunicacao": 2, "status": "em alerta"},
    "COM": {"consumo_kw": 10, "prioridade": 3, "capacidade_kwh": 60, "comunicacao": 5, "status": "ativo"},
    "LAB": {"consumo_kw": 20, "prioridade": 2, "capacidade_kwh": 80, "comunicacao": 3, "status": "em manutencao"},
}

PRODUCAO_SOLAR_KW = 180  # producao da usina em um dia normal

# LISTA de TUPLAS: cada conexao (aresta) da rede.
# (modulo A, modulo B, distancia em metros, tempo de transmissao em ms)
# A distancia e o peso usado para energia; o tempo e o peso usado para dados.
CONEXOES_ORIGINAIS = [
    ("SOL", "ENE", 400, 8),
    ("ENE", "CTL", 100, 2),
    ("ENE", "HAB", 150, 4),
    ("ENE", "OXI", 120, 3),
    ("OXI", "HAB", 80, 2),
    ("OXI", "AGR", 140, 4),
    ("HAB", "MED", 60, 2),
    ("HAB", "CTL", 90, 2),
    ("CTL", "MED", 120, 3),
    ("CTL", "AGR", 130, 4),
    ("CTL", "COM", 70, 1),
    ("COM", "LAB", 150, 5),
]

conexoes = list(CONEXOES_ORIGINAIS)  # copia que as simulacoes podem alterar

# Taxa de perda de energia por metro de cabo (usada na modelagem)
ALFA = 0.0003


# Funcoes pequenas de apoio
def nome(codigo):
    """Devolve o nome do modulo a partir do codigo."""
    for cod, nome_modulo, _funcao in MODULOS_FIXOS:
        if cod == codigo:
            return nome_modulo
    return codigo


def codigos():
    """Lista com os codigos de todos os modulos, na ordem da tupla."""
    return [m[0] for m in MODULOS_FIXOS]


def esta_operando(codigo):
    """Modulo desligado sai da rede (nao recebe nem repassa energia)."""
    return dados_modulos[codigo]["status"] != "desligado"


# =====================================================================
# 2. CONSTRUCAO DO GRAFO
# =====================================================================
# Vertices = modulos.  Arestas = conexoes (grafo NAO direcionado).

def montar_lista_adjacencia(lista_conexoes, peso="distancia"):
    """LISTA DE ADJACENCIA: dicionario {modulo: [(vizinho, peso), ...]}.
    Boa para os algoritmos, porque percorre so os vizinhos que existem."""
    indice_peso = 2 if peso == "distancia" else 3
    grafo = {cod: [] for cod in codigos() if esta_operando(cod)}
    for aresta in lista_conexoes:
        a, b = aresta[0], aresta[1]
        if a in grafo and b in grafo:
            grafo[a].append((b, aresta[indice_peso]))
            grafo[b].append((a, aresta[indice_peso]))
    return grafo


def montar_matriz_adjacencia(lista_conexoes):
    """MATRIZ DE ADJACENCIA: matriz[i][j] = distancia entre i e j (0 = sem cabo).
    Boa para ver a rede inteira como tabela e checar uma conexao direto."""
    cods = codigos()
    n = len(cods)
    matriz = [[0] * n for _ in range(n)]
    for a, b, distancia, _tempo in lista_conexoes:
        i, j = cods.index(a), cods.index(b)
        matriz[i][j] = distancia
        matriz[j][i] = distancia
    return matriz


# =====================================================================
# 3. ALGORITMOS DE REDES
# =====================================================================

def bfs(grafo, inicio):
    """BUSCA EM LARGURA: visita por camadas (vizinhos, depois vizinhos dos
    vizinhos...). Devolve {modulo: nivel} = quantos saltos ate o inicio."""
    nivel = {inicio: 0}
    # deque: tirar do inicio e rapido; na lista, pop(0) empurra todos os itens
    fila = deque([inicio])
    while fila:
        atual = fila.popleft()              # tira o primeiro da fila
        for vizinho, _peso in grafo[atual]:
            if vizinho not in nivel:
                nivel[vizinho] = nivel[atual] + 1
                fila.append(vizinho)        # entra no fim da fila
    return nivel


def dfs(grafo, inicio, visitados=None):
    """BUSCA EM PROFUNDIDADE (recursiva): segue um caminho ate o fim antes
    de voltar. Devolve a ordem em que os modulos foram visitados."""
    if visitados is None:
        visitados = []
    visitados.append(inicio)
    for vizinho, _peso in grafo[inicio]:
        if vizinho not in visitados:
            dfs(grafo, vizinho, visitados)
    return visitados


def dijkstra(grafo, origem):
    """DIJKSTRA: menor custo da origem ate todos os modulos.
    A cada passo escolhe o modulo ainda nao fechado com menor distancia
    e tenta melhorar (relaxar) o caminho dos vizinhos dele."""
    # INICIO: so a origem e conhecida (0); o resto comeca como infinito
    distancia = {v: math.inf for v in grafo}
    anterior = {v: None for v in grafo}     # de onde vim (para montar a rota)
    distancia[origem] = 0
    abertos = list(grafo.keys())

    while abertos:
        # PASSO 1 - FECHAR: pega o modulo aberto mais perto da origem.
        # A distancia dele vira definitiva: nao existe atalho mais curto.
        atual = min(abertos, key=lambda v: distancia[v])
        if distancia[atual] == math.inf:
            break                            # o resto e inalcancavel
        abertos.remove(atual)

        # PASSO 2 - MELHORAR: "se eu passar pelo atual, chego mais rapido?"
        for vizinho, peso in grafo[atual]:
            novo = distancia[atual] + peso
            if novo < distancia[vizinho]:
                distancia[vizinho] = novo    # achou caminho menor: troca
                anterior[vizinho] = atual
    return distancia, anterior


def reconstruir_caminho(anterior, destino):
    """Volta pelo dicionario 'anterior' do destino ate a origem."""
    caminho = []
    atual = destino
    while atual is not None:
        caminho.insert(0, atual)
        atual = anterior[atual]
    return caminho


def esta_conectado(grafo):
    """A rede esta inteira se uma BFS a partir de qualquer modulo alcanca todos."""
    if not grafo:
        return True
    inicio = next(iter(grafo))
    return len(bfs(grafo, inicio)) == len(grafo)


def componentes(grafo):
    """Separa a rede em grupos de modulos ligados entre si.
    Cada BFS a partir de um modulo ainda nao visto descobre um grupo."""
    grupos = []
    vistos = []
    for v in grafo:
        if v not in vistos:
            grupo = list(bfs(grafo, v))
            vistos.extend(grupo)
            grupos.append(grupo)
    return grupos


def conexoes_criticas():
    """Testa cada cabo: tira ele e conta os grupos da rede (com BFS).
    Se a rede se partir em MAIS grupos, o cabo e CRITICO (ponte).
    Faz o mesmo com cada modulo (ponto de articulacao)."""
    grupos_antes = componentes(montar_lista_adjacencia(conexoes))
    maior_antes = max(grupos_antes, key=len) if grupos_antes else []

    pontes = []
    for i, aresta in enumerate(conexoes):
        sem_aresta = conexoes[:i] + conexoes[i + 1:]    # tira so este cabo
        if len(componentes(montar_lista_adjacencia(sem_aresta))) > len(grupos_antes):
            pontes.append(aresta)

    modulos_criticos = []
    for cod in codigos():
        if not esta_operando(cod):
            continue
        status_antigo = dados_modulos[cod]["status"]
        dados_modulos[cod]["status"] = "desligado"          # simula a queda
        grupos = componentes(montar_lista_adjacencia(conexoes))
        if len(grupos) > len(grupos_antes):
            maior = max(grupos, key=len)
            # isolados = estavam na rede principal e ficaram fora dela
            isolados = [v for v in maior_antes if v != cod and v not in maior]
            modulos_criticos.append((cod, isolados))
        dados_modulos[cod]["status"] = status_antigo        # desfaz
    return pontes, modulos_criticos


# =====================================================================
# 4. MODELAGEM MATEMATICA - perda de energia no cabo
# =====================================================================
#   E(d)  = P * e^(-ALFA * d)          energia que chega depois de d metros
#   E'(d) = -ALFA * P * e^(-ALFA * d)  derivada: sempre negativa
# Como E'(d) < 0, a energia entregue SEMPRE cai quando a distancia cresce.
# Logo, achar o caminho de MENOR distancia (Dijkstra) = entregar MAIS energia.

def energia_entregue(potencia, distancia):
    return potencia * math.exp(-ALFA * distancia)


def derivada_energia(potencia, distancia):
    return -ALFA * potencia * math.exp(-ALFA * distancia)


# =====================================================================
# Telas do menu
# =====================================================================

def limpar_tela():
    os.system("cls" if os.name == "nt" else "clear")


def pausar():
    input("\nPressione ENTER para voltar ao menu...")


def titulo(texto):
    print("=" * 64)
    print(texto.center(64))
    print("=" * 64)


def escolher_modulo(mensagem):
    """Pede um codigo e repete ate o usuario digitar um valido."""
    while True:
        cod = input(mensagem).strip().upper()
        if cod in dados_modulos:
            return cod
        print("  Codigo invalido. Use um destes:", ", ".join(codigos()))


def tela_visualizar_rede():
    titulo("MAPA DA REDE - AURORA SIGER")
    print("\nConexoes (distancia / tempo de transmissao):")
    for a, b, distancia, tempo in conexoes:
        print(f"  {nome(a):<26} <-> {nome(b):<26} {distancia:>4} m  {tempo:>2} ms")

    print("\nLISTA DE ADJACENCIA (peso = distancia em metros):")
    grafo = montar_lista_adjacencia(conexoes)
    for modulo, vizinhos in grafo.items():
        texto = ", ".join(f"{v}({p})" for v, p in vizinhos)
        print(f"  {modulo}: {texto}")

    print("\nMATRIZ DE ADJACENCIA (0 = sem conexao direta):")
    cods = codigos()
    matriz = montar_matriz_adjacencia(conexoes)
    print("       " + "".join(f"{c:>5}" for c in cods))
    for i, linha in enumerate(matriz):
        print(f"  {cods[i]:<5}" + "".join(f"{v:>5}" for v in linha))

    total = len(cods)
    densidade = len(conexoes) / (total * (total - 1) / 2)
    print(f"\n{total} modulos, {len(conexoes)} conexoes, densidade da rede = {densidade:.0%}")
    pausar()


def tela_consultar_modulo():
    titulo("CONSULTAR MODULO")
    for cod, nome_modulo, _ in MODULOS_FIXOS:
        print(f"  {cod} - {nome_modulo}")
    cod = escolher_modulo("\nDigite o codigo do modulo: ")
    fixo = [m for m in MODULOS_FIXOS if m[0] == cod][0]
    d = dados_modulos[cod]
    print(f"\n{fixo[1]} ({cod})")
    print(f"  Funcao ................ {fixo[2]}")
    print(f"  Consumo ............... {d['consumo_kw']} kW")
    print(f"  Prioridade ............ {d['prioridade']} de 5")
    print(f"  Capacidade de reserva . {d['capacidade_kwh']} kWh")
    print(f"  Comunicacao ........... nivel {d['comunicacao']} de 5")
    print(f"  Status ................ {d['status']}")
    grafo = montar_lista_adjacencia(conexoes)
    if cod in grafo:
        print("  Conectado a ........... " + ", ".join(f"{nome(v)} ({p} m)" for v, p in grafo[cod]))
    pausar()


def tela_caminho_minimo():
    titulo("CAMINHO MINIMO - DIJKSTRA")
    print("Exemplo: origem ENE (Armazenamento) e destino MED (Suporte Medico)\n")
    origem = escolher_modulo("Modulo de origem: ")
    destino = escolher_modulo("Modulo de destino: ")
    print("\nCriterio:  1 - Energia (menor distancia)   2 - Dados (menor tempo)")
    criterio = "tempo" if input("Escolha: ").strip() == "2" else "distancia"

    grafo = montar_lista_adjacencia(conexoes, criterio)
    if origem not in grafo or destino not in grafo:
        print("\nUm dos modulos esta desligado e fora da rede.")
        pausar()
        return
    distancia, anterior = dijkstra(grafo, origem)
    if distancia[destino] == math.inf:
        print(f"\nNao existe caminho entre {nome(origem)} e {nome(destino)}!")
        pausar()
        return

    caminho = reconstruir_caminho(anterior, destino)
    unidade = "m" if criterio == "distancia" else "ms"
    print("\nMelhor rota: " + " -> ".join(nome(c) for c in caminho))
    print(f"Custo total: {distancia[destino]} {unidade} em {len(caminho) - 1} conexoes")
    if criterio == "distancia":
        potencia = dados_modulos[destino]["consumo_kw"]
        chega = energia_entregue(potencia, distancia[destino])
        print(f"Enviando {potencia} kW, chegam {chega:.2f} kW "
              f"(perda de {potencia - chega:.2f} kW = {1 - chega / potencia:.1%})")
    pausar()


def tela_explorar_rede():
    titulo("EXPLORAR A REDE - BFS E DFS")
    inicio = escolher_modulo("Comecar a exploracao por qual modulo? ")
    grafo = montar_lista_adjacencia(conexoes)
    if inicio not in grafo:
        print("Modulo desligado.")
        pausar()
        return

    niveis = bfs(grafo, inicio)
    print("\nBFS (busca em largura) - modulos por distancia em saltos:")
    for n in range(max(niveis.values()) + 1):
        camada = [nome(m) for m, nv in niveis.items() if nv == n]
        print(f"  {n} salto(s): {', '.join(camada)}")

    print("\nDFS (busca em profundidade) - ordem de visita:")
    print("  " + " -> ".join(dfs(grafo, inicio)))

    fora = [nome(m) for m in grafo if m not in niveis]
    print("\nAlcancou todos os modulos operando." if not fora
          else "\nATENCAO, sem conexao: " + ", ".join(fora))
    pausar()


def tela_conexoes_criticas():
    titulo("CONEXOES CRITICAS")
    print("Metodo: remove cada cabo/modulo e verifica com BFS se a rede se parte.\n")
    pontes, modulos = conexoes_criticas()
    print("Cabos criticos (se romperem, isolam parte da base):")
    for a, b, distancia, _ in pontes:
        print(f"  ! {nome(a)} <-> {nome(b)} ({distancia} m)")
    print("\nModulos criticos (se cairem, isolam outros):")
    for cod, isolados in modulos:
        print(f"  ! {nome(cod)} -> isola: {', '.join(nome(i) for i in isolados)}")
    print("\nSugestao: criar cabos redundantes nesses pontos (ver opcao 9).")
    pausar()


def tela_eficiencia():
    titulo("EFICIENCIA OPERACIONAL - ENVIO A PARTIR DO ARMAZENAMENTO")
    grafo = montar_lista_adjacencia(conexoes)
    if "ENE" not in grafo:
        print("Armazenamento desligado: a base esta sem distribuicao!")
        pausar()
        return
    distancia, anterior = dijkstra(grafo, "ENE")
    enviado_total = entregue_total = 0
    print(f"{'Modulo':<26}{'Rota (m)':>9}{'Pede kW':>9}{'Chega kW':>10}{'Efic.':>8}")
    for cod in grafo:
        if cod in ("ENE", "SOL") or distancia[cod] == math.inf:
            continue
        pede = dados_modulos[cod]["consumo_kw"]
        chega = energia_entregue(pede, distancia[cod])
        enviado_total += pede
        entregue_total += chega
        print(f"{nome(cod):<26}{distancia[cod]:>9}{pede:>9}{chega:>10.2f}{chega / pede:>8.1%}")
    if enviado_total == 0:
        print("\nNenhum modulo alcancavel a partir do Armazenamento!")
        pausar()
        return
    print(f"\nEficiencia global da distribuicao: {entregue_total / enviado_total:.2%}")
    print(f"Energia perdida nos cabos: {enviado_total - entregue_total:.2f} kW")

    # OTIMIZACAO: onde colocar uma bateria auxiliar? Testa cada modulo como
    # centro de distribuicao e escolhe o que deixa a menor perda total.
    melhor, menor_perda = None, math.inf
    for candidato in grafo:
        dist_c, _ = dijkstra(grafo, candidato)
        if math.inf in dist_c.values():
            continue                        # nao alcanca todos: descartado
        perda = sum(dados_modulos[m]["consumo_kw"] - energia_entregue(dados_modulos[m]["consumo_kw"], dist_c[m])
                    for m in grafo if m != "SOL" and dist_c[m] != math.inf)
        if perda < menor_perda:
            melhor, menor_perda = candidato, perda
    if melhor is None:
        print("\nOTIMIZACAO: a rede esta partida, conserte os cabos antes.")
    else:
        print(f"\nOTIMIZACAO: o melhor ponto para uma bateria auxiliar e {nome(melhor)}")
        print(f"(perda cairia para {menor_perda:.2f} kW se a energia saisse de la)")
    pausar()


def tela_simulacoes():
    global conexoes
    while True:
        limpar_tela()
        titulo("SIMULAR SITUACOES OPERACIONAIS")
        print("  1 - Romper um cabo (falha de conexao)")
        print("  2 - Desligar um modulo (pane ou manutencao)")
        print("  3 - Tempestade de poeira (usina solar perde producao)")
        print("  4 - Restaurar a rede original")
        print("  0 - Voltar")
        opcao = input("\nEscolha: ").strip()

        if opcao == "1":
            for i, (a, b, d, _) in enumerate(conexoes, 1):
                print(f"  {i:>2} - {nome(a)} <-> {nome(b)} ({d} m)")
            numero = input("Numero do cabo a romper: ").strip()
            if numero.isdigit() and 1 <= int(numero) <= len(conexoes):
                rompido = conexoes.pop(int(numero) - 1)
                print(f"\nCabo {nome(rompido[0])} <-> {nome(rompido[1])} ROMPIDO.")
                grafo = montar_lista_adjacencia(conexoes)
                print("Rede continua inteira." if esta_conectado(grafo)
                      else "ALERTA: a rede se partiu! Veja a opcao 4 do menu.")
                print("Use a opcao 3 do menu principal para ver a nova rota.")
            else:
                print("Numero invalido.")
            pausar()

        elif opcao == "2":
            cod = escolher_modulo("Codigo do modulo a desligar: ")
            dados_modulos[cod]["status"] = "desligado"
            grafo = montar_lista_adjacencia(conexoes)
            alcance = bfs(grafo, "ENE") if "ENE" in grafo else {}
            sem_energia = [nome(m) for m in grafo if m not in alcance]
            print(f"\n{nome(cod)} DESLIGADO.")
            print("Todos continuam recebendo energia." if not sem_energia
                  else "SEM ENERGIA: " + ", ".join(sem_energia))
            pausar()

        elif opcao == "3":
            simular_tempestade()

        elif opcao == "4":
            conexoes = list(CONEXOES_ORIGINAIS)
            for cod, d in dados_modulos.items():
                if d["status"] == "desligado":
                    d["status"] = "ativo"
            print("\nRede restaurada.")
            pausar()

        elif opcao == "0":
            return


def simular_tempestade():
    """Tempestade de poeira: a usina gera menos.
    Regra: modulos VITAIS (prioridade 5) nunca desligam; se faltar energia
    para eles, a bateria cobre. O que sobrar vai para os outros modulos,
    por ordem de prioridade (algoritmo guloso). O resto fica em economia."""
    texto = input("Quanto a producao solar caiu (%)? Ex.: 60: ").strip()
    queda = int(texto) if texto.isdigit() and int(texto) <= 100 else 60
    producao = PRODUCAO_SOLAR_KW * (1 - queda / 100)
    print(f"\nProducao solar: {PRODUCAO_SOLAR_KW} kW -> {producao:.0f} kW")

    ativos = [c for c in codigos() if esta_operando(c)]
    vitais = [c for c in ativos if dados_modulos[c]["prioridade"] == 5]
    outros = sorted([c for c in ativos if c not in vitais],
                    key=lambda c: (-dados_modulos[c]["prioridade"], dados_modulos[c]["consumo_kw"]))

    # a usina entra na conta porque tambem gasta 5 kW (motores dos paineis)
    demanda_vital = sum(dados_modulos[c]["consumo_kw"] for c in vitais)
    sobra = producao - demanda_vital
    ligados, economia = [], []
    for cod in outros:
        consumo = dados_modulos[cod]["consumo_kw"]
        if consumo <= sobra:
            ligados.append(cod)
            sobra -= consumo
        else:
            economia.append(cod)

    print(f"\nVitais, sempre ligados ({demanda_vital} kW):")
    for cod in vitais:
        print(f"  + {nome(cod):<26} {dados_modulos[cod]['consumo_kw']} kW")
    print("Ligados com a energia que sobrou:")
    for cod in ligados:
        print(f"  + {nome(cod):<26} prioridade {dados_modulos[cod]['prioridade']}  {dados_modulos[cod]['consumo_kw']} kW")
    if not ligados:
        print("  nenhum")
    print("Em modo economia:")
    for cod in economia:
        print(f"  - {nome(cod):<26} prioridade {dados_modulos[cod]['prioridade']}  {dados_modulos[cod]['consumo_kw']} kW")
    if not economia:
        print("  nenhum")

    if sobra < 0 and not esta_operando("ENE"):
        print(f"\nPERIGO: faltam {-sobra:.0f} kW e o Armazenamento esta desligado. Sem bateria!")
    elif sobra < 0:
        falta = -sobra
        horas = dados_modulos["ENE"]["capacidade_kwh"] / falta
        print(f"\nFaltam {falta:.0f} kW para os vitais: a bateria de "
              f"{dados_modulos['ENE']['capacidade_kwh']} kWh cobre por {horas:.0f} horas "
              f"(cerca de {horas / 24:.1f} dias).")
    else:
        print(f"\nSem uso da bateria. Sobram {sobra:.0f} kW para recarregar.")
    pausar()


def tela_modelagem():
    titulo("MODELAGEM MATEMATICA - PERDA DE ENERGIA NOS CABOS")
    print("Formula:   E(d) = P . e^(-a.d)")
    print("  E(d) = energia que chega ao modulo (kW)")
    print("  P    = energia enviada (kW)")
    print(f"  a    = taxa de perda do cabo = {ALFA} por metro")
    print("  d    = distancia percorrida (m)")
    print("\nDerivada: E'(d) = -a . P . e^(-a.d)   (sempre negativa)\n")
    potencia = 100
    print(f"Enviando P = {potencia} kW:")
    print(f"{'d (m)':>8}{'E(d) kW':>10}{'perda kW':>10}{'derivada':>13}")
    for d in [0, 100, 200, 300, 400, 600, 800]:
        e = energia_entregue(potencia, d)
        print(f"{d:>8}{e:>10.2f}{potencia - e:>10.2f}{derivada_energia(potencia, d):>13.4f}")
    print("\nAnalise:")
    print("  - E(d) e sempre decrescente (E'(d) < 0): todo metro a mais custa energia.")
    print("  - A curva e convexa: a perda por metro diminui um pouco, mas nunca zera.")
    print("  - Como e^(-a.d1) . e^(-a.d2) = e^(-a.(d1+d2)), as perdas de um caminho")
    print("    dependem da SOMA das distancias. Por isso o Dijkstra por distancia")
    print("    e a otimizacao certa: menor caminho = mais energia entregue.")
    pausar()


def tela_esg():
    titulo("SUSTENTABILIDADE E GOVERNANCA (ESG)")
    pontes, modulos_criticos = conexoes_criticas()
    vitais = [nome(c) for c in codigos() if dados_modulos[c]["prioridade"] == 5]
    print("PRIORIZACAO - sistemas vitais (prioridade 5):")
    print("  " + ", ".join(vitais))
    print("\nRISCOS ENCONTRADOS PELO SISTEMA:")
    for a, b, d, _ in pontes:
        print(f"  - Cabo unico {nome(a)} <-> {nome(b)}: duplicar ({d} m)")
    for cod, isolados in modulos_criticos:
        print(f"  - {nome(cod)} e ponto unico de falha para {', '.join(nome(i) for i in isolados)}")
    print("\nAMBIENTAL (uso sustentavel e menos desperdicio):")
    print("  - Rotas pelo menor caminho reduzem a perda nos cabos (opcao 6).")
    print("  - Bateria auxiliar no ponto otimo diminui a perda total.")
    print("  - Em tempestade, cortar primeiro o que nao e vital (opcao 7 > 3).")
    print("\nSOCIAL: vida da tripulacao primeiro -> oxigenio, habitacao e medico nunca cortam.")
    print("\nGOVERNANCA (regras para as decisoes do sistema):")
    print("  - Toda decisao segue criterios publicos: prioridade e distancia.")
    print("  - O sistema sugere, a equipe humana do Centro de Controle aprova.")
    print("  - Expansao organizada: novo modulo so entra ligado a 2 cabos.")
    pausar()


# =====================================================================
# 7. MENU PRINCIPAL
# =====================================================================

def menu():
    opcoes = {
        "1": ("Visualizar a rede da colonia", tela_visualizar_rede),
        "2": ("Consultar modulo", tela_consultar_modulo),
        "3": ("Caminho minimo (Dijkstra)", tela_caminho_minimo),
        "4": ("Explorar a rede (BFS e DFS)", tela_explorar_rede),
        "5": ("Detectar conexoes criticas", tela_conexoes_criticas),
        "6": ("Analisar eficiencia e otimizar", tela_eficiencia),
        "7": ("Simular situacoes operacionais", tela_simulacoes),
        "8": ("Modelagem matematica", tela_modelagem),
        "9": ("Sustentabilidade e governanca", tela_esg),
    }
    while True:
        limpar_tela()
        titulo("SIGIC - AURORA SIGER")
        for chave, (texto, _funcao) in opcoes.items():
            print(f"  {chave} - {texto}")
        print("  0 - Sair")
        escolha = input("\nEscolha uma opcao: ").strip()
        if escolha == "0":
            print("Encerrando o SIGIC. Ate a proxima missao!")
            break
        if escolha in opcoes:
            limpar_tela()
            opcoes[escolha][1]()
        else:
            input("Opcao invalida. ENTER para tentar de novo.")


if __name__ == "__main__":
    menu()
