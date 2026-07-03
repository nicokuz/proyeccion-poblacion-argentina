# Proyeccion de poblacion argentina 2022-2050

Este repositorio contiene una solucion reproducible y auditable para proyectar la poblacion total de Argentina desde una poblacion base censal 2022 usando tasas brutas constantes de natalidad y mortalidad de 2010.

## Alcance metodologico

El modelo implementado es una proyeccion demografica agregada por componentes basicos:

```text
Poblacion final = Poblacion inicial + nacimientos - defunciones + migracion neta
```

No es una proyeccion cohort-component completa por edad y sexo. Por lo tanto, no envejece cohortes, no aplica tasas especificas por edad, no usa fecundidad por edad de la madre y no modela mortalidad diferencial por sexo o grupo etario.

Este alcance es deliberado y responde al ejercicio solicitado: usar la poblacion base censal 2022, mantener tasas brutas de 2010 y permitir parametrizar la migracion neta.

## Fuentes

- INDEC, Censo Nacional de Poblacion, Hogares y Viviendas 2022, resultados definitivos, total pais: `45.892.285` habitantes.
- Ministerio de Salud de la Nacion, Direccion de Estadisticas e Informacion en Salud (DEIS), Tasa de Natalidad 2000-2024. Para Argentina 2010: `18,7` nacidos vivos por cada `1.000` habitantes.
- Ministerio de Salud de la Nacion, DEIS, Estadisticas Vitales - Informacion Basica 2010. Para Argentina 2010: tasa bruta de mortalidad `7,9` defunciones por cada `1.000` habitantes.
- Ministerio de Salud de la Nacion, DEIS, Serie historica de defunciones ocurridas en Argentina por jurisdiccion. Para Argentina 2010: `318.602` defunciones.

URLs de auditoria usadas por el script opcional de validacion:

```text
https://datos.salud.gob.ar/dataset/314e08d7-70a1-4704-aa2f-e86ce03b359d/resource/0f68d5c6-e667-40ca-90fd-4784336e092e/download/tasa-natalidad-deis-2000-2024.csv

https://datos.salud.gob.ar/dataset/76ce7d19-921d-4d17-bb20-73c1fe55f07e/resource/a4d3c1c7-63c3-4ad6-91e7-ffef6198c8c0/download/serie-historica-ocurrida-argentina-jurisdiccion-1914-2023.csv
```

## Parametros por defecto

| Parametro | Valor |
|---|---:|
| Anio base | 2022 |
| Poblacion base | 45.892.285 |
| Anio final | 2050 |
| Tasa bruta de natalidad | 18,7 por mil |
| Tasa bruta de mortalidad | 7,9 por mil |
| Migracion neta anual | 0 |

## Formulas

Para cada anio proyectado `t`:

```text
nacimientos_t = poblacion_inicial_t * tasa_natalidad_por_mil / 1000

defunciones_t = poblacion_inicial_t * tasa_mortalidad_por_mil / 1000

crecimiento_natural_t = nacimientos_t - defunciones_t

poblacion_final_t = poblacion_inicial_t + crecimiento_natural_t + migracion_neta_t
```

La poblacion final de un anio pasa a ser la poblacion inicial del anio siguiente.

## Politica de redondeo

El calculo iterativo usa valores no redondeados para evitar acumulacion artificial de error por redondeo. Las salidas `CSV`, `Markdown` y consola redondean cantidades de personas al entero mas cercano.

## Requisitos

Python 3.10 o superior. No hay dependencias externas.

## Uso

Ejecutar el escenario base, sin migracion neta:

```bash
python proyeccion.py --hasta 2050
```

Ejecutar con migracion neta anual positiva:

```bash
python proyeccion.py --hasta 2050 --migracion-neta-anual 50000
```

Ejecutar con migracion neta anual negativa:

```bash
python proyeccion.py --hasta 2050 --migracion-neta-anual -25000
```

Validar online datos auditables de DEIS antes de calcular:

```bash
python proyeccion.py --hasta 2050 --validar-fuentes-online
```

## Salidas

El script genera tres archivos en `outputs/`:

- `proyeccion_argentina_<parametros>.csv`: datos anuales tabulares.
- `proyeccion_argentina_<parametros>.md`: tabla Markdown lista para incorporar en informes.
- `metadata_argentina_<parametros>.json`: parametros, fuentes, formulas, advertencias metodologicas y resultado final.

Columnas principales:

```text
anio
poblacion_inicial
tasa_natalidad_por_mil
nacimientos
tasa_mortalidad_por_mil
defunciones
crecimiento_natural
migracion_neta
poblacion_final
```

## Reproducibilidad cientifica

Para auditar el resultado:

1. Revisar parametros en `metadata_argentina_*.json`.
2. Verificar formulas en este README y en `proyeccion.py`.
3. Contrastar tasa de natalidad 2010 y defunciones 2010 con `--validar-fuentes-online`.
4. Reejecutar el script con los mismos parametros.
5. Comparar el CSV generado.

## Graficos e informe APA

Una vez generada la proyeccion base, se pueden crear figuras vectoriales SVG y un informe con estructura compatible con lineamientos APA:

```bash
python generar_informe.py
```

El generador lee por defecto:

```text
outputs/proyeccion_argentina_2022_2050_mig_0.csv
outputs/metadata_argentina_2022_2050_mig_0.json
```

Y produce:

- `informe/informe_proyeccion_poblacion_argentina_2022_2050_apa.md`
- `informe/figura_1_poblacion_total.svg`
- `informe/figura_2_nacimientos_defunciones.svg`
- `informe/figura_3_componentes.svg`

Las figuras usadas por el Markdown se guardan en `informe/`, en el mismo directorio que el `.md`, para que las referencias sean solo nombres de archivo, sin rutas relativas ni absolutas.

Para escenarios alternativos, indicar explicitamente los archivos de entrada:

```bash
python generar_informe.py \
  --csv outputs/proyeccion_argentina_2022_2050_mig_50000.csv \
  --metadata outputs/metadata_argentina_2022_2050_mig_50000.json \
  --figuras-dir informe \
  --informe informe/informe_apa_mig_50000.md
```

El informe incluye resumen, introduccion, metodo, resultados, discusion, limitaciones, reproducibilidad y referencias. Las tablas y figuras contienen numeracion, titulos y notas de lectura siguiendo convenciones APA en formato Markdown.

Para generar el PDF final del informe:

```bash
python generar_pdf.py
```

El archivo final se guarda como:

```text
informe/informe_proyeccion_poblacion_argentina_2022_2050_apa.pdf
```

## Limitaciones

- Las tasas brutas constantes no capturan cambios en estructura por edad, envejecimiento, fecundidad especifica, mortalidad especifica ni transiciones epidemiologicas.
- La migracion se modela como saldo neto anual constante, no como flujos por edad, sexo, origen o destino.
- El resultado debe interpretarse como escenario mecanico bajo supuestos fijos, no como proyeccion oficial.
