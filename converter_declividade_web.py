# -*- coding: utf-8 -*-

# ============================================================
# GEOBUILD PORTO
# CONVERSOR DE DECLIVIDADE PARA WEBGIS
#
# Autor: Tiago Cardoso
#
# Entrada:
# MDT_Porto_Web.tif
#
# Saída:
# declividade_porto.json.gz
#
# Sistema de coordenadas: EPSG:3763
# Resolução espacial: 10 metros
# Unidade de declividade: graus
# ============================================================


# ============================================================
# 1. IMPORTAR BIBLIOTECAS
# ============================================================

import json
import gzip

from pathlib import Path

import numpy as np
import rasterio


# ============================================================
# 2. DEFINIR CAMINHOS
# ============================================================

PASTA = Path(
    r"C:\Users\bhb_v\Desktop\biblioteca"
    r"\Projeto_Final_SIG_Tiago_Cardoso"
)

ENTRADA = PASTA / "MDT_Porto_Web.tif"

SAIDA = PASTA / "declividade_porto.json.gz"


# ============================================================
# 3. INICIAR PROCESSAMENTO
# ============================================================

print("\n" + "=" * 50)
print("GEOBUILD PORTO")
print("CONVERSOR DE DECLIVIDADE")
print("=" * 50)


# ============================================================
# 4. VERIFICAR ARQUIVO DE ENTRADA
# ============================================================

print("\n[1/6] Verificando arquivo MDT...")

if not ENTRADA.is_file():

    raise FileNotFoundError(
        f"Arquivo não encontrado:\n{ENTRADA}"
    )

print("Arquivo encontrado:", ENTRADA.name)


# ============================================================
# 5. LER MODELO DIGITAL DE TERRENO
# ============================================================

print("\n[2/6] Lendo dados altimétricos...")

with rasterio.open(ENTRADA) as src:

    if src.crs is None or src.crs.to_epsg() != 3763:

        raise ValueError(
            "O MDT deve utilizar EPSG:3763."
        )

    if src.count != 1:

        raise ValueError(
            "O MDT deve possuir apenas uma banda."
        )

    if src.transform.b != 0 or src.transform.d != 0:

        raise ValueError(
            "O raster não deve possuir rotação."
        )

    dados = src.read(1, masked=True)

    transformacao = src.transform

    largura = src.width

    altura = src.height

    resolucao_x = abs(src.res[0])

    resolucao_y = abs(src.res[1])

    print("Largura:", largura)
    print("Altura:", altura)
    print("Resolução:", src.res)
    print("CRS:", src.crs)


# ============================================================
# 6. PREPARAR MATRIZ DE ALTITUDES
# ============================================================

print("\n[3/6] Preparando matriz...")

altitude = dados.filled(np.nan).astype(
    np.float64
)

# Identificar células com dados válidos.

validos = np.isfinite(altitude)

# Verificar se existem dados válidos.

if not np.any(validos):

    raise ValueError(
        "O MDT não contém altitudes válidas."
    )

# Criar matriz temporária para o cálculo.

altitude_calculo = altitude.copy()

altitude_calculo[~validos] = 0


# ============================================================
# 7. CALCULAR DECLIVIDADE
# ============================================================

print("\n[4/6] Calculando declividade...")

# Calcular as variações de altitude
# nas direções X e Y.
#
# np.gradient utiliza diferenças centrais
# nas células interiores.
#
# O cálculo considera as resoluções espaciais
# do raster, expressas em metros.

gradiente_y, gradiente_x = np.gradient(
    altitude_calculo,
    resolucao_y,
    resolucao_x
)

# Calcular a magnitude do gradiente.

magnitude = np.sqrt(
    gradiente_x ** 2 +
    gradiente_y ** 2
)

# Converter a magnitude para graus.

declividade = np.degrees(
    np.arctan(magnitude)
)


# ============================================================
# 8. TRATAR CÉLULAS SEM DADOS
# ============================================================

# Evitar valores artificiais junto a células
# sem informação altimétrica.
#
# Uma célula só será considerada válida
# quando ela e os seus vizinhos imediatos
# nas direções horizontal e vertical
# possuírem altitudes válidas.

vizinhos_validos = validos.copy()

vizinhos_validos[1:, :] &= validos[:-1, :]

vizinhos_validos[:-1, :] &= validos[1:, :]

vizinhos_validos[:, 1:] &= validos[:, :-1]

vizinhos_validos[:, :-1] &= validos[:, 1:]

# Invalidar as células próximas de NoData.

declividade[~vizinhos_validos] = np.nan

# Arredondar para uma casa decimal.

declividade = np.round(
    declividade,
    1
)


# ============================================================
# 9. PREPARAR DADOS PARA JSON
# ============================================================

print("\n[5/6] Preparando dados para o website...")

valores_json = [

    [
        float(valor)
        if np.isfinite(valor)
        else None

        for valor in linha
    ]

    for linha in declividade
]


# ============================================================
# 10. ORGANIZAR METADADOS GEOGRÁFICOS
# ============================================================

resultado = {

    "projeto": "GeoBuild Porto",

    "variavel": "declividade",

    "unidade": "graus",

    "crs": "EPSG:3763",

    "largura": largura,

    "altura": altura,

    "origem_x": transformacao.c,

    "origem_y": transformacao.f,

    "pixel_x": transformacao.a,

    "pixel_y": transformacao.e,

    "dados": valores_json

}


# ============================================================
# 11. GUARDAR FICHEIRO COMPRIMIDO
# ============================================================

print("\n[6/6] Guardando arquivo...")

with gzip.open(
    SAIDA,
    "wt",
    encoding="utf-8",
    compresslevel=9
) as ficheiro:

    json.dump(
        resultado,
        ficheiro,
        separators=(",", ":"),
        allow_nan=False
    )


# ============================================================
# 12. CALCULAR ESTATÍSTICAS
# ============================================================

valores_validos = declividade[
    np.isfinite(declividade)
]

tamanho_mb = SAIDA.stat().st_size / (
    1024 * 1024
)


# ============================================================
# 13. APRESENTAR RESULTADOS
# ============================================================

print("\n" + "=" * 50)
print("CONVERSÃO CONCLUÍDA")
print("=" * 50)

print("\nArquivo:", SAIDA.name)

print(
    f"Tamanho: {tamanho_mb:.2f} MB"
)

print(
    "Células válidas:",
    valores_validos.size
)

if valores_validos.size > 0:

    print(
        "Declividade mínima:",
        round(
            float(np.min(valores_validos)),
            2
        ),
        "graus"
    )

    print(
        "Declividade máxima:",
        round(
            float(np.max(valores_validos)),
            2
        ),
        "graus"
    )

    print(
        "Declividade média:",
        round(
            float(np.mean(valores_validos)),
            2
        ),
        "graus"
    )

print("\nDados preparados para o GeoBuild Porto.")

print("=" * 50)
