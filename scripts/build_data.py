import pandas as pd
import json
import unicodedata
import re
import math
from pathlib import Path
import argparse

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
archivo_excel = RAIZ_PROYECTO / "excel/unidades.xlsx"
salida_json = RAIZ_PROYECTO / "data/unidades.json"


def optimizar_geojson_mexico(
    archivo_entrada,
    archivo_salida,
    tolerancia_metros=500,
):
    """
    Optimiza el GeoJSON de entidades federativas de INEGI
    para su visualización en Leaflet.

    - Conserva únicamente atributos necesarios.
    - Normaliza el CRS a EPSG:4326.
    - Simplifica geometrías preservando topología.
    - Genera un GeoJSON más ligero para GitHub Pages.
    """

    archivo_entrada = Path(archivo_entrada)
    archivo_salida = Path(archivo_salida)

    print("\n==========================================")
    print("OPTIMIZACIÓN DE CARTOGRAFÍA")
    print("==========================================")

    if not archivo_entrada.exists():
        print(
            "No se encontró el GeoJSON original. "
            "Se omite la generación cartográfica."
        )
        return

    tamano_original = archivo_entrada.stat().st_size

    print(f"Entrada: {archivo_entrada}")
    print(f"Tamaño original: {tamano_original / 1024 / 1024:.2f} MB")

    # -------------------------------------------------
    # LEER GEOJSON
    # -------------------------------------------------

    import geopandas as gpd
    gdf = gpd.read_file(archivo_entrada)

    print(f"Entidades encontradas: {len(gdf):,}")
    print(f"CRS detectado: {gdf.crs}")

    # -------------------------------------------------
    # VALIDAR 32 ENTIDADES
    # -------------------------------------------------

    if len(gdf) != 32:
        print(
            f"ADVERTENCIA: se esperaban 32 entidades " f"y se encontraron {len(gdf)}."
        )

    # -------------------------------------------------
    # CRS
    # -------------------------------------------------

    # El archivo de INEGI declara EPSG:6365.
    # Si GeoPandas no lo detecta, se asigna explícitamente.
    if gdf.crs is None:
        print("CRS no detectado. Se asignará EPSG:6365.")
        gdf = gdf.set_crs(
            epsg=6365,
            allow_override=True,
        )

    # Normalizar salida para Leaflet.
    gdf = gdf.to_crs(epsg=4326)

    # -------------------------------------------------
    # CONSERVAR ATRIBUTOS NECESARIOS
    # -------------------------------------------------

    columnas_utiles = [
        "cvegeo",
        "cve_ent",
        "nomgeo",
        "nom_abrev",
        "geometry",
    ]

    columnas_disponibles = [
        columna for columna in columnas_utiles if columna in gdf.columns
    ]

    gdf = gdf[columnas_disponibles]

    # -------------------------------------------------
    # SIMPLIFICAR EN METROS
    # -------------------------------------------------

    # EPSG:6372 permite trabajar en una proyección
    # métrica apropiada para México.
    gdf_metros = gdf.to_crs(epsg=6372)

    gdf_metros["geometry"] = gdf_metros.geometry.simplify(
        tolerance=tolerancia_metros,
        preserve_topology=True,
    )

    # Volver a WGS84 para Leaflet.
    gdf = gdf_metros.to_crs(epsg=4326)

    # -------------------------------------------------
    # VALIDAR GEOMETRÍAS
    # -------------------------------------------------

    invalidas = (~gdf.geometry.is_valid).sum()
    vacias = gdf.geometry.is_empty.sum()

    print(f"Geometrías inválidas: {invalidas}")
    print(f"Geometrías vacías: {vacias}")

    if invalidas > 0 or vacias > 0:
        raise ValueError("La simplificación produjo geometrías " "inválidas o vacías.")

    # -------------------------------------------------
    # EXPORTAR
    # -------------------------------------------------

    archivo_salida.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    gdf.to_file(
        archivo_salida,
        driver="GeoJSON",
    )

    tamano_final = archivo_salida.stat().st_size

    reduccion = (1 - tamano_final / tamano_original) * 100 if tamano_original else 0

    print(f"Salida: {archivo_salida}")
    print(f"Tamaño final: " f"{tamano_final / 1024 / 1024:.2f} MB")
    print(f"Reducción: {reduccion:.1f}%")
    print("Cartografía generada correctamente.")


# =====================================================
# GENERAR CARTOGRAFÍA OPTIMIZADA
# =====================================================

archivo_geo_original = RAIZ_PROYECTO / "data" / "mexico_estados_original.geojson"

archivo_geo_salida = RAIZ_PROYECTO / "data" / "mexico_estados.geojson"

parser = argparse.ArgumentParser()
parser.add_argument("--cartografia", action="store_true", help="Regenerar GeoJSON desde la fuente local")
args = parser.parse_args()
if args.cartografia:
    optimizar_geojson_mexico(
        archivo_entrada=archivo_geo_original,
        archivo_salida=archivo_geo_salida,
        tolerancia_metros=500,
    )



def normalizar_columna(col):
    col = str(col).replace("\n", " ").strip().lower()
    col = unicodedata.normalize("NFKD", col)
    col = "".join(c for c in col if not unicodedata.combining(c))
    col = re.sub(r"\s+", "_", col)
    col = col.replace("/", "_")
    return col


def limpiar_decimal(valor):
    if pd.isna(valor):
        return None

    valor = str(valor).strip()
    valor = valor.replace(",", ".")
    valor = valor.replace("%", "")

    try:
        numero = float(valor)
        if math.isnan(numero) or math.isinf(numero):
            return None
        return numero
    except Exception:
        return None


def limpiar_entero(valor):
    if pd.isna(valor):
        return 0

    try:
        numero = float(str(valor).replace(",", "."))
        if math.isnan(numero) or math.isinf(numero):
            return 0
        return int(numero)
    except Exception:
        return 0


def limpiar_texto(valor):
    if pd.isna(valor):
        return ""
    return str(valor).strip()


def limpiar_json(obj):
    if isinstance(obj, dict):
        return {k: limpiar_json(v) for k, v in obj.items()}

    if isinstance(obj, list):
        return [limpiar_json(v) for v in obj]

    if obj is None:
        return None

    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None

    try:
        if pd.isna(obj):
            return None
    except Exception:
        pass

    return obj


df = pd.read_excel(archivo_excel)

df.columns = [normalizar_columna(c) for c in df.columns]

rename_map = {
    "nombre_de_la_unidad": "nombre_unidad",
    "categoria_gerencial_ampliada": "categoria_gerencial",
    "estatus_de_operacion": "estatus_operacion",
    "nivel_atencion": "nivel_atencion",
    "total_quirofanos": "total_quirofanos",
    "total_camas": "total_camas",
    "formato_tics_servicios": "formato_tics_servicios",
    "entrega_de_equipos___red": "entrega_equipos_red",
    "entrega_de_equipos_red": "entrega_equipos_red",
    "formato_pheds": "formato_pheds",
    "formato_moce": "formato_moce",
    "cargas_pheds": "cargas_pheds",
    "cargas_moce": "cargas_moce",
    "capacitaciones": "capacitaciones",
    "uso_pheds": "uso_pheds",
    "uso_moce": "uso_moce",
}
df = df.rename(columns=rename_map)

if "total" in df.columns and "total_camas" not in df.columns:
    df = df.rename(columns={"total": "total_camas"})

columnas_texto = [
    "clues",
    "inst",
    "entidad",
    "tipo_entidad",
    "municipio",
    "nombre_unidad",
    "categoria_gerencial",
    "prioridad",
    "tipologia",
    "subtipologia",
    "estatus_operacion",
    "nivel_atencion",
    "estrato_unidad",
    "formato_tics_servicios",
    "entrega_equipos_red",
    "formato_pheds",
    "formato_moce",
    "cargas_pheds",
    "cargas_moce",
    "capacitaciones",
    "uso_pheds",
    "uso_moce",
    "observaciones",
]

for col in columnas_texto:
    if col in df.columns:
        df[col] = df[col].apply(limpiar_texto)

for col in ["latitud", "longitud", "avance"]:
    if col in df.columns:
        df[col] = df[col].apply(limpiar_decimal)

for col in ["total_consultorios", "total_quirofanos", "total_camas"]:
    if col in df.columns:
        df[col] = df[col].apply(limpiar_entero)

df = df.dropna(subset=["latitud", "longitud"], how="any")

if "clues" in df.columns:
    df = df[df["clues"].astype(str).str.strip() != ""]

df = df.replace([float("inf"), float("-inf")], None)
df = df.astype(object)
df = df.where(pd.notnull(df), None)

registros = df.to_dict(orient="records")
registros = limpiar_json(registros)

salida_json.parent.mkdir(parents=True, exist_ok=True)

with open(salida_json, "w", encoding="utf-8") as f:
    json.dump(registros, f, ensure_ascii=False, indent=4, allow_nan=False)

print("JSON generado correctamente")
print(f"Registros exportados: {len(registros):,}")
print(salida_json)

# =====================================================
# EXPORTAR ACCIONES DE PREPARACIÓN E IMPLEMENTACIÓN
# =====================================================
from build_implementacion import generar_implementacion
generar_implementacion()
