# Guia para armar el tablero en Power BI Desktop

## 1. Cargar los datos (10-15 min)
1. Inicio > Obtener datos > Texto/CSV, o usar `cargar_datos.pq` con el parametro `RutaProyecto`.
2. Cargar las 22 tablas: `fact_precios`, `predicciones`, `proyeccion_2027`, `cobertura_mensual`, `participacion_banderas` (solo referencia),
   `metricas`, `matriz_confusion`, `importancia_variables`, `bitacora_limpieza` y las cinco de YPF: `ypf_vs_resto_celdas`,
   `ypf_vs_resto_resumen`, `ypf_vs_resto_region_anio`, `ypf_muestra_estaciones_region_mes`, `ypf_clasificacion_region_2026` las cinco de auditoria (`auditoria_*`) y las tres de inflacion (`ipc_mensual`, `precios_reales_mensual`, `variacion_real_producto`).
3. Verificar tipos (fechas, decimales con punto) y que `fecha_mes` sea Fecha.

## 2. Modelo (10 min)
Crear las tablas `dim_fecha`, `dim_producto`, `dim_bandera`, `dim_provincia` y las relaciones indicadas en `medidas_DAX.txt`.
Crear las medidas del mismo archivo (carpeta de medidas: Datos, Regresion, Clasificacion, Proyeccion).

## 3. Paginas sugeridas
| Pagina | Visuales | Mensaje |
|---|---|---|
| 1. Resumen | Tarjetas (registros, estaciones, MAE, Exactitud), linea de precio mediano por producto | Vision general y alcance |
| 2. Calidad de datos | Columnas de `cobertura_mensual` (colorear por `etapa`), tabla `bitacora_limpieza`, `auditoria_cobertura` (surtidores por conjunto) y `auditoria_controles` | Por que 2026 no se usa para entrenar |
| 3. Regresion | Dispersion precio vs precio_predicho (filtro conjunto = Evaluacion 2026), tarjetas MAE/RMSE/R2, tabla `metricas` | El modelo supera a los baselines |
| 4. Clasificacion | Matriz (`matriz_confusion`), tarjetas Exactitud/Precision/Recall/F1, barras de `importancia_variables` | Capacidad de separar Cara/Barata |
| 5. Inflacion y escenarios 2027 | Lineas de `Indice Precio Real` por producto y barras de `variacion_real_producto` (2025 y 2026); proyeccion de `precio_predicho` por mes con segmentador de `escenario` (Bajo/Base/Alto) y la medida `Aviso Escenario` | El precio real cambio; 2027 es un escenario, no dato oficial |
| 6. YPF vs mercado (pagina principal del analisis) | Barras de `dif_pct` con `ic95_inf/ic95_sup` por region, producto y anio (`ypf_vs_resto_resumen`); mapa de calor region x anio (`ypf_vs_resto_region_anio`); linea de `% estaciones YPF en muestra`; tabla de `ypf_clasificacion_region_2026`; cuadro con `Aviso YPF` | YPF informa precios menores en 2025; en 2026 no se distingue de cero |

Segmentadores sincronizados: Producto, Region, Bandera, Provincia, Conjunto. En la pagina 6 evitar mostrar participacion de mercado: la muestra cambia entre meses.

## 4. Publicar
Guardar el `.pbix` en el repositorio (o exportar PDF desde Archivo > Exportar) y actualizar con "Actualizar" si se regeneran los CSV.

## 5. Tema de colores (opcional)
Para usar la paleta azul marino / naranja del diseno de referencia: Vista > Temas > Examinar temas > `tema_ypf.json`.
Colores: fondo `#051E41`, tarjetas `#0B2A55`, borde `#1F5AA6`, YPF `#2F8BFF`, Resto del mercado `#F5922F`, control OK `#2FBF7F`.
Usar el naranja siempre para "Resto del mercado" y el azul para "YPF", igual que en el dashboard de Streamlit.
