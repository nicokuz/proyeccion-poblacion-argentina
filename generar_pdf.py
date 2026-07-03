#!/usr/bin/env python3
"""Genera un PDF final del informe con biblioteca estandar.

El PDF se construye directamente con comandos PDF basicos para evitar
dependencias externas y preservar reproducibilidad en entornos minimos.
"""

from __future__ import annotations

import argparse
import csv
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from textwrap import wrap


A4_W = 595
A4_H = 842
MARGIN = 54
FONT = "F1"


@dataclass(frozen=True)
class Fila:
    anio: int
    poblacion_inicial: int
    nacimientos: int
    defunciones: int
    crecimiento_natural: int
    migracion_neta: int
    poblacion_final: int


class PDF:
    def __init__(self) -> None:
        self.pages: list[str] = []
        self.current: list[str] = []
        self.y = A4_H - MARGIN

    def new_page(self) -> None:
        if self.current:
            self.pages.append("\n".join(self.current))
        self.current = []
        self.y = A4_H - MARGIN

    def ensure(self, height: float) -> None:
        if self.y - height < MARGIN:
            self.new_page()

    def raw(self, command: str) -> None:
        self.current.append(command)

    def text(self, x: float, y: float, value: str, size: int = 10, bold: bool = False) -> None:
        font = "F2" if bold else FONT
        self.raw(f"BT /{font} {size} Tf {x:.2f} {y:.2f} Td ({escape_pdf(value)}) Tj ET")

    def paragraph(self, text: str, size: int = 10, leading: int = 13, width_chars: int = 96) -> None:
        lines = wrap(text, width=width_chars, break_long_words=False)
        self.ensure(max(leading, len(lines) * leading + 4))
        for line in lines:
            self.text(MARGIN, self.y, line, size=size)
            self.y -= leading
        self.y -= 5

    def heading(self, text: str, size: int = 14) -> None:
        self.ensure(30)
        self.y -= 4
        self.text(MARGIN, self.y, text, size=size, bold=True)
        self.y -= size + 10

    def small_gap(self) -> None:
        self.y -= 8

    def save(self, path: Path) -> None:
        if self.current:
            self.pages.append("\n".join(self.current))
            self.current = []
        path.parent.mkdir(parents=True, exist_ok=True)
        write_pdf(path, self.pages)


def escape_pdf(value: str) -> str:
    return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def fmt(value: int | float) -> str:
    return f"{round(value):,}".replace(",", ".")


def fmt_decimal(value: int | float, decimals: int = 1) -> str:
    return f"{value:.{decimals}f}".replace(".", ",")


def leer_filas(path: Path) -> list[Fila]:
    with path.open(newline="", encoding="utf-8") as file:
        rows = csv.DictReader(file)
        return [
            Fila(
                anio=int(row["anio"]),
                poblacion_inicial=int(row["poblacion_inicial"]),
                nacimientos=int(row["nacimientos"]),
                defunciones=int(row["defunciones"]),
                crecimiento_natural=int(row["crecimiento_natural"]),
                migracion_neta=int(row["migracion_neta"]),
                poblacion_final=int(row["poblacion_final"]),
            )
            for row in rows
        ]


def escala(value: float, vmin: float, vmax: float, amin: float, amax: float) -> float:
    if vmax == vmin:
        return (amin + amax) / 2
    return amin + (value - vmin) * (amax - amin) / (vmax - vmin)


def nice_step(rango: float, ticks: int = 5) -> float:
    bruto = rango / max(1, ticks)
    if bruto <= 0:
        return 1
    potencia = 10 ** int(f"{bruto:e}".split("e")[1])
    fraccion = bruto / potencia
    if fraccion <= 1:
        nice = 1
    elif fraccion <= 2:
        nice = 2
    elif fraccion <= 5:
        nice = 5
    else:
        nice = 10
    return nice * potencia


def nice_domain(values: list[float], include_zero: bool = False) -> tuple[float, float, list[float]]:
    observed_min = min(values)
    observed_max = max(values)
    if include_zero:
        observed_min = min(0, observed_min)
        observed_max = max(0, observed_max)
    step = nice_step(max(1e-9, observed_max - observed_min))
    ymin = step * int(observed_min / step)
    if ymin > observed_min:
        ymin -= step
    ymax = step * int(observed_max / step)
    if ymax < observed_max:
        ymax += step
    ticks = []
    value = ymin
    while value <= ymax + step / 2:
        ticks.append(round(value, 10))
        value += step
    return ymin, ymax, ticks


def draw_chart(
    pdf: PDF,
    title: str,
    subtitle: str,
    years: list[int],
    series: list[tuple[str, list[float], tuple[float, float, float]]],
    y_label: str,
    unit_label: str,
    axis_note: str,
    include_zero: bool = False,
) -> None:
    chart_h = 265
    pdf.ensure(chart_h + 52)
    x0 = MARGIN + 45
    x1 = A4_W - MARGIN
    y0 = pdf.y - 35
    y1 = pdf.y - chart_h
    values = [value for _, data, _ in series for value in data]
    ymin, ymax, ticks_y = nice_domain(values, include_zero=include_zero)

    pdf.text(MARGIN, pdf.y, title, size=11, bold=True)
    pdf.y -= 14
    pdf.text(MARGIN, pdf.y, subtitle, size=9)
    pdf.y -= 10

    for val in ticks_y:
        y = escala(val, ymin, ymax, y1, y0)
        pdf.raw(f"0.82 0.82 0.82 RG 0.5 w {x0:.2f} {y:.2f} m {x1:.2f} {y:.2f} l S")
        pdf.text(MARGIN, y - 3, fmt_decimal(val), size=7)

    pdf.raw(f"0 0 0 RG 1 w {x0:.2f} {y1:.2f} m {x1:.2f} {y1:.2f} l S")
    pdf.raw(f"0 0 0 RG 1 w {x0:.2f} {y1:.2f} m {x0:.2f} {y0:.2f} l S")
    pdf.text((x0 + x1) / 2 - 12, y1 - 24, "Año", size=8)
    pdf.text(MARGIN, y0 + 10, y_label, size=8)

    tick_step = 5
    for year in range(min(years), max(years) + 1, tick_step):
        x = escala(year, min(years), max(years), x0, x1)
        pdf.raw(f"0 0 0 RG 0.5 w {x:.2f} {y1:.2f} m {x:.2f} {y1 - 4:.2f} l S")
        pdf.text(x - 9, y1 - 15, str(year), size=7)

    for idx, (name, data, rgb) in enumerate(series):
        r, g, b = rgb
        commands = [f"{r:.3f} {g:.3f} {b:.3f} RG 1.8 w"]
        for point_idx, (year, value) in enumerate(zip(years, data)):
            x = escala(year, min(years), max(years), x0, x1)
            y = escala(value, ymin, ymax, y1, y0)
            commands.append(f"{x:.2f} {y:.2f} {'m' if point_idx == 0 else 'l'}")
        commands.append("S")
        pdf.raw(" ".join(commands))
        lx = x0 + idx * 140
        ly = y1 - 42
        pdf.raw(f"{r:.3f} {g:.3f} {b:.3f} RG 2 w {lx:.2f} {ly:.2f} m {lx + 25:.2f} {ly:.2f} l S")
        pdf.text(lx + 30, ly - 3, name, size=8)
        end_x = escala(years[-1], min(years), max(years), x0, x1)
        end_y = escala(data[-1], ymin, ymax, y1, y0)
        pdf.raw(f"{r:.3f} {g:.3f} {b:.3f} rg {end_x - 2.8:.2f} {end_y - 2.8:.2f} 5.6 5.6 re f")
        pdf.text(min(end_x + 6, x1 - 98), end_y + 5, f"{name}: {fmt_decimal(data[-1])} {unit_label}", size=7, bold=True)

    pdf.text(x0, y1 - 58, axis_note, size=7)
    pdf.y = y1 - 72


def draw_component_chart(pdf: PDF, filas: list[Fila]) -> None:
    chart_h = 265
    pdf.ensure(chart_h + 68)
    x0 = MARGIN + 45
    x1 = A4_W - MARGIN
    y0 = pdf.y - 35
    y1 = pdf.y - chart_h
    years = [row.anio for row in filas]
    natural = [row.crecimiento_natural / 1000 for row in filas]
    migration = [row.migracion_neta / 1000 for row in filas]
    total = [(row.crecimiento_natural + row.migracion_neta) / 1000 for row in filas]
    ymin, ymax, ticks_y = nice_domain(natural + migration + total, include_zero=True)
    zero_y = escala(0, ymin, ymax, y1, y0)
    bar_width = (x1 - x0) / len(years) * 0.62

    pdf.text(MARGIN, pdf.y, "Figura 3. Cambio anual de población", size=11, bold=True)
    pdf.y -= 14
    pdf.text(MARGIN, pdf.y, "Descomposición en crecimiento natural y migración neta.", size=9)
    pdf.y -= 10

    for val in ticks_y:
        y = escala(val, ymin, ymax, y1, y0)
        pdf.raw(f"0.82 0.82 0.82 RG 0.5 w {x0:.2f} {y:.2f} m {x1:.2f} {y:.2f} l S")
        pdf.text(MARGIN, y - 3, fmt_decimal(val), size=7)
    pdf.raw(f"0 0 0 RG 1 w {x0:.2f} {y1:.2f} m {x1:.2f} {y1:.2f} l S")
    pdf.raw(f"0 0 0 RG 1 w {x0:.2f} {y1:.2f} m {x0:.2f} {y0:.2f} l S")
    pdf.raw(f"0 0 0 RG 0.8 w {x0:.2f} {zero_y:.2f} m {x1:.2f} {zero_y:.2f} l S")
    pdf.text((x0 + x1) / 2 - 12, y1 - 24, "Año", size=8)
    pdf.text(MARGIN, y0 + 10, "Miles de personas por año", size=8)

    for year in range(min(years), max(years) + 1, 5):
        x = escala(year, min(years), max(years), x0, x1)
        pdf.text(x - 9, y1 - 15, str(year), size=7)

    for year, nat, mig in zip(years, natural, migration):
        x = escala(year, min(years), max(years), x0, x1)
        y_nat = escala(nat, ymin, ymax, y1, y0)
        pdf.raw(f"0.329 0.510 0.208 rg {x - bar_width / 2:.2f} {min(y_nat, zero_y):.2f} {bar_width:.2f} {abs(zero_y - y_nat):.2f} re f")
        if mig != 0:
            y_mig = escala(nat + mig, ymin, ymax, y1, y0)
            pdf.raw(f"0.4 0.4 0.4 rg {x - bar_width / 2:.2f} {min(y_nat, y_mig):.2f} {bar_width:.2f} {abs(y_nat - y_mig):.2f} re f")

    commands = ["0.184 0.333 0.592 RG 1.8 w"]
    for idx, (year, value) in enumerate(zip(years, total)):
        x = escala(year, min(years), max(years), x0, x1)
        y = escala(value, ymin, ymax, y1, y0)
        commands.append(f"{x:.2f} {y:.2f} {'m' if idx == 0 else 'l'}")
    commands.append("S")
    pdf.raw(" ".join(commands))
    pdf.raw(f"0.329 0.510 0.208 rg {x0:.2f} {y1 - 47:.2f} 10 7 re f")
    pdf.text(x0 + 15, y1 - 47, "Crecimiento natural", size=7)
    pdf.raw(f"0.4 0.4 0.4 rg {x0 + 125:.2f} {y1 - 47:.2f} 10 7 re f")
    pdf.text(x0 + 140, y1 - 47, "Migración neta", size=7)
    pdf.raw(f"0.184 0.333 0.592 RG 1.8 w {x0 + 240:.2f} {y1 - 43:.2f} m {x0 + 265:.2f} {y1 - 43:.2f} l S")
    pdf.text(x0 + 270, y1 - 47, "Cambio total", size=7)
    pdf.text(x0, y1 - 62, "Eje Y expresado en miles de personas por año. Barras: componentes; línea: cambio total anual.", size=7)
    pdf.y = y1 - 76


def draw_table(pdf: PDF, filas: list[Fila]) -> None:
    selected = [filas[0]] + [row for row in filas if row.anio % 5 == 0]
    pdf.ensure(190)
    pdf.text(MARGIN, pdf.y, "Tabla 1", size=10, bold=True)
    pdf.y -= 13
    pdf.text(MARGIN, pdf.y, "Proyección de población argentina en años seleccionados", size=10)
    pdf.y -= 18
    columns = ["Año", "Pob. inicial", "Nacimientos", "Defunciones", "Migración", "Pob. final"]
    xs = [MARGIN, 96, 181, 275, 365, 445]
    for x, col in zip(xs, columns):
        pdf.text(x, pdf.y, col, size=8, bold=True)
    pdf.y -= 7
    pdf.raw(f"0 0 0 RG 0.8 w {MARGIN} {pdf.y:.2f} m {A4_W - MARGIN} {pdf.y:.2f} l S")
    pdf.y -= 13
    for row in selected:
        values = [
            str(row.anio),
            fmt(row.poblacion_inicial),
            fmt(row.nacimientos),
            fmt(row.defunciones),
            fmt(row.migracion_neta),
            fmt(row.poblacion_final),
        ]
        for x, val in zip(xs, values):
            pdf.text(x, pdf.y, val, size=8)
        pdf.y -= 13
    pdf.raw(f"0 0 0 RG 0.8 w {MARGIN} {pdf.y + 4:.2f} m {A4_W - MARGIN} {pdf.y + 4:.2f} l S")
    pdf.y -= 6
    pdf.paragraph(
        "Nota. Los valores están redondeados al entero más cercano. El cálculo iterativo usa valores no redondeados.",
        size=8,
        leading=10,
        width_chars=110,
    )


def add_page_numbers(pdf_path: Path) -> None:
    # Page numbers are omitted intentionally because adding them post hoc would
    # require rewriting page streams. The PDF remains fully auditable.
    _ = pdf_path


def write_pdf(path: Path, page_streams: list[str]) -> None:
    objects: list[bytes] = []
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    kids = " ".join(f"{4 + i * 2} 0 R" for i in range(len(page_streams)))
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(page_streams)} >>".encode("ascii"))
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")

    for i, stream in enumerate(page_streams):
        page_obj_num = 4 + i * 2
        stream_obj_num = page_obj_num + 1
        page = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {A4_W} {A4_H}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {stream_obj_num} 0 R >>"
        )
        data = stream.encode("cp1252", errors="replace")
        stream_obj = b"<< /Length " + str(len(data)).encode("ascii") + b" >>\nstream\n" + data + b"\nendstream"
        objects.append(page.encode("ascii"))
        objects.append(stream_obj)

    # Correct references: font bold object is 4, so page objects start at 5.
    objects = objects[:4]
    kids = " ".join(f"{5 + i * 2} 0 R" for i in range(len(page_streams)))
    objects[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_streams)} >>".encode("ascii")
    for i, stream in enumerate(page_streams):
        page_obj_num = 5 + i * 2
        stream_obj_num = page_obj_num + 1
        page = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {A4_W} {A4_H}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {stream_obj_num} 0 R >>"
        )
        data = stream.encode("cp1252", errors="replace")
        stream_obj = b"<< /Length " + str(len(data)).encode("ascii") + b" >>\nstream\n" + data + b"\nendstream"
        objects.append(page.encode("ascii"))
        objects.append(stream_obj)

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for num, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{num} 0 obj\n".encode("ascii"))
        out.extend(obj)
        out.extend(b"\nendobj\n")
    xref = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        out.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii")
    )
    path.write_bytes(out)


def build_report(pdf: PDF, filas: list[Fila], metadata: dict) -> None:
    p = metadata["parametros"]
    base = int(p["anio_base"])
    hasta = int(p["anio_hasta"])
    inicial = int(p["poblacion_base"])
    final = filas[-1]
    aumento = final.poblacion_final - inicial
    aumento_pct = aumento / inicial * 100
    migracion = int(p["migracion_neta_anual"])

    pdf.text(MARGIN, pdf.y, f"Proyección agregada de población argentina, {base}-{hasta}", size=17, bold=True)
    pdf.y -= 28
    pdf.text(MARGIN, pdf.y, "Informe de investigación con estructura APA", size=12)
    pdf.y -= 20
    pdf.text(MARGIN, pdf.y, "Autor: Equipo de investigación demográfica", size=10)
    pdf.y -= 14
    pdf.text(MARGIN, pdf.y, "Afiliación institucional: No especificada", size=10)
    pdf.y -= 14
    pdf.text(MARGIN, pdf.y, f"Fecha: {date.today().isoformat()}", size=10)
    pdf.y -= 24

    pdf.heading("Resumen")
    pdf.paragraph(
        f"El presente informe desarrolla una proyección agregada de la población de Argentina entre {base} y {hasta}. "
        "Se utiliza como población base el Censo Nacional de Población, Hogares y Viviendas 2022 y se mantienen constantes "
        "la tasa bruta de natalidad y la tasa bruta de mortalidad correspondientes a 2010. "
        f"El escenario incorpora una hipótesis parametrizable de migración neta anual, fijada aquí en {fmt(migracion)} personas. "
        f"Bajo estos supuestos, la población total proyectada alcanza {fmt(final.poblacion_final)} personas en {hasta}. "
        "El resultado debe interpretarse como un escenario demográfico mecánico y reproducible, no como una proyección oficial por cohortes.",
    )
    pdf.paragraph("Palabras clave: proyección de población, natalidad, mortalidad, migración, Argentina", size=9, leading=12)

    pdf.heading("Introducción")
    pdf.paragraph(
        "Las proyecciones de población permiten evaluar trayectorias demográficas bajo supuestos explícitos sobre nacimientos, "
        "defunciones y migración neta. Este ejercicio utiliza un enfoque agregado para transparentar el efecto de tasas brutas "
        "constantes sobre una población base censal."
    )

    pdf.heading("Método")
    pdf.paragraph(
        "Se implementó una proyección demográfica agregada y determinística. El modelo no corresponde a una proyección "
        "cohort-component completa por edad y sexo, sino a un ejercicio de crecimiento natural con migración neta anual parametrizable."
    )
    pdf.paragraph(
        f"La población base corresponde al total nacional del Censo 2022: {fmt(inicial)} habitantes. "
        f"La tasa bruta de natalidad usada fue {p['tasa_natalidad_2010_por_mil']} nacidos vivos por cada 1.000 habitantes. "
        f"La tasa bruta de mortalidad usada fue {p['tasa_mortalidad_2010_por_mil']} defunciones por cada 1.000 habitantes. "
        f"La migración neta anual del escenario fue {fmt(migracion)} personas."
    )
    pdf.paragraph(
        "Fórmulas: nacimientos = población inicial por tasa de natalidad por mil dividido 1.000; defunciones = población inicial "
        "por tasa de mortalidad por mil dividido 1.000; población final = población inicial + nacimientos - defunciones + migración neta."
    )

    pdf.heading("Resultados")
    pdf.paragraph(
        f"La población proyectada pasa de {fmt(inicial)} habitantes en {base} a {fmt(final.poblacion_final)} en {hasta}. "
        f"Esto implica un aumento absoluto de {fmt(aumento)} personas, equivalente a {aumento_pct:.1f}% respecto de la población base. "
        f"En el último año proyectado se estiman {fmt(final.nacimientos)} nacimientos y {fmt(final.defunciones)} defunciones, "
        f"con un crecimiento natural de {fmt(final.crecimiento_natural)} personas."
    )
    draw_table(pdf, filas)

    pdf.new_page()
    years_total = [base] + [row.anio for row in filas]
    pop_total = [inicial] + [row.poblacion_final for row in filas]
    years = [row.anio for row in filas]
    draw_chart(
        pdf,
        "Figura 1. Población total proyectada de Argentina",
        "Escenario con tasas brutas de 2010 constantes.",
        years_total,
        [("Población", [value / 1_000_000 for value in pop_total], (0.184, 0.333, 0.592))],
        "Millones de personas",
        "millones",
        "Eje Y en millones de personas; escala focalizada para mostrar variación temporal.",
    )
    pdf.paragraph("Nota. El eje vertical está expresado en millones de personas y usa una escala focalizada para facilitar la comparación temporal.", size=8, leading=10)
    draw_chart(
        pdf,
        "Figura 2. Nacimientos y defunciones proyectadas",
        "Componentes naturales del crecimiento poblacional.",
        years,
        [("Nacimientos", [r.nacimientos / 1000 for r in filas], (0.184, 0.333, 0.592)), ("Defunciones", [r.defunciones / 1000 for r in filas], (0.753, 0.0, 0.0))],
        "Miles de personas por año",
        "mil",
        "Eje Y en miles de personas por año. La distancia vertical es crecimiento natural.",
    )
    pdf.paragraph("Nota. El eje vertical está expresado en miles de personas por año; la distancia entre ambas curvas representa el crecimiento natural.", size=8, leading=10)
    draw_component_chart(pdf, filas)
    pdf.paragraph("Nota. Las barras muestran los componentes del cambio anual y la línea muestra el cambio total; la migración neta corresponde al parámetro fijado por el usuario.", size=8, leading=10)

    pdf.heading("Discusión")
    pdf.paragraph(
        f"El escenario reproduce una dinámica de crecimiento natural positivo derivada de la diferencia entre una tasa bruta de natalidad de "
        f"{p['tasa_natalidad_2010_por_mil']} por mil y una tasa bruta de mortalidad de {p['tasa_mortalidad_2010_por_mil']} por mil. "
        "Dado que ambas tasas permanecen constantes, el crecimiento absoluto anual aumenta a medida que crece la población expuesta."
    )
    pdf.paragraph(
        "Este resultado no debe leerse como una predicción oficial. El uso de tasas brutas constantes ignora cambios previsibles en la "
        "estructura por edad, fecundidad, mortalidad y migración."
    )

    pdf.heading("Limitaciones")
    for item in [
        "No se proyectan cohortes por edad ni sexo.",
        "No se aplican tasas específicas de fecundidad por edad de la madre.",
        "No se aplican probabilidades de supervivencia por edad y sexo.",
        "La migración se modela como saldo neto anual constante, sin estructura demográfica.",
        "Las tasas de 2010 se mantienen constantes durante todo el horizonte.",
    ]:
        pdf.paragraph(f"- {item}", size=9, leading=11)

    pdf.heading("Referencias")
    refs = [
        "Instituto Nacional de Estadística y Censos. (2023). Censo Nacional de Población, Hogares y Viviendas 2022: Resultados definitivos. INDEC. https://censo.gob.ar/index.php/datos_definitivos_total_pais/",
        "Ministerio de Salud de la Nación, Dirección de Estadísticas e Información en Salud. (2011). Estadísticas vitales: Información básica 2010 (Serie 5, No. 54). Ministerio de Salud de la Nación.",
        "Ministerio de Salud de la Nación, Dirección de Estadísticas e Información en Salud. (s. f.). Serie histórica de defunciones ocurridas en Argentina por jurisdicción [Conjunto de datos]. Portal de Datos Abiertos Salud. https://datos.salud.gob.ar/",
        "Ministerio de Salud de la Nación, Dirección de Estadísticas e Información en Salud. (s. f.). Tasa de natalidad 2000-2024 [Conjunto de datos]. Portal de Datos Abiertos Salud. https://datos.salud.gob.ar/",
    ]
    for ref in refs:
        pdf.paragraph(ref, size=8, leading=10, width_chars=110)


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Genera PDF final del informe de proyeccion poblacional.")
    p.add_argument("--csv", type=Path, default=Path("outputs/proyeccion_argentina_2022_2050_mig_0.csv"))
    p.add_argument("--metadata", type=Path, default=Path("outputs/metadata_argentina_2022_2050_mig_0.json"))
    p.add_argument("--output", type=Path, default=Path("informe/informe_proyeccion_poblacion_argentina_2022_2050_apa.pdf"))
    return p


def main() -> int:
    args = parser().parse_args()
    filas = leer_filas(args.csv)
    metadata = json.loads(args.metadata.read_text(encoding="utf-8"))
    pdf = PDF()
    build_report(pdf, filas, metadata)
    pdf.save(args.output)
    add_page_numbers(args.output)
    print(f"PDF generado: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
