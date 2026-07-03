#!/usr/bin/env python3
"""Genera figuras SVG e informe tipo APA desde la proyeccion.

El script usa solo biblioteca estandar para preservar reproducibilidad.
"""

from __future__ import annotations

import argparse
import csv
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Sequence


@dataclass(frozen=True)
class Fila:
    anio: int
    poblacion_inicial: int
    nacimientos: int
    defunciones: int
    crecimiento_natural: int
    migracion_neta: int
    poblacion_final: int


AZUL = "#2f5597"
ROJO = "#c00000"
VERDE = "#548235"
GRIS = "#666666"
GRIS_CLARO = "#d9d9d9"
NEGRO = "#222222"
FONDO = "#ffffff"
TEXTO_SUAVE = "#5f6368"
GRILLA = "#e6e8eb"
BORDE = "#b8c2cc"


def leer_filas(ruta: Path) -> list[Fila]:
    with ruta.open(newline="", encoding="utf-8") as archivo:
        reader = csv.DictReader(archivo)
        return [
            Fila(
                anio=int(fila["anio"]),
                poblacion_inicial=int(fila["poblacion_inicial"]),
                nacimientos=int(fila["nacimientos"]),
                defunciones=int(fila["defunciones"]),
                crecimiento_natural=int(fila["crecimiento_natural"]),
                migracion_neta=int(fila["migracion_neta"]),
                poblacion_final=int(fila["poblacion_final"]),
            )
            for fila in reader
        ]


def fmt(valor: int | float) -> str:
    return f"{round(valor):,}".replace(",", ".")


def fmt_decimal(valor: int | float, decimales: int = 1) -> str:
    if abs(valor - round(valor)) < 1e-9:
        return f"{round(valor):,}".replace(",", ".")
    return f"{valor:.{decimales}f}".replace(".", ",")


def esc(texto: str) -> str:
    return texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def escala(valor: float, minimo: float, maximo: float, inicio: float, fin: float) -> float:
    if maximo == minimo:
        return (inicio + fin) / 2
    return inicio + (valor - minimo) * (fin - inicio) / (maximo - minimo)


def nice_step(rango: float, ticks: int = 5) -> float:
    bruto = rango / max(1, ticks)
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


def nice_domain(valores: Sequence[float], incluir_cero: bool = False) -> tuple[float, float, list[float]]:
    minimo = min(valores)
    maximo = max(valores)
    if incluir_cero:
        minimo = min(0, minimo)
        maximo = max(0, maximo)
    rango = max(1e-9, maximo - minimo)
    paso = nice_step(rango)
    ymin = paso * int(minimo / paso)
    if ymin > minimo:
        ymin -= paso
    ymax = paso * int(maximo / paso)
    if ymax < maximo:
        ymax += paso
    ticks = []
    valor = ymin
    while valor <= ymax + paso / 2:
        ticks.append(round(valor, 10))
        valor += paso
    return ymin, ymax, ticks


def ticks_anios(anios: Sequence[int]) -> list[int]:
    minimo, maximo = min(anios), max(anios)
    ticks = [minimo]
    ticks.extend(anio for anio in range(((minimo // 5) + 1) * 5, maximo + 1, 5))
    if maximo not in ticks:
        ticks.append(maximo)
    return sorted(set(ticks))


def polyline(
    anios: Sequence[int],
    valores: Sequence[float],
    x0: int,
    x1: int,
    y0: int,
    y1: int,
    ymin: float,
    ymax: float,
) -> str:
    puntos = []
    for anio, valor in zip(anios, valores):
        x = escala(anio, min(anios), max(anios), x0, x1)
        y = escala(valor, ymin, ymax, y1, y0)
        puntos.append(f"{x:.1f},{y:.1f}")
    return " ".join(puntos)


def encabezado_svg(ancho: int, alto: int, titulo: str, subtitulo: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{ancho}" height="{alto}" viewBox="0 0 {ancho} {alto}" role="img" aria-label="{esc(titulo)}">',
        f'<rect width="100%" height="100%" fill="{FONDO}" />',
        '<style><![CDATA[text { font-family: Arial, Helvetica, sans-serif; } .title { font-size: 30px; font-weight: 700; fill: #222222; } .subtitle { font-size: 18px; fill: #5f6368; } .axis { font-size: 15px; fill: #5f6368; } .note { font-size: 15px; fill: #5f6368; } .direct { font-size: 17px; font-weight: 700; }]]></style>',
        f'<text x="86" y="48" class="title">{esc(titulo)}</text>',
        f'<text x="86" y="78" class="subtitle">{esc(subtitulo)}</text>',
    ]


def dibujar_ejes(
    partes: list[str],
    *,
    anios: Sequence[int],
    ymin: float,
    ymax: float,
    ticks_y: Sequence[float],
    x0: int,
    x1: int,
    y0: int,
    y1: int,
    etiqueta_y: str,
    nota: str,
) -> None:
    for valor in ticks_y:
        y = escala(valor, ymin, ymax, y1, y0)
        partes.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRILLA}" stroke-width="1" />')
        partes.append(f'<text x="{x0 - 14}" y="{y + 5:.1f}" text-anchor="end" class="axis">{fmt_decimal(valor)}</text>')

    partes.append(f'<line x1="{x0}" y1="{y1}" x2="{x1}" y2="{y1}" stroke="{BORDE}" stroke-width="1.5" />')
    partes.append(f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y1}" stroke="{BORDE}" stroke-width="1.5" />')

    for anio in ticks_anios(anios):
        x = escala(anio, min(anios), max(anios), x0, x1)
        partes.append(f'<line x1="{x:.1f}" y1="{y1}" x2="{x:.1f}" y2="{y1 + 6}" stroke="{BORDE}" stroke-width="1" />')
        partes.append(f'<text x="{x:.1f}" y="{y1 + 28}" text-anchor="middle" class="axis">{anio}</text>')

    partes.append(f'<text x="{(x0 + x1) / 2}" y="690" text-anchor="middle" class="axis">Año</text>')
    partes.append(f'<text x="28" y="{(y0 + y1) / 2}" text-anchor="middle" class="axis" transform="rotate(-90 28 {(y0 + y1) / 2})">{esc(etiqueta_y)}</text>')
    partes.append(f'<text x="{x0}" y="724" class="note">{esc(nota)}</text>')


def guardar_grafico_lineas(
    ruta: Path,
    titulo: str,
    subtitulo: str,
    anios: Sequence[int],
    series: Sequence[tuple[str, Sequence[float], str]],
    etiqueta_y: str,
    unidad: str,
    nota_eje: str,
    incluir_cero: bool = False,
) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ancho, alto = 1200, 760
    x0, x1 = 112, 1080
    y0, y1 = 116, 610
    valores = [valor for _, serie, _ in series for valor in serie]
    ymin, ymax, ticks_y = nice_domain(valores, incluir_cero=incluir_cero)

    partes = encabezado_svg(ancho, alto, titulo, subtitulo)
    dibujar_ejes(partes, anios=anios, ymin=ymin, ymax=ymax, ticks_y=ticks_y, x0=x0, x1=x1, y0=y0, y1=y1, etiqueta_y=etiqueta_y, nota=nota_eje)

    if len(series) == 2:
        area_superior = list(series[0][1])
        area_inferior = list(series[1][1])
        puntos_superiores = []
        puntos_inferiores = []
        for anio, valor in zip(anios, area_superior):
            puntos_superiores.append(f'{escala(anio, min(anios), max(anios), x0, x1):.1f},{escala(valor, ymin, ymax, y1, y0):.1f}')
        for anio, valor in reversed(list(zip(anios, area_inferior))):
            puntos_inferiores.append(f'{escala(anio, min(anios), max(anios), x0, x1):.1f},{escala(valor, ymin, ymax, y1, y0):.1f}')
        partes.append(f'<polygon points="{" ".join(puntos_superiores + puntos_inferiores)}" fill="{VERDE}" opacity="0.10" />')

    for indice, (nombre, serie, color) in enumerate(series):
        puntos = polyline(anios, serie, x0, x1, y0, y1, ymin, ymax)
        partes.append(f'<polyline points="{puntos}" fill="none" stroke="{color}" stroke-width="4.5" stroke-linejoin="round" stroke-linecap="round" />')
        for anio_marca in ticks_anios(anios):
            if anio_marca in anios:
                idx = list(anios).index(anio_marca)
                x_marca = escala(anio_marca, min(anios), max(anios), x0, x1)
                y_marca = escala(serie[idx], ymin, ymax, y1, y0)
                partes.append(f'<circle cx="{x_marca:.1f}" cy="{y_marca:.1f}" r="4.5" fill="{FONDO}" stroke="{color}" stroke-width="2.5" />')
        x_final = escala(anios[-1], min(anios), max(anios), x0, x1)
        y_final = escala(serie[-1], ymin, ymax, y1, y0)
        etiqueta_x = min(x_final + 14, x1 - 215)
        etiqueta_y = y_final - 11 + indice * 22
        partes.append(f'<circle cx="{x_final:.1f}" cy="{y_final:.1f}" r="6" fill="{color}" />')
        partes.append(f'<rect x="{etiqueta_x - 6:.1f}" y="{etiqueta_y - 18:.1f}" width="210" height="26" rx="7" fill="{FONDO}" stroke="{color}" stroke-width="1" opacity="0.96" />')
        partes.append(f'<text x="{etiqueta_x:.1f}" y="{etiqueta_y:.1f}" class="direct" fill="{color}">{esc(nombre)}: {fmt_decimal(serie[-1])} {esc(unidad)}</text>')

    partes.append("</svg>")
    ruta.write_text("\n".join(partes) + "\n", encoding="utf-8")


def guardar_grafico_barras_componentes(ruta: Path, filas: list[Fila]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ancho, alto = 1200, 760
    x0, x1 = 112, 1080
    y0, y1 = 116, 610
    anios = [fila.anio for fila in filas]
    natural = [fila.crecimiento_natural / 1000 for fila in filas]
    migracion = [fila.migracion_neta / 1000 for fila in filas]
    total = [(fila.crecimiento_natural + fila.migracion_neta) / 1000 for fila in filas]
    valores = natural + migracion + total
    ymin, ymax, ticks_y = nice_domain(valores, incluir_cero=True)
    cero_y = escala(0, ymin, ymax, y1, y0)
    ancho_barra = (x1 - x0) / len(anios) * 0.54

    partes = encabezado_svg(ancho, alto, "Cambio anual de población", "Descomposición en crecimiento natural y migración neta")
    dibujar_ejes(
        partes,
        anios=anios,
        ymin=ymin,
        ymax=ymax,
        ticks_y=ticks_y,
        x0=x0,
        x1=x1,
        y0=y0,
        y1=y1,
        etiqueta_y="Miles de personas por año",
        nota="Barras: componentes del cambio anual. Línea: cambio total anual.",
    )
    partes.append(f'<line x1="{x0}" y1="{cero_y:.1f}" x2="{x1}" y2="{cero_y:.1f}" stroke="{BORDE}" stroke-width="1.5" />')

    for anio, nat, mig, tot in zip(anios, natural, migracion, total):
        x = escala(anio, min(anios), max(anios), x0, x1)
        y_nat = escala(nat, ymin, ymax, y1, y0)
        partes.append(f'<rect x="{x - ancho_barra / 2:.1f}" y="{min(y_nat, cero_y):.1f}" width="{ancho_barra:.1f}" height="{abs(cero_y - y_nat):.1f}" fill="{VERDE}" opacity="0.78" />')
        if mig != 0:
            y_mig = escala(nat + mig, ymin, ymax, y1, y0)
            partes.append(f'<rect x="{x - ancho_barra / 2:.1f}" y="{min(y_mig, y_nat):.1f}" width="{ancho_barra:.1f}" height="{abs(y_nat - y_mig):.1f}" fill="{GRIS}" opacity="0.78" />')

    puntos_total = polyline(anios, total, x0, x1, y0, y1, ymin, ymax)
    partes.append(f'<polyline points="{puntos_total}" fill="none" stroke="{AZUL}" stroke-width="4.5" stroke-linejoin="round" stroke-linecap="round" />')
    for anio_marca in ticks_anios(anios):
        if anio_marca in anios:
            idx = anios.index(anio_marca)
            x_marca = escala(anio_marca, min(anios), max(anios), x0, x1)
            y_marca = escala(total[idx], ymin, ymax, y1, y0)
            partes.append(f'<circle cx="{x_marca:.1f}" cy="{y_marca:.1f}" r="4.5" fill="{FONDO}" stroke="{AZUL}" stroke-width="2.5" />')
    x_final = escala(anios[-1], min(anios), max(anios), x0, x1)
    y_final = escala(total[-1], ymin, ymax, y1, y0)
    partes.append(f'<rect x="{x_final - 224:.1f}" y="{y_final - 33:.1f}" width="220" height="26" rx="7" fill="{FONDO}" stroke="{AZUL}" stroke-width="1" opacity="0.96" />')
    partes.append(f'<text x="{x_final - 214:.1f}" y="{y_final - 15:.1f}" class="direct" fill="{AZUL}">Cambio total: {fmt_decimal(total[-1])} mil</text>')
    partes.append(f'<rect x="{x0}" y="650" width="20" height="13" fill="{VERDE}" opacity="0.78" /><text x="{x0 + 30}" y="663" font-size="18" fill="{NEGRO}">Crecimiento natural</text>')
    partes.append(f'<rect x="{x0 + 265}" y="650" width="20" height="13" fill="{GRIS}" opacity="0.78" /><text x="{x0 + 295}" y="663" font-size="18" fill="{NEGRO}">Migración neta</text>')
    partes.append(f'<line x1="{x0 + 485}" y1="656" x2="{x0 + 530}" y2="656" stroke="{AZUL}" stroke-width="4" /><text x="{x0 + 540}" y="663" font-size="18" fill="{NEGRO}">Cambio total</text>')
    partes.append("</svg>")
    ruta.write_text("\n".join(partes) + "\n", encoding="utf-8")


def generar_figuras(filas: list[Fila], output_dir: Path) -> dict[str, Path]:
    anios_total = [filas[0].anio - 1] + [fila.anio for fila in filas]
    poblacion = [filas[0].poblacion_inicial] + [fila.poblacion_final for fila in filas]
    anios = [fila.anio for fila in filas]

    rutas = {
        "poblacion": output_dir / "figura_1_poblacion_total.svg",
        "nac_def": output_dir / "figura_2_nacimientos_defunciones.svg",
        "componentes": output_dir / "figura_3_componentes.svg",
    }
    guardar_grafico_lineas(
        rutas["poblacion"],
        "Población total proyectada de Argentina",
        "Escenario con tasas brutas de 2010 constantes",
        anios_total,
        [("Población", [valor / 1_000_000 for valor in poblacion], AZUL)],
        "Millones de personas",
        "millones",
        "Eje Y expresado en millones de personas; escala focalizada para mostrar variación temporal.",
    )
    guardar_grafico_lineas(
        rutas["nac_def"],
        "Nacimientos y defunciones proyectadas",
        "Componentes naturales del crecimiento poblacional",
        anios,
        [("Nacimientos", [f.nacimientos / 1000 for f in filas], AZUL), ("Defunciones", [f.defunciones / 1000 for f in filas], ROJO)],
        "Miles de personas por año",
        "mil",
        "Eje Y expresado en miles de personas por año. La distancia vertical es crecimiento natural.",
    )
    guardar_grafico_barras_componentes(rutas["componentes"], filas)
    return rutas


def tabla_apa(filas: list[Fila]) -> str:
    seleccion = [filas[0]] + [fila for fila in filas if fila.anio % 5 == 0]
    lineas = [
        "**Tabla 1**",
        "",
        "*Proyección de población argentina en años seleccionados*",
        "",
        "| Año | Población inicial | Nacimientos | Defunciones | Migración neta | Población final |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for fila in seleccion:
        lineas.append(
            f"| {fila.anio} | {fmt(fila.poblacion_inicial)} | {fmt(fila.nacimientos)} | {fmt(fila.defunciones)} | {fmt(fila.migracion_neta)} | {fmt(fila.poblacion_final)} |"
        )
    lineas.append("")
    lineas.append("Nota. Los valores están redondeados al entero más cercano. El cálculo iterativo usa valores no redondeados.")
    return "\n".join(lineas)


def rel(ruta: Path, desde: Path) -> str:
    return ruta.name if ruta.parent.resolve() == desde.resolve() else ruta.as_posix()


def generar_informe(ruta: Path, filas: list[Fila], metadata: dict, figuras: dict[str, Path]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    p = metadata["parametros"]
    base = p["anio_base"]
    hasta = p["anio_hasta"]
    inicial = int(p["poblacion_base"])
    final = filas[-1]
    aumento = final.poblacion_final - inicial
    aumento_pct = aumento / inicial * 100
    migracion = int(p["migracion_neta_anual"])
    dir_informe = ruta.parent

    contenido = f"""# Proyección agregada de población argentina, {base}-{hasta}

Autor: Equipo de investigación demográfica  
Afiliación institucional: No especificada  
Fecha: {date.today().isoformat()}

## Resumen

El presente informe desarrolla una proyección agregada de la población de Argentina entre {base} y {hasta}. Se utiliza como población base el Censo Nacional de Población, Hogares y Viviendas 2022 y se mantienen constantes la tasa bruta de natalidad y la tasa bruta de mortalidad correspondientes a 2010. El escenario incorpora una hipótesis parametrizable de migración neta anual, fijada aquí en {fmt(migracion)} personas. Bajo estos supuestos, la población total proyectada alcanza {fmt(final.poblacion_final)} personas en {hasta}. El resultado debe interpretarse como un escenario demográfico mecánico y reproducible, no como una proyección oficial por cohortes.

Palabras clave: proyección de población, natalidad, mortalidad, migración, Argentina

## Introducción

Las proyecciones de población permiten evaluar trayectorias demográficas bajo supuestos explícitos sobre nacimientos, defunciones y migración neta. Este ejercicio utiliza un enfoque agregado para transparentar el efecto de tasas brutas constantes sobre una población base censal. La pregunta de investigación es: ¿cuál sería la población total de Argentina hasta {hasta} si se mantuvieran constantes las tasas brutas de natalidad y mortalidad de 2010, partiendo de la población censal de 2022 y bajo una hipótesis explícita de migración neta?

## Método

### Diseño

Se implementó una proyección demográfica agregada y determinística. El modelo no corresponde a una proyección cohort-component completa por edad y sexo, sino a un ejercicio de crecimiento natural con migración neta anual parametrizable.

### Datos

La población base corresponde al total nacional del Censo 2022: {fmt(inicial)} habitantes. La tasa bruta de natalidad usada fue {p['tasa_natalidad_2010_por_mil']} nacidos vivos por cada 1.000 habitantes. La tasa bruta de mortalidad usada fue {p['tasa_mortalidad_2010_por_mil']} defunciones por cada 1.000 habitantes. La migración neta anual del escenario fue {fmt(migracion)} personas.

### Procedimiento analítico

Para cada año proyectado se aplicaron las siguientes ecuaciones:

```text
nacimientos_t = población_inicial_t × tasa_natalidad_por_mil / 1.000

defunciones_t = población_inicial_t × tasa_mortalidad_por_mil / 1.000

crecimiento_natural_t = nacimientos_t - defunciones_t

población_final_t = población_inicial_t + crecimiento_natural_t + migración_neta_t
```

La población final de cada año se utilizó como población inicial del año siguiente. El cálculo iterativo se realizó sin redondear valores intermedios; las tablas y figuras presentan personas redondeadas al entero más cercano.

## Resultados

La población proyectada pasa de {fmt(inicial)} habitantes en {base} a {fmt(final.poblacion_final)} en {hasta}. Esto implica un aumento absoluto de {fmt(aumento)} personas, equivalente a {aumento_pct:.1f}% respecto de la población base. En el último año proyectado se estiman {fmt(final.nacimientos)} nacimientos y {fmt(final.defunciones)} defunciones, con un crecimiento natural de {fmt(final.crecimiento_natural)} personas.

{tabla_apa(filas)}

**Figura 1**  
*Población total proyectada de Argentina.*

![Figura 1]({rel(figuras['poblacion'], dir_informe)})

Nota. El eje vertical está expresado en millones de personas y usa una escala focalizada para facilitar la comparación temporal.

**Figura 2**  
*Nacimientos y defunciones proyectadas.*

![Figura 2]({rel(figuras['nac_def'], dir_informe)})

Nota. El eje vertical está expresado en miles de personas por año; la distancia entre ambas curvas representa el crecimiento natural.

**Figura 3**  
*Cambio anual de población por componente.*

![Figura 3]({rel(figuras['componentes'], dir_informe)})

Nota. Las barras muestran los componentes del cambio anual y la línea muestra el cambio total; la migración neta corresponde al parámetro fijado por el usuario.

## Discusión

El escenario reproduce una dinámica de crecimiento natural positivo derivada de la diferencia entre una tasa bruta de natalidad de {p['tasa_natalidad_2010_por_mil']} por mil y una tasa bruta de mortalidad de {p['tasa_mortalidad_2010_por_mil']} por mil. Dado que ambas tasas permanecen constantes, el crecimiento absoluto anual aumenta a medida que crece la población expuesta.

Este resultado no debe leerse como una predicción oficial. El uso de tasas brutas constantes ignora cambios previsibles en la estructura por edad, fecundidad, mortalidad y migración. En particular, una población envejecida tiende a modificar la tasa bruta de mortalidad aun si las condiciones de supervivencia por edad mejoran. Asimismo, la natalidad depende de la población femenina en edades reproductivas, dimensión que no se modela en este ejercicio agregado.

## Limitaciones

- No se proyectan cohortes por edad ni sexo.
- No se aplican tasas específicas de fecundidad por edad de la madre.
- No se aplican probabilidades de supervivencia por edad y sexo.
- La migración se modela como saldo neto anual constante, sin estructura demográfica.
- Las tasas de 2010 se mantienen constantes durante todo el horizonte, lo cual constituye un supuesto fuerte.

## Reproducibilidad

El informe fue generado a partir de `proyeccion.py` y `generar_informe.py`. Los parámetros, fuentes y fórmulas se registran en el archivo de metadata asociado al escenario. Para reproducir el escenario base:

```bash
python proyeccion.py --hasta {hasta} --migracion-neta-anual {migracion}
python generar_informe.py
```

## Referencias

Instituto Nacional de Estadística y Censos. (2023). *Censo Nacional de Población, Hogares y Viviendas 2022: Resultados definitivos*. INDEC. https://censo.gob.ar/index.php/datos_definitivos_total_pais/

Ministerio de Salud de la Nación, Dirección de Estadísticas e Información en Salud. (2011). *Estadísticas vitales: Información básica 2010* (Serie 5, No. 54). Ministerio de Salud de la Nación.

Ministerio de Salud de la Nación, Dirección de Estadísticas e Información en Salud. (s. f.). *Serie histórica de defunciones ocurridas en Argentina por jurisdicción* [Conjunto de datos]. Portal de Datos Abiertos Salud. https://datos.salud.gob.ar/

Ministerio de Salud de la Nación, Dirección de Estadísticas e Información en Salud. (s. f.). *Tasa de natalidad 2000-2024* [Conjunto de datos]. Portal de Datos Abiertos Salud. https://datos.salud.gob.ar/
"""
    ruta.write_text(contenido, encoding="utf-8")


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Genera graficos e informe APA desde salidas de proyeccion.py.")
    p.add_argument("--csv", type=Path, default=Path("outputs/proyeccion_argentina_2022_2050_mig_0.csv"))
    p.add_argument("--metadata", type=Path, default=Path("outputs/metadata_argentina_2022_2050_mig_0.json"))
    p.add_argument("--figuras-dir", type=Path, default=Path("informe"))
    p.add_argument("--informe", type=Path, default=Path("informe/informe_proyeccion_poblacion_argentina_2022_2050_apa.md"))
    return p


def main() -> int:
    args = parser().parse_args()
    filas = leer_filas(args.csv)
    metadata = json.loads(args.metadata.read_text(encoding="utf-8"))
    figuras = generar_figuras(filas, args.figuras_dir)
    generar_informe(args.informe, filas, metadata, figuras)
    print("Archivos generados:")
    for figura in figuras.values():
        print(f"- {figura}")
    print(f"- {args.informe}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
