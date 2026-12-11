# 📊 Organizador de datos e informe técnico

App en **Streamlit** que recibe datos desordenados y produce, de forma automática:

1. **Tablas ordenadas** con las variables separadas en *cualitativas* (nominales / ordinales) y *cuantitativas* (discretas / continuas).
2. **Más de 30 tipos de gráficos** (histogramas, cajas, violín, Q-Q, ojiva, barras, pastel, dona, Pareto, dispersión con regresión, burbujas, barras apiladas, mapas de calor, matriz de dispersión, series de tiempo...).
3. **Estadísticos** (media, mediana, desviación, CV, asimetría, curtosis, atípicos, Shapiro-Wilk, correlaciones, χ², ANOVA / Kruskal-Wallis).
4. **Informe técnico en Word (.docx)** con introducción, marco teórico con fórmulas, metodología, resultados (tablas y gráficos), interpretación, discusión, conclusiones, recomendaciones y referencias.
5. **Excel con los datos organizados** (datos, cuantitativas, cualitativas, diccionario de variables, estadísticos y frecuencias).

**No necesita IA ni claves para funcionar.** Opcionalmente, con una `ANTHROPIC_API_KEY` se activan dos extras: convertir texto libre en tabla y añadir una sección de "análisis ampliado" al informe.

## Qué datos desordenados entiende
- CSV, TXT, TSV y Excel (varias hojas, filas de título sobre la tabla, filas/columnas vacías).
- Texto pegado separado por comas, punto y coma, tabulaciones, barras `|` o espacios.
- Registros tipo `campo: valor` (uno debajo de otro).
- Números con coma decimal, separador de miles, `%`, monedas y unidades (`65,5 kg`).
- Faltantes escritos como `NA`, `s/d`, `-`, `?`, etc.
- Categorías escritas distinto (`Masculino`, `masculino `, `MASCULINO`) → se unifican.
- Fechas (dd/mm/aaaa).

La clasificación automática de variables se puede corregir en la pestaña **Variables** (por ejemplo, una escala 1–5 como *cualitativa ordinal*).

## Ejecutar localmente
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Publicar en Streamlit Community Cloud
```bash
git init && git add . && git commit -m "Organizador de datos e informe técnico"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/organizador-datos.git
git push -u origin main
```
Luego en https://share.streamlit.io → **Create app** → repositorio, rama `main`, archivo `app.py` → **Deploy**.

(Opcional) En **Settings → Secrets**: `ANTHROPIC_API_KEY = "sk-ant-..."`.

## Estructura
| Archivo | Función |
|---|---|
| `app.py` | Interfaz Streamlit |
| `limpieza.py` | Lectura, limpieza y clasificación de variables |
| `analisis.py` | Estadística descriptiva e inferencial |
| `interpretar.py` | Redacción automática de interpretaciones |
| `graficos.py` | Catálogo de gráficos (Matplotlib) |
| `informe.py` | Generación del informe Word con fórmulas |
| `exportar.py` | Excel de datos organizados |
| `ia.py` | Funciones opcionales con IA |
| `ejemplos.py` | Datos de ejemplo desordenados |

## Advertencias
- Las interpretaciones son automáticas (basadas en reglas estadísticas): **revísalas y ajústalas** antes de entregar el informe.
- Verifica las referencias APA con la norma de tu institución.
- Con pocos datos (n < 30) los resultados inferenciales son solo exploratorios.
