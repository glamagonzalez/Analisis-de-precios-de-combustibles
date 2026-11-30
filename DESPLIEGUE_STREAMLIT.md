# Dashboard en Streamlit: ejecucion y despliegue gratuito

## Ejecutar en tu computadora
```bash
pip install -r requirements.txt
streamlit run dashboard_ypf.py
```
Se abre en http://localhost:8501. El dashboard lee los CSV de `powerbi/`; si regeneras los datos con
`python generar_datasets_modelos.py`, solo hay que recargar la pagina.

## Publicarlo con enlace publico (Streamlit Community Cloud, gratis)
1. Subi el proyecto a GitHub (repositorio publico o privado). Deben estar en el repositorio:
   `dashboard_ypf.py`, `requirements.txt`, la carpeta `powerbi/` (20 MB), `.streamlit/config.toml` y los tres logos `.png`.
2. Entra a https://share.streamlit.io e inicia sesion con tu cuenta de GitHub.
3. "Create app" > "Deploy a public app from GitHub".
4. Repositorio: `glamagonzalez/Analisis-de-precios-de-combustibles` · Rama: `main` · Archivo principal: `dashboard_ypf.py`.
5. En "Advanced settings" elegi Python 3.11 o 3.12 y presiona "Deploy". En 2-5 minutos obtenes un enlace del tipo
   `https://<nombre>.streamlit.app` para compartir.

## Notas
- La app no necesita scikit-learn ni los modelos `.joblib`: usa solo las tablas ya calculadas.
- Las apps gratuitas se "duermen" tras unos dias sin visitas; se reactivan con un clic.
- Para actualizar: hacer `git push` con los CSV nuevos; la app se redespliega sola.

## Alternativa: Looker Studio (Google)
1. Subi a Google Sheets los CSV que quieras mostrar (`ypf_vs_resto_resumen.csv`, `ypf_vs_resto_region_anio.csv`,
   `precios_reales_mensual.csv`, `variacion_real_producto.csv`, `metricas.csv`, `matriz_confusion.csv`).
   `fact_precios.csv` y `proyeccion_2027.csv` tambien entran (menos de 10 millones de celdas) pero pesan en Sheets.
2. En https://lookerstudio.google.com: Crear > Informe > Agregar datos > Google Sheets.
3. Armar graficos de barras, mapas de calor (tabla con formato condicional) y series de tiempo con los mismos campos.
Looker Studio es mas rapido de armar pero no calcula intervalos de confianza ni permite la logica de filtros del dashboard en Streamlit.
