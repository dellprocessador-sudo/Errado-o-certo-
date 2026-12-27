import time
from datetime import datetime
from getpass import getpass

# =====================================================
# QMS NEURAL CONTINUATION PRO 5S V2
# PYDROID 3 + IQ OPTION
# =====================================================

ATIVO = "EURUSD"
TIMEFRAME = 5
QUANTIDADE = 150
CONTA = "PRACTICE"
INTERVALO_ANALISE = 5

EMA_RAPIDA = 5
EMA_LENTA = 13
SMA_CONTEXTO = 10
PERIODO_ESTRUTURA = 20
PERIODO_ATR = 14

TOLERANCIA_RETRACAO = 0.30
CORPO_MINIMO = 40
FECHAMENTO_FORTE = 70
SEPARACAO_LATERAL = 0.12
INCLINACAO_LATERAL = 0.05
DISTANCIA_MAXIMA = 1.50
AMPLITUDE_MAXIMA = 2.20
PAVIO_EXAUSTAO = 40
PAVIO_CONTRARIO_MAXIMO = 35
CORPO_REJEICAO = 25
PONTUACAO_MINIMA = 75
INTERVALO_SINAIS = 3
ESPACO_MINIMO = 0.15


def conectar():
    from iqoptionapi.stable_api import IQ_Option

    email = input("Email IQ Option: ")
    senha = getpass("Senha IQ Option: ")
    api = IQ_Option(email, senha)

    status, motivo = api.connect()
    if not status:
        raise ConnectionError(f"Falha na conexao: {motivo}")

    api.change_balance(CONTA)
    print(f"\nConectado | Conta: {CONTA} | Ativo: {ATIVO}")
    return api


def calcular_ema(valores, periodo):
    multiplicador = 2 / (periodo + 1)
    resultado = []
    atual = valores[0]

    for valor in valores:
        atual = valor * multiplicador + atual * (1 - multiplicador)
        resultado.append(atual)

    return resultado


def calcular_sma(valores, periodo):
    resultado = []
    for i in range(len(valores)):
        if i + 1 < periodo:
            resultado.append(None)
        else:
            resultado.append(
                sum(valores[i - periodo + 1:i + 1]) / periodo
            )
    return resultado


def calcular_atr(candles, periodo):
    trs = []

    for i, candle in enumerate(candles):
        amplitude = candle["max"] - candle["min"]

        if i == 0:
            tr = amplitude
        else:
            anterior = candles[i - 1]["close"]
            tr = max(
                amplitude,
                abs(candle["max"] - anterior),
                abs(candle["min"] - anterior)
            )

        trs.append(tr)

    resultado = [None] * len(candles)
    if len(candles) < periodo:
        return resultado

    atual = sum(trs[:periodo]) / periodo
    resultado[periodo - 1] = atual

    for i in range(periodo, len(candles)):
        atual = (atual * (periodo - 1) + trs[i]) / periodo
        resultado[i] = atual

    return resultado


def analisar_candle(candles, i, emas5, emas13, smas, atrs):
    c = candles[i]
    abertura = c["open"]
    fechamento = c["close"]
    maxima = c["max"]
    minima = c["min"]

    ema5 = emas5[i]
    ema13 = emas13[i]
    sma = smas[i]
    atr = atrs[i]

    if atr is None or sma is None or i < 3:
        return None

    volatilidade = max(atr, abs(fechamento) * 0.00001, 0.0000001)
    amplitude = max(maxima - minima, 0.0000001)
    corpo = abs(fechamento - abertura)
    pavio_superior = maxima - max(abertura, fechamento)
    pavio_inferior = min(abertura, fechamento) - minima

    percentual_corpo = corpo / amplitude * 100
    pavio_sup = pavio_superior / amplitude * 100
    pavio_inf = pavio_inferior / amplitude * 100
    posicao = (fechamento - minima) / amplitude * 100

    alta = fechamento > abertura
    baixa = fechamento < abertura

    tendencia_alta = ema5 > ema13
    tendencia_baixa = ema5 < ema13

    inclinacao_alta = (
        emas5[i] > emas5[i - 3] and emas13[i] > emas13[i - 3]
    )
    inclinacao_baixa = (
        emas5[i] < emas5[i - 3] and emas13[i] < emas13[i - 3]
    )

    contexto_alta = fechamento > sma
    contexto_baixa = fechamento < sma

    candle_forte_alta = (
        alta and percentual_corpo >= CORPO_MINIMO
        and posicao >= FECHAMENTO_FORTE
    )
    candle_forte_baixa = (
        baixa and percentual_corpo >= CORPO_MINIMO
        and posicao <= (100 - FECHAMENTO_FORTE)
    )

    momentum_alta = (
        fechamento > candles[i - 1]["close"]
        and candles[i - 1]["close"] >= candles[i - 2]["close"]
    )
    momentum_baixa = (
        fechamento < candles[i - 1]["close"]
        and candles[i - 1]["close"] <= candles[i - 2]["close"]
    )

    pressao_alta = alta and posicao >= 65 and percentual_corpo >= 30
    pressao_baixa = baixa and posicao <= 35 and percentual_corpo >= 30

    separacao = abs(ema5 - ema13)
    inclinacao_rapida = abs(emas5[i] - emas5[i - 3])
    inclinacao_lenta = abs(emas13[i] - emas13[i - 3])

    mercado_lateral = (
        separacao <= volatilidade * SEPARACAO_LATERAL
        and inclinacao_rapida <= volatilidade * INCLINACAO_LATERAL
        and inclinacao_lenta <= volatilidade * INCLINACAO_LATERAL
    )
    mercado_direcional = not mercado_lateral

    distancia_alta = fechamento - ema5
    distancia_baixa = ema5 - fechamento

    distancia_normal_alta = (
        distancia_alta >= 0
        and distancia_alta <= volatilidade * DISTANCIA_MAXIMA
    )
    distancia_normal_baixa = (
        distancia_baixa >= 0
        and distancia_baixa <= volatilidade * DISTANCIA_MAXIMA
    )

    exaustao_alta = (
        distancia_alta > volatilidade * DISTANCIA_MAXIMA
        or (
            amplitude > volatilidade * AMPLITUDE_MAXIMA
            and pavio_sup >= PAVIO_EXAUSTAO
        )
    )
    exaustao_baixa = (
        distancia_baixa > volatilidade * DISTANCIA_MAXIMA
        or (
            amplitude > volatilidade * AMPLITUDE_MAXIMA
            and pavio_inf >= PAVIO_EXAUSTAO
        )
    )

    rejeicao_alta = pavio_sup <= PAVIO_CONTRARIO_MAXIMO
    rejeicao_baixa = pavio_inf <= PAVIO_CONTRARIO_MAXIMO

    retracao_alta = (
        minima <= ema5 + volatilidade * TOLERANCIA_RETRACAO
        and minima >= ema13 - volatilidade * 0.25
        and fechamento > ema5 and alta
    )
    retracao_baixa = (
        maxima >= ema5 - volatilidade * TOLERANCIA_RETRACAO
        and maxima <= ema13 + volatilidade * 0.25
        and fechamento < ema5 and baixa
    )

    retomada_alta = (
        retracao_alta
        and fechamento > candles[i - 1]["close"]
        and percentual_corpo >= CORPO_REJEICAO
    )
    retomada_baixa = (
        retracao_baixa
        and fechamento < candles[i - 1]["close"]
        and percentual_corpo >= CORPO_REJEICAO
    )

    inicio = i - PERIODO_ESTRUTURA
    if inicio < 0:
        return None

    resistencia = max(x["max"] for x in candles[inicio:i])
    suporte = min(x["min"] for x in candles[inicio:i])

    rompimento_alta = fechamento > resistencia and alta
    rompimento_baixa = fechamento < suporte and baixa

    espaco_alta = (
        resistencia - fechamento >= volatilidade * ESPACO_MINIMO
        or rompimento_alta
    )
    espaco_baixa = (
        fechamento - suporte >= volatilidade * ESPACO_MINIMO
        or rompimento_baixa
    )

    padrao_alta = (
        tendencia_alta and inclinacao_alta and contexto_alta
        and fechamento > ema5
        and (momentum_alta or retomada_alta or rompimento_alta)
    )
    padrao_baixa = (
        tendencia_baixa and inclinacao_baixa and contexto_baixa
        and fechamento < ema5
        and (momentum_baixa or retomada_baixa or rompimento_baixa)
    )

    pontos_alta = sum([
        15 if tendencia_alta else 0,
        15 if inclinacao_alta else 0,
        10 if contexto_alta else 0,
        10 if candle_forte_alta else 0,
        10 if momentum_alta else 0,
        10 if pressao_alta else 0,
        15 if retomada_alta else 0,
        10 if rompimento_alta else 0,
        5 if espaco_alta else 0
    ])

    pontos_baixa = sum([
        15 if tendencia_baixa else 0,
        15 if inclinacao_baixa else 0,
        10 if contexto_baixa else 0,
        10 if candle_forte_baixa else 0,
        10 if momentum_baixa else 0,
        10 if pressao_baixa else 0,
        15 if retomada_baixa else 0,
        10 if rompimento_baixa else 0,
        5 if espaco_baixa else 0
    ])

    qualidade_alta = (
        padrao_alta and pontos_alta >= PONTUACAO_MINIMA
        and pontos_alta > pontos_baixa and mercado_direcional
        and distancia_normal_alta and not exaustao_alta
        and rejeicao_alta and espaco_alta
    )

    qualidade_baixa = (
        padrao_baixa and pontos_baixa >= PONTUACAO_MINIMA
        and pontos_baixa > pontos_alta and mercado_direcional
        and distancia_normal_baixa and not exaustao_baixa
        and rejeicao_baixa and espaco_baixa
    )

    return {
        "alta": qualidade_alta,
        "baixa": qualidade_baixa,
        "pontos_alta": pontos_alta,
        "pontos_baixa": pontos_baixa,
        "ema5": ema5,
        "ema13": ema13,
        "sma": sma,
        "atr": atr,
        "lateral": mercado_lateral
    }


def analisar_historico(candles):
    fechamentos = [c["close"] for c in candles]

    emas5 = calcular_ema(fechamentos, EMA_RAPIDA)
    emas13 = calcular_ema(fechamentos, EMA_LENTA)
    smas = calcular_sma(fechamentos, SMA_CONTEXTO)
    atrs = calcular_atr(candles, PERIODO_ATR)

    resultados = []

    for i in range(len(candles)):
        resultados.append(
            analisar_candle(candles, i, emas5, emas13, smas, atrs)
        )

    ultimo_sinal = None
    sinal_atual = None

    for i in range(1, len(resultados)):
        atual = resultados[i]
        anterior = resultados[i - 1]

        if atual is None or anterior is None:
            continue

        gatilho_call = atual["alta"] and not anterior["alta"]
        gatilho_put = atual["baixa"] and not anterior["baixa"]

        if not (gatilho_call or gatilho_put):
            continue

        if (
            ultimo_sinal is not None
            and i - ultimo_sinal < INTERVALO_SINAIS
        ):
            continue

        ultimo_sinal = i

        if i == len(resultados) - 1:
            sinal_atual = {
                "tipo": "CALL" if gatilho_call else "PUT",
                "indice": i,
                "dados": atual
            }

    return resultados[-1], sinal_atual


def obter_candles(api):
    agora = int(time.time())

    dados = api.get_candles(
        ATIVO, TIMEFRAME, QUANTIDADE, agora
    )

    if not dados:
        raise ValueError("IQ Option nao retornou candles")

    dados.sort(key=lambda x: x["from"])

    return [
        c for c in dados
        if c["from"] + TIMEFRAME <= agora
    ]


def executar():
    api = conectar()
    ultimo_candle = None

    print("\n" + "=" * 55)
    print("QMS NEURAL CONTINUATION PRO V2")
    print("TIMEFRAME:", TIMEFRAME, "SEGUNDOS")
    print("ANALISE:", INTERVALO_ANALISE, "SEGUNDOS")
    print("PONTUACAO MINIMA:", PONTUACAO_MINIMA)
    print("ORDENS AUTOMATICAS: DESATIVADAS")
    print("=" * 55)

    while True:
        try:
            candles = obter_candles(api)

            if len(candles) < 60:
                print("Aguardando historico...")
                time.sleep(INTERVALO_ANALISE)
                continue

            candle_atual = candles[-1]["from"]

            if candle_atual == ultimo_candle:
                time.sleep(INTERVALO_ANALISE)
                continue

            ultimo_candle = candle_atual
            atual, sinal = analisar_historico(candles)

            if atual is None:
                print("Aguardando dados suficientes...")
                continue

            horario = datetime.fromtimestamp(
                candle_atual + TIMEFRAME
            ).strftime("%H:%M:%S")

            print("\n" + "-" * 55)
            print("HORARIO:", horario)
            print("ATIVO:", ATIVO)
            print("EMA 5:", round(atual["ema5"], 6))
            print("EMA 13:", round(atual["ema13"], 6))
            print("SMA 10:", round(atual["sma"], 6))
            print("ATR 14:", round(atual["atr"], 6))
            print("PONTOS CALL:", atual["pontos_alta"])
            print("PONTOS PUT:", atual["pontos_baixa"])
            print("MERCADO:", "LATERAL" if atual["lateral"] else "DIRECIONAL")

            if sinal:
                lado = sinal["tipo"]
                pontos = sinal["dados"][
                    "pontos_alta" if lado == "CALL" else "pontos_baixa"
                ]

                print("\n" + "!" * 45)
                print("SINAL:", lado)
                print("PONTUACAO:", pontos)
                print("EXPIRACAO DE REFERENCIA: 30 SEGUNDOS")
                print("SINAL SOMENTE PARA ANALISE")
                print("!" * 45)
            else:
                print("SINAL: NENHUM")
                print("AGUARDANDO NOVA OPORTUNIDADE")

        except Exception as erro:
            print("\nERRO DE ANALISE:", erro)

            try:
                if not api.check_connect():
                    print("Reconectando...")
                    api.connect()
                    api.change_balance(CONTA)
            except Exception as erro_conexao:
                print("ERRO DE CONEXAO:", erro_conexao)

        time.sleep(INTERVALO_ANALISE)


if __name__ == "__main__":
    try:
        executar()
    except KeyboardInterrupt:
        print("\nQMS ENCERRADO PELO USUARIO")
    except Exception as erro:
        print("\nERRO FATAL:", erro)
