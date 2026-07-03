# Proyección agregada de población argentina, 2022-2050

Autor: Equipo de investigación demográfica  
Afiliación institucional: No especificada  
Fecha: 2026-07-03

## Resumen

El presente informe desarrolla una proyección agregada de la población de Argentina entre 2022 y 2050. Se utiliza como población base el Censo Nacional de Población, Hogares y Viviendas 2022 y se mantienen constantes la tasa bruta de natalidad y la tasa bruta de mortalidad correspondientes a 2010. El escenario incorpora una hipótesis parametrizable de migración neta anual, fijada aquí en 0 personas. Bajo estos supuestos, la población total proyectada alcanza 61.996.363 personas en 2050. El resultado debe interpretarse como un escenario demográfico mecánico y reproducible, no como una proyección oficial por cohortes.

Palabras clave: proyección de población, natalidad, mortalidad, migración, Argentina

## Introducción

Las proyecciones de población permiten evaluar trayectorias demográficas bajo supuestos explícitos sobre nacimientos, defunciones y migración neta. Este ejercicio utiliza un enfoque agregado para transparentar el efecto de tasas brutas constantes sobre una población base censal. La pregunta de investigación es: ¿cuál sería la población total de Argentina hasta 2050 si se mantuvieran constantes las tasas brutas de natalidad y mortalidad de 2010, partiendo de la población censal de 2022 y bajo una hipótesis explícita de migración neta?

## Método

### Diseño

Se implementó una proyección demográfica agregada y determinística. El modelo no corresponde a una proyección cohort-component completa por edad y sexo, sino a un ejercicio de crecimiento natural con migración neta anual parametrizable.

### Datos

La población base corresponde al total nacional del Censo 2022: 45.892.285 habitantes. La tasa bruta de natalidad usada fue 18.7 nacidos vivos por cada 1.000 habitantes. La tasa bruta de mortalidad usada fue 7.9 defunciones por cada 1.000 habitantes. La migración neta anual del escenario fue 0 personas.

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

La población proyectada pasa de 45.892.285 habitantes en 2022 a 61.996.363 en 2050. Esto implica un aumento absoluto de 16.104.078 personas, equivalente a 35.1% respecto de la población base. En el último año proyectado se estiman 1.146.945 nacimientos y 484.538 defunciones, con un crecimiento natural de 662.407 personas.

**Tabla 1**

*Proyección de población argentina en años seleccionados*

| Año | Población inicial | Nacimientos | Defunciones | Migración neta | Población final |
|---:|---:|---:|---:|---:|---:|
| 2023 | 45.892.285 | 858.186 | 362.549 | 0 | 46.387.922 |
| 2025 | 46.888.911 | 876.823 | 370.422 | 0 | 47.395.311 |
| 2030 | 49.476.198 | 925.205 | 390.862 | 0 | 50.010.540 |
| 2035 | 52.206.248 | 976.257 | 412.429 | 0 | 52.770.075 |
| 2040 | 55.086.940 | 1.030.126 | 435.187 | 0 | 55.681.879 |
| 2045 | 58.126.586 | 1.086.967 | 459.200 | 0 | 58.754.353 |
| 2050 | 61.333.956 | 1.146.945 | 484.538 | 0 | 61.996.363 |

Nota. Los valores están redondeados al entero más cercano. El cálculo iterativo usa valores no redondeados.

**Figura 1**  
*Población total proyectada de Argentina.*

![Figura 1](figura_1_poblacion_total.svg)

Nota. El eje vertical está expresado en millones de personas y usa una escala focalizada para facilitar la comparación temporal.

**Figura 2**  
*Nacimientos y defunciones proyectadas.*

![Figura 2](figura_2_nacimientos_defunciones.svg)

Nota. El eje vertical está expresado en miles de personas por año; la distancia entre ambas curvas representa el crecimiento natural.

**Figura 3**  
*Cambio anual de población por componente.*

![Figura 3](figura_3_componentes.svg)

Nota. Las barras muestran los componentes del cambio anual y la línea muestra el cambio total; la migración neta corresponde al parámetro fijado por el usuario.

## Discusión

El escenario reproduce una dinámica de crecimiento natural positivo derivada de la diferencia entre una tasa bruta de natalidad de 18.7 por mil y una tasa bruta de mortalidad de 7.9 por mil. Dado que ambas tasas permanecen constantes, el crecimiento absoluto anual aumenta a medida que crece la población expuesta.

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
python proyeccion.py --hasta 2050 --migracion-neta-anual 0
python generar_informe.py
```

## Referencias

Instituto Nacional de Estadística y Censos. (2023). *Censo Nacional de Población, Hogares y Viviendas 2022: Resultados definitivos*. INDEC. https://censo.gob.ar/index.php/datos_definitivos_total_pais/

Ministerio de Salud de la Nación, Dirección de Estadísticas e Información en Salud. (2011). *Estadísticas vitales: Información básica 2010* (Serie 5, No. 54). Ministerio de Salud de la Nación.

Ministerio de Salud de la Nación, Dirección de Estadísticas e Información en Salud. (s. f.). *Serie histórica de defunciones ocurridas en Argentina por jurisdicción* [Conjunto de datos]. Portal de Datos Abiertos Salud. https://datos.salud.gob.ar/

Ministerio de Salud de la Nación, Dirección de Estadísticas e Información en Salud. (s. f.). *Tasa de natalidad 2000-2024* [Conjunto de datos]. Portal de Datos Abiertos Salud. https://datos.salud.gob.ar/
