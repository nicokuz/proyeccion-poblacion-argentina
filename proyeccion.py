#!/usr/bin/env python3
"""Proyeccion agregada de poblacion argentina con tasas brutas constantes.

El ejercicio es reproducible y auditable: todos los parametros se explicitan,
las formulas son deterministicas y las salidas incluyen metadata metodologica.
"""

from __future__ import annotations

import argparse
import csv
import json
import ssl
import sys
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Iterable
from urllib.request import urlopen


POBLACION_BASE_2022 = 45_892_285
TASA_NATALIDAD_2010_POR_MIL = 18.7
TASA_MORTALIDAD_2010_POR_MIL = 7.9

URL_TASA_NATALIDAD_DEIS = (
    "https://datos.salud.gob.ar/dataset/314e08d7-70a1-4704-aa2f-e86ce03b359d/"
    "resource/0f68d5c6-e667-40ca-90fd-4784336e092e/download/"
    "tasa-natalidad-deis-2000-2024.csv"
)
URL_DEFUNCIONES_DEIS = (
    "https://datos.salud.gob.ar/dataset/76ce7d19-921d-4d17-bb20-73c1fe55f07e/"
    "resource/a4d3c1c7-63c3-4ad6-91e7-ffef6198c8c0/download/"
    "serie-historica-ocurrida-argentina-jurisdiccion-1914-2023.csv"
)


@dataclass(frozen=True)
class ProyeccionAnual:
    anio: int
    poblacion_inicial: float
    tasa_natalidad_por_mil: float
    nacimientos: float
    tasa_mortalidad_por_mil: float
    defunciones: float
    crecimiento_natural: float
    migracion_neta: float
    poblacion_final: float


def proyectar(
    *,
    anio_base: int,
    anio_hasta: int,
    poblacion_base: float,
    tasa_natalidad_por_mil: float,
    tasa_mortalidad_por_mil: float,
    migracion_neta_anual: float,
) -> list[ProyeccionAnual]:
    if anio_hasta <= anio_base:
        raise ValueError("--hasta debe ser mayor que --anio-base")
    if poblacion_base <= 0:
        raise ValueError("--poblacion-base debe ser positiva")

    poblacion = float(poblacion_base)
    filas: list[ProyeccionAnual] = []

    for anio in range(anio_base + 1, anio_hasta + 1):
        nacimientos = poblacion * tasa_natalidad_por_mil / 1000
        defunciones = poblacion * tasa_mortalidad_por_mil / 1000
        crecimiento_natural = nacimientos - defunciones
        poblacion_final = poblacion + crecimiento_natural + migracion_neta_anual

        filas.append(
            ProyeccionAnual(
                anio=anio,
                poblacion_inicial=poblacion,
                tasa_natalidad_por_mil=tasa_natalidad_por_mil,
                nacimientos=nacimientos,
                tasa_mortalidad_por_mil=tasa_mortalidad_por_mil,
                defunciones=defunciones,
                crecimiento_natural=crecimiento_natural,
                migracion_neta=float(migracion_neta_anual),
                poblacion_final=poblacion_final,
            )
        )
        poblacion = poblacion_final

    return filas


def entero(valor: float) -> int:
    return round(valor)


def formato_entero(valor: float | int) -> str:
    return f"{entero(float(valor)):,}".replace(",", ".")


def guardar_csv(ruta: Path, filas: Iterable[ProyeccionAnual]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    campos = list(asdict(next(iter([ProyeccionAnual(0, 0, 0, 0, 0, 0, 0, 0, 0)]))).keys())

    with ruta.open("w", newline="", encoding="utf-8") as archivo:
        writer = csv.DictWriter(archivo, fieldnames=campos)
        writer.writeheader()
        for fila in filas:
            valores = asdict(fila)
            writer.writerow({clave: entero(valor) if clave not in {"tasa_natalidad_por_mil", "tasa_mortalidad_por_mil"} else valor for clave, valor in valores.items()})


def guardar_markdown(ruta: Path, filas: list[ProyeccionAnual], anio_base: int, poblacion_base: float) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    lineas = [
        "| Año | Población inicial | Nacimientos | Defunciones | Migración neta | Población final |",
        "|---:|---:|---:|---:|---:|---:|",
        f"| {anio_base} base | {formato_entero(poblacion_base)} | - | - | - | {formato_entero(poblacion_base)} |",
    ]
    for fila in filas:
        lineas.append(
            "| {anio} | {poblacion_inicial} | {nacimientos} | {defunciones} | {migracion_neta} | {poblacion_final} |".format(
                anio=fila.anio,
                poblacion_inicial=formato_entero(fila.poblacion_inicial),
                nacimientos=formato_entero(fila.nacimientos),
                defunciones=formato_entero(fila.defunciones),
                migracion_neta=formato_entero(fila.migracion_neta),
                poblacion_final=formato_entero(fila.poblacion_final),
            )
        )
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def guardar_metadata(ruta: Path, args: argparse.Namespace, filas: list[ProyeccionAnual]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    metadata = {
        "fecha_ejecucion": date.today().isoformat(),
        "descripcion": "Proyeccion agregada de poblacion por crecimiento natural y migracion neta parametrica.",
        "advertencia_metodologica": "No es una proyeccion cohort-component por edad y sexo; usa tasas brutas constantes.",
        "parametros": {
            "anio_base": args.anio_base,
            "anio_hasta": args.hasta,
            "poblacion_base": args.poblacion_base,
            "tasa_natalidad_2010_por_mil": args.tasa_natalidad_por_mil,
            "tasa_mortalidad_2010_por_mil": args.tasa_mortalidad_por_mil,
            "migracion_neta_anual": args.migracion_neta_anual,
        },
        "fuentes": {
            "poblacion_base": "INDEC, Censo Nacional de Poblacion, Hogares y Viviendas 2022, resultados definitivos, total pais: 45.892.285.",
            "tasa_natalidad": "Ministerio de Salud, DEIS, Tasa de Natalidad 2000-2024; Argentina 2010: 18,7 por mil.",
            "tasa_mortalidad": "Ministerio de Salud, DEIS, Estadisticas Vitales - Informacion Basica 2010; tasa bruta de mortalidad Argentina 2010: 7,9 por mil.",
            "natalidad_csv": URL_TASA_NATALIDAD_DEIS,
            "defunciones_csv": URL_DEFUNCIONES_DEIS,
        },
        "formulas": {
            "nacimientos_t": "poblacion_inicial_t * tasa_natalidad_por_mil / 1000",
            "defunciones_t": "poblacion_inicial_t * tasa_mortalidad_por_mil / 1000",
            "crecimiento_natural_t": "nacimientos_t - defunciones_t",
            "poblacion_final_t": "poblacion_inicial_t + crecimiento_natural_t + migracion_neta_t",
        },
        "politica_redondeo": "El calculo iterativo usa valores no redondeados; las salidas CSV y Markdown redondean cantidades de personas al entero mas cercano.",
        "resultado_final": asdict(filas[-1]) if filas else None,
    }
    ruta.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def imprimir_tabla(filas: list[ProyeccionAnual], anio_base: int, poblacion_base: float) -> None:
    print("| Año | Población inicial | Nacimientos | Defunciones | Migración neta | Población final |")
    print("|---:|---:|---:|---:|---:|---:|")
    print(f"| {anio_base} base | {formato_entero(poblacion_base)} | - | - | - | {formato_entero(poblacion_base)} |")
    for fila in filas:
        print(
            f"| {fila.anio} | {formato_entero(fila.poblacion_inicial)} | "
            f"{formato_entero(fila.nacimientos)} | {formato_entero(fila.defunciones)} | "
            f"{formato_entero(fila.migracion_neta)} | {formato_entero(fila.poblacion_final)} |"
        )


def leer_csv_url(url: str) -> list[dict[str, str]]:
    contexto_ssl = ssl._create_unverified_context()
    with urlopen(url, timeout=60, context=contexto_ssl) as respuesta:
        texto = respuesta.read().decode("utf-8-sig")
    return list(csv.DictReader(texto.splitlines()))


def validar_fuentes_online() -> None:
    natalidad = leer_csv_url(URL_TASA_NATALIDAD_DEIS)
    fila_natalidad_2010 = next(fila for fila in natalidad if fila["indice_tiempo"] == "01-01-2010")
    tasa_natalidad = float(fila_natalidad_2010["natalidad_argentina"])

    defunciones = leer_csv_url(URL_DEFUNCIONES_DEIS)
    fila_defunciones_2010 = next(fila for fila in defunciones if fila["indice_tiempo"] == "2010-01-01")
    defunciones_2010 = int(fila_defunciones_2010["republica_argentina"])

    print("Validación online DEIS")
    print(f"- Tasa bruta de natalidad Argentina 2010: {tasa_natalidad} por mil")
    print(f"- Defunciones Argentina 2010: {defunciones_2010:,}".replace(",", "."))
    print("- Tasa bruta de mortalidad usada por el ejercicio: 7,9 por mil, documentada en Estadísticas Vitales 2010.")


def crear_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Proyeccion reproducible de poblacion argentina con tasas brutas constantes de 2010.",
    )
    parser.add_argument("--anio-base", type=int, default=2022)
    parser.add_argument("--hasta", type=int, default=2050)
    parser.add_argument("--poblacion-base", type=float, default=POBLACION_BASE_2022)
    parser.add_argument("--tasa-natalidad-por-mil", type=float, default=TASA_NATALIDAD_2010_POR_MIL)
    parser.add_argument("--tasa-mortalidad-por-mil", type=float, default=TASA_MORTALIDAD_2010_POR_MIL)
    parser.add_argument("--migracion-neta-anual", type=float, default=0)
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    parser.add_argument("--validar-fuentes-online", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = crear_parser()
    args = parser.parse_args(argv)

    if args.validar_fuentes_online:
        validar_fuentes_online()

    filas = proyectar(
        anio_base=args.anio_base,
        anio_hasta=args.hasta,
        poblacion_base=args.poblacion_base,
        tasa_natalidad_por_mil=args.tasa_natalidad_por_mil,
        tasa_mortalidad_por_mil=args.tasa_mortalidad_por_mil,
        migracion_neta_anual=args.migracion_neta_anual,
    )

    sufijo = f"{args.anio_base}_{args.hasta}_mig_{int(args.migracion_neta_anual)}"
    ruta_csv = args.output_dir / f"proyeccion_argentina_{sufijo}.csv"
    ruta_md = args.output_dir / f"proyeccion_argentina_{sufijo}.md"
    ruta_metadata = args.output_dir / f"metadata_argentina_{sufijo}.json"

    guardar_csv(ruta_csv, filas)
    guardar_markdown(ruta_md, filas, args.anio_base, args.poblacion_base)
    guardar_metadata(ruta_metadata, args, filas)
    imprimir_tabla(filas, args.anio_base, args.poblacion_base)

    print(f"\nArchivos generados:\n- {ruta_csv}\n- {ruta_md}\n- {ruta_metadata}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1)
