"""Exporta las acciones reportadas, conservando datos faltantes y notas."""

import json
import re
import unicodedata
from pathlib import Path
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "excel" / "Preparaciones_Implementación_EDS.xlsx"
TARGET = ROOT / "data" / "implementacion.json"


def normalizar(s):
    return re.sub(
        r"[^a-z0-9]",
        "",
        unicodedata.normalize("NFKD", str(s))
        .encode("ascii", "ignore")
        .decode()
        .lower(),
    )


COMPONENTES = [
    ("computadoras", "Computadoras entregadas", "computadoras"),
    ("impresoras", "Impresoras entregadas", "impresoras"),
    (
        "telecom",
        "Infraestructura de telecomunicaciones (switches y AP’s) entregados",
        "infraestructuradetelecomunicaciones",
    ),
    ("vpn", "Configuración de VPN S25", "configuraciondevpn"),
    (
        "colecta",
        "Número de hospitales con colecta de información MoCE y PHEDS",
        "numerodehospitalesconcolecta",
    ),
    (
        "cargas",
        "Número de hospitales cargados en el sistema",
        "numerodehospitalescargados",
    ),
    ("usuarios", "Número de usuarios entregados", "numerodeusuariosentregados"),
    ("personas", "Número de personas capacitadas", "numerodepersonascapacitadas"),
    ("hospitales", "Número de hospitales capacitados", "numerodehospitalescapacitados"),
    ("dias", "Número de días de capacitación", "numerodediasdecapacitacion"),
]


def interpretar(v, componente):
    if v is None or str(v).strip() == "":
        return {"valor": None, "nota": None}
    if (
        isinstance(v, (int, float))
        and not isinstance(v, bool)
        and v >= 0
        and int(v) == v
    ):
        return {"valor": int(v), "nota": None}
    s = str(v).strip()
    if componente == "telecom":
        m = re.fullmatch(r"(\d+)\s*SW,\s*(\d+)\s*AP['’´]?s", s, re.I)
        if m:
            return {
                "valor": int(m[1]) + int(m[2]),
                "nota": s,
                "switches": int(m[1]),
                "aps": int(m[2]),
            }
    if componente == "dias" and re.fullmatch(r"\d+\s*\([^)]*\)", s):
        return {"valor": int(s.split()[0]), "nota": s}
    return {"valor": None, "nota": s}


def generar_implementacion():
    wb = load_workbook(SOURCE, data_only=True)
    entidades = {}
    for ws in wb:
        clave = normalizar(ws.title)
        if clave == "cdmx":
            clave = "ciudaddemexico"
        if clave in entidades:
            raise ValueError(f"Entidad duplicada: {ws.title}")
        filas = {}
        for row in ws.iter_rows(min_col=2, max_col=4, values_only=True):
            matches = [c for c in COMPONENTES if normalizar(row[0]).startswith(c[2])]
            if not matches:
                continue
            id = matches[0][0]
            if id in filas:
                raise ValueError(f"{ws.title}: componente duplicado {id}")
            filas[id] = {
                k: interpretar(v, id) for k, v in zip(("numero", "pendiente"), row[1:])
            }
        if set(filas) != {c[0] for c in COMPONENTES}:
            raise ValueError(
                f"{ws.title}: componentes faltantes {set(c[0] for c in COMPONENTES)-set(filas)}"
            )
        entidades[clave] = {"entidad": ws.title, "componentes": filas}
    nacional = {}
    for id, _, _ in COMPONENTES:
        nacional[id] = {}
        for campo in ("numero", "pendiente"):
            celdas = [e["componentes"][id][campo] for e in entidades.values()]
            valores = [c["valor"] for c in celdas if c["valor"] is not None]
            nacional[id][campo] = {
                "valor": sum(valores) if valores else None,
                "reportadas": len(valores),
                "total": len(celdas),
                "nota": None,
            }
    resultado = {
        "fuente": SOURCE.name,
        "componentes": [
            {"id": id, "nombre": nombre, "etapa": 1 if i < 6 else 2}
            for i, (id, nombre, _) in enumerate(COMPONENTES)
        ],
        "entidades": entidades,
        "nacional": nacional,
    }
    TARGET.parent.mkdir(exist_ok=True)
    tmp = TARGET.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2, allow_nan=False),
        encoding="utf-8",
    )
    tmp.replace(TARGET)
    print(
        f"Acciones: {len(entidades)} entidades, {len(COMPONENTES)} componentes. {TARGET}"
    )
    return resultado


if __name__ == "__main__":
    generar_implementacion()
