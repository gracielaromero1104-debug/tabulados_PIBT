# PIB Trimestral de México · tablero editorial

Tablero del Producto Interno Bruto trimestral de México, construido **únicamente con los tabulados del INEGI** incluidos en `tabulados_PIBT.zip`. El diseño está inspirado en la prensa financiera: papel cálido, tipografía con serifas, reglas finas y el dato como protagonista. No tiene relación ni afiliación con el Financial Times.

El proyecto incluye una **app de Streamlit** (`app.py`) y conserva la **versión HTML original** (`index.html`).

## Versión Streamlit (recomendada)

Desde la carpeta del proyecto:

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

Abre la URL que muestra Streamlit, normalmente `http://localhost:8501`.

La app incluye:

- Cabecera editorial, portada con la cifra principal del 3T 2026 y tres cifras clave.
- Serie histórica 1981–2026 del crecimiento anual del PIB real, con bandas de recesión (Plotly).
- Composición del PIB por actividad con barra segmentada y leyenda.
- Contribución de cada actividad al crecimiento del trimestre (Plotly).
- Tabulado de los últimos ocho trimestres.
- Tablas de datos desplegables en cada gráfica y descarga del CSV.
- Diseño responsivo, navegación por anclas y descarga del tabulado completo.

### Requisitos

`requirements.txt`:

- `streamlit>=1.50`
- `pandas>=2.0`
- `plotly>=5.19`

La app no consulta internet ni usa fuentes de datos externas.

### Archivos de la versión Streamlit

- `app.py`: aplicación Streamlit, CSS editorial, componentes HTML y figuras Plotly.
- `requirements.txt`: dependencias.
- `.streamlit/config.toml`: tema base beige y servicio de archivos estáticos para el CSV.
- `static/pib_trimestral.csv`: copia servida para la descarga. La app la regenera desde `data/pib_trimestral.csv` si cambia.

## Versión HTML

También se conserva la versión estática original:

1. Abre `index.html` con doble clic en Chrome, Edge o Firefox.
2. O sirve la carpeta:
   ```bash
   python -m http.server 8000
   ```
   y visita `http://localhost:8000`.

Funciona sin conexión y sin dependencias externas.

## Datos

**Fuente única:** `tabulados_PIBT.zip` (INEGI, Sistema de Cuentas Nacionales de México, Producto Interno Bruto Trimestral, año base 2018). No se usan fuentes externas.

Archivos utilizados del ZIP:

- `PIBT_2.xlsx`: series originales, millones de pesos anualizados a precios de 2018. Contiene los bloques de niveles, variación porcentual anual, estructura porcentual y contribución a la variación nacional.
- `PIBT_3.xlsx`: series originales a precios corrientes (PIB nominal).
- `PIBT_r_3.xlsx`: variación porcentual anual de 1981 a 2026 para la serie histórica larga.

Los archivos originales están conservados en `data/inegi/`.

**Corte:** 3T 2026 (cifras preliminares), actualización del 23 de noviembre de 2026.

### Tratamiento

- Los valores trimestrales están **anualizados** (×4) y expresados en millones de pesos.
- Las **variaciones anuales** son las oficiales del tabulado.
- Las **variaciones trimestrales** se calculan sobre la serie original y **no están ajustadas por estacionalidad**.
- Las contribuciones por actividad se agrupan sumando las filas oficiales de contribución del tabulado. La suma de las barras es el crecimiento total (con diferencias de redondeo).
- El deflactor implícito se obtiene como PIB nominal / PIB real × 100.

## Estructura del proyecto

```
pib-mexico/
├── app.py                  App de Streamlit
├── requirements.txt
├── .streamlit/
│   └── config.toml         Tema y servicio estático del CSV
├── static/
│   └── pib_trimestral.csv  Copia descargable (se regenera desde data/)
├── index.html              Versión HTML original
├── styles.css
├── app.js
├── favicon.svg
├── README.md
├── data/
│   ├── pib-data.js         Dataset generado desde los tabulados
│   ├── pib_trimestral.csv  Tabulado descargable
│   └── inegi/              Archivos originales del ZIP
└── scripts/
    └── build_data.py       Regenera data/pib-data.js y el CSV
```

## Regenerar los datos

Requiere Python y `openpyxl` (solo para leer los Excel del ZIP):

```bash
python -m pip install openpyxl
python -I scripts/build_data.py
```

El script reescribe `data/pib-data.js` y `data/pib_trimestral.csv`. La app de Streamlit crea/actualiza `static/pib_trimestral.csv` al arrancar.

## Notas de diseño

- Paleta cálida con acento claret y verde azulado; colores de datos validados para daltonismo y contraste.
- Gráficas Plotly sin barra de herramientas y con fondo transparente dentro de tarjetas editoriales.
- El HTML se usa para la cabecera, las cifras, la composición y las tablas; Streamlit maneja la app y Plotly las gráficas interactivas.
- Cada gráfica tiene una vista de tabla accesible mediante «Datos».
