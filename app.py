"""
📊 Organizador de datos e informe técnico
Carga datos desordenados -> tablas ordenadas (cualitativas / cuantitativas) -> gráficos -> informe técnico en Word.
Ejecutar: streamlit run app.py
"""
import io
import os
from datetime import datetime

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

import analisis as A
import ejemplos
import exportar
import graficos as G
import ia
import informe
import interpretar as I
import limpieza as L

st.set_page_config(page_title="Organizador de datos e informe técnico", page_icon="📊", layout="wide")


def api_key() -> str | None:
    try:
        return st.secrets["ANTHROPIC_API_KEY"]
    except Exception:
        return os.environ.get("ANTHROPIC_API_KEY")


def modelo() -> str:
    try:
        return st.secrets["MODEL"]
    except Exception:
        return ia.DEFAULT_MODEL


def mostrar_fig(fig, nombre_archivo="grafico"):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=200)
    st.pyplot(fig)
    plt.close(fig)
    st.download_button("⬇️ Descargar gráfico (PNG)", buf.getvalue(), file_name=f"{nombre_archivo}.png",
                       mime="image/png", key=f"dl_{nombre_archivo}_{len(buf.getvalue())}")


# ============================================================ barra lateral: carga de datos
with st.sidebar:
    st.title("📊 Organizador de datos")
    st.caption("Datos desordenados → tablas → gráficos → informe técnico en Word")
    opciones = ["📁 Subir archivo", "📋 Pegar texto", "🧪 Datos de ejemplo"]
    if api_key():
        opciones.insert(2, "🤖 Texto libre (IA)")
    origen = st.radio("¿De dónde vienen los datos?", opciones)

    raw, nombre_datos = None, "Conjunto de datos"
    if origen.startswith("📁"):
        archivo = st.file_uploader("CSV, TXT, TSV o Excel", type=["csv", "txt", "tsv", "xlsx", "xlsm", "xls"])
        if archivo:
            try:
                hojas = L.leer_archivo(archivo.name, archivo.getvalue())
                hoja = st.selectbox("Hoja", list(hojas)) if len(hojas) > 1 else next(iter(hojas), None)
                raw = hojas.get(hoja)
                nombre_datos = os.path.splitext(archivo.name)[0]
            except Exception as e:
                st.error(f"No se pudo leer el archivo: {e}")
    elif origen.startswith("📋"):
        texto = st.text_area("Pega aquí tus datos (separados por comas, punto y coma, tabulaciones, espacios o "
                             "como «campo: valor»)", height=220)
        if texto.strip():
            raw = L.leer_texto(texto)
    elif origen.startswith("🤖"):
        texto = st.text_area("Describe o pega los datos en lenguaje natural", height=220,
                             placeholder="Ej.: Juan tiene 25 años, mide 1.70 y es hombre. María, 22 años, 1.62 m, mujer...")
        if texto.strip() and st.button("Convertir texto a tabla con IA"):
            with st.spinner("Estructurando el texto..."):
                try:
                    st.session_state["texto_ia"] = ia.texto_a_tabla(api_key(), texto, modelo())
                except Exception as e:
                    st.error(f"Error al consultar la IA: {e}")
        if st.session_state.get("texto_ia"):
            raw = L.leer_texto(st.session_state["texto_ia"])
    else:
        raw = L.leer_texto(ejemplos.ejemplo_texto())
        nombre_datos = "Evaluación física (ejemplo)"
        st.info("Datos de ejemplo con formatos mezclados: comas decimales, unidades, mayúsculas distintas y faltantes.")

    with st.expander("⚙️ Opciones de limpieza"):
        enc = st.selectbox("¿La primera fila es el encabezado?", ["Automático", "Sí", "No"])
        dup = st.checkbox("Eliminar filas duplicadas", value=False)

    if st.button("🧹 Organizar datos", type="primary", disabled=raw is None):
        df, log, unidades = L.limpiar(raw, {"Automático": None, "Sí": True, "No": False}[enc], dup)
        if df.empty:
            st.error("No se pudo organizar: " + " ".join(log))
        else:
            st.session_state["datos"] = dict(df=df, log=log, unidades=unidades, nombre=nombre_datos,
                                             tipos=L.clasificar(df), id=datetime.now().timestamp())
            st.session_state.pop("informe", None)

st.title("📊 Organizador de datos e informe técnico")

datos = st.session_state.get("datos")
if not datos:
    st.info("👈 Carga tus datos en la barra lateral y pulsa **Organizar datos**. "
            "Puedes probar primero con *Datos de ejemplo*.")
    st.markdown(
        "**Qué hace esta aplicación**\n"
        "1. Limpia y ordena automáticamente datos desordenados (encabezados, comas decimales, unidades, faltantes, "
        "categorías mal escritas).\n"
        "2. Clasifica las variables en **cualitativas** (nominales/ordinales) y **cuantitativas** (discretas/continuas) "
        "y las separa en tablas.\n"
        "3. Genera más de 30 tipos de gráficos.\n"
        "4. Calcula estadísticos y redacta un **informe técnico en Word** con fórmulas, tablas, gráficos e interpretación.")
    st.stop()

df = datos["df"]
unidades = datos["unidades"]
tipos = datos["tipos"]

tab_datos, tab_vars, tab_graf, tab_est, tab_inf = st.tabs(
    ["🗂️ Datos organizados", "🏷️ Variables", "📈 Gráficos", "🔢 Estadísticos", "📝 Informe Word"]
)

# ============================================================ 1. Datos organizados
with tab_datos:
    cuant, cual, fechas = L.columnas_por_tipo(df, tipos)
    m = st.columns(5)
    m[0].metric("Registros", len(df))
    m[1].metric("Variables", df.shape[1])
    m[2].metric("Cuantitativas", len(cuant))
    m[3].metric("Cualitativas", len(cual))
    m[4].metric("Datos faltantes", int(df.isna().sum().sum()))
    with st.expander("🧾 Qué se hizo con tus datos", expanded=True):
        for linea in datos["log"]:
            st.markdown(f"- {linea}")

    st.subheader("Tabla general")
    st.dataframe(df)
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Variables cuantitativas")
        st.dataframe(df[cuant]) if cuant else st.caption("No hay variables cuantitativas.")
    with c2:
        st.subheader("Variables cualitativas")
        st.dataframe(df[cual]) if cual else st.caption("No hay variables cualitativas.")
    st.download_button("⬇️ Descargar Excel con los datos organizados", exportar.excel_organizado(df, tipos, unidades),
                       file_name="datos_organizados.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# ============================================================ 2. Variables
with tab_vars:
    st.write("Revisa la clasificación automática y corrígela si hace falta (por ejemplo, una escala 1-5 puede ser "
             "*cualitativa ordinal*). Los cambios se aplican a gráficos, estadísticos e informe.")
    tabla_tipos = pd.DataFrame({
        "Variable": df.columns,
        "Tipo": [tipos[c] for c in df.columns],
        "Unidad": [unidades.get(c, "") for c in df.columns],
        "Válidos": [int(df[c].notna().sum()) for c in df.columns],
        "Faltantes": [int(df[c].isna().sum()) for c in df.columns],
        "Distintos": [int(df[c].nunique()) for c in df.columns],
    })
    ed = st.data_editor(
        tabla_tipos, hide_index=True, key=f"ed_{datos['id']}",
        disabled=["Variable", "Válidos", "Faltantes", "Distintos"],
        column_config={"Tipo": st.column_config.SelectboxColumn("Tipo", options=L.TIPOS, required=True)},
    )
    nuevos = dict(zip(ed["Variable"], ed["Tipo"]))
    if nuevos != tipos:
        datos["tipos"] = nuevos
        datos["unidades"] = {v: u for v, u in zip(ed["Variable"], ed["Unidad"]) if u}
        st.rerun()
    datos["unidades"] = {v: u for v, u in zip(ed["Variable"], ed["Unidad"]) if u}
    st.caption("Las variables «Texto/Identificador» (nombres, códigos) no se analizan estadísticamente.")

# ============================================================ 3. Gráficos
with tab_graf:
    cuant, cual, fechas = L.columnas_por_tipo(df, tipos)
    nombre = st.selectbox("Tipo de gráfico", list(G.REGISTRO))
    sig, fn = G.REGISTRO[nombre]
    args, falta = None, None
    if sig == "q":
        falta = None if cuant else "una variable cuantitativa"
        if not falta:
            args = [st.selectbox("Variable cuantitativa", cuant)]
    elif sig == "c":
        falta = None if cual else "una variable cualitativa"
        if not falta:
            args = [st.selectbox("Variable cualitativa", cual)]
    elif sig == "qc":
        falta = None if cuant and cual else "una variable cuantitativa y una cualitativa"
        if not falta:
            a, b = st.columns(2)
            args = [a.selectbox("Variable cuantitativa (eje Y)", cuant), b.selectbox("Agrupar por (cualitativa)", cual)]
    elif sig == "qq":
        falta = None if len(cuant) >= 2 else "dos variables cuantitativas"
        if not falta:
            a, b = st.columns(2)
            args = [a.selectbox("Eje X", cuant), b.selectbox("Eje Y", cuant, index=1)]
    elif sig == "qqq":
        falta = None if len(cuant) >= 3 else "tres variables cuantitativas"
        if not falta:
            a, b, c = st.columns(3)
            args = [a.selectbox("Eje X", cuant), b.selectbox("Eje Y", cuant, index=1), c.selectbox("Tamaño/color", cuant, index=2)]
    elif sig == "cc":
        falta = None if len(cual) >= 2 else "dos variables cualitativas"
        if not falta:
            a, b = st.columns(2)
            args = [a.selectbox("Variable A", cual), b.selectbox("Variable B", cual, index=1)]
    elif sig == "mq":
        falta = None if len(cuant) >= 2 else "al menos dos variables cuantitativas"
        if not falta:
            sel = st.multiselect("Variables cuantitativas", cuant, default=cuant[:6])
            args = [sel] if len(sel) >= 2 else None
    elif sig == "tq":
        falta = None if fechas and cuant else "una variable de fecha y una cuantitativa"
        if not falta:
            a, b = st.columns(2)
            args = [a.selectbox("Fecha", fechas), b.selectbox("Variable cuantitativa", cuant)]
    if falta:
        st.warning(f"Este gráfico necesita {falta}. Revisa la clasificación en la pestaña «Variables».")
    elif args:
        try:
            mostrar_fig(fn(df, tipos, *args), nombre.split(" (")[0].replace(" ", "_").lower())
        except Exception as e:
            plt.close("all")
            st.error(f"No se pudo generar este gráfico con las variables elegidas: {e}")

    with st.expander("🖼️ Galería automática (un gráfico por variable)"):
        if st.button("Generar galería"):
            st.session_state["galeria"] = True
        if st.session_state.get("galeria"):
            figs = []
            try:
                figs += [(c, G.hist_caja(df, c)) for c in cuant[:8]]
                figs += [(c, G.barras(df, c, tipos)) for c in cual[:8]]
                if len(cuant) >= 2:
                    figs.append(("Correlación", G.calor_corr(df, cuant[:10])))
            except Exception as e:
                st.error(str(e))
            cols = st.columns(2)
            for i, (t, f) in enumerate(figs):
                with cols[i % 2]:
                    st.pyplot(f)
                    plt.close(f)

# ============================================================ 4. Estadísticos
with tab_est:
    cuant, cual, fechas = L.columnas_por_tipo(df, tipos)
    if cuant:
        st.subheader("Estadísticos descriptivos (variables cuantitativas)")
        st.dataframe(A.tabla_descriptivos(df, cuant))
        v = st.selectbox("Distribución de frecuencias de:", cuant, key="fq")
        tf, k, amp = A.frecuencias_intervalos(df[v], tipos[v] == "Cuantitativa discreta")
        if k and "Intervalo" in tf.columns:
            st.caption(f"Regla de Sturges: k = {k} intervalos, amplitud A = {I.num(amp, 3)}")
        st.dataframe(tf, hide_index=True)
        st.info(I.interp_cuantitativa(v, A.descriptivos(df[v]), unidades.get(v, ""), tf if len(tf) else None))
    if cual:
        st.subheader("Distribuciones de frecuencias (variables cualitativas)")
        v = st.selectbox("Variable:", cual, key="fc")
        txt, orden = L.categorias(df, v, tipos)
        tf = A.frecuencias_cualitativa(txt, orden)
        st.dataframe(tf, hide_index=True)
        st.info(I.interp_cualitativa(v, tf, tipos[v] == "Cualitativa ordinal"))
    if len(cuant) >= 2:
        st.subheader("Correlaciones")
        c1, c2 = st.columns(2)
        c1.caption("Pearson")
        c1.dataframe(A.matriz_correlacion(df, cuant))
        c2.caption("Spearman")
        c2.dataframe(A.matriz_correlacion(df, cuant, "spearman"))
        for p in A.pares_correlacion(df, cuant, 5):
            st.markdown(f"- {I.interp_correlacion(p)}")
    if len(cual) >= 2:
        st.subheader("Asociación entre variables cualitativas (χ²)")
        for a in A.asociaciones(df, cual, tipos, 5):
            st.markdown(f"- {I.interp_asociacion(a)}")
    if cuant and cual:
        st.subheader("Comparación de grupos (ANOVA / Kruskal-Wallis)")
        for c in A.comparaciones(df, cuant, cual, tipos, 5):
            st.markdown(f"- {I.interp_comparacion(c)}")
    if not cuant and not cual:
        st.warning("No hay variables cuantitativas ni cualitativas. Revisa la clasificación en «Variables».")

# ============================================================ 5. Informe Word
with tab_inf:
    cuant, cual, fechas = L.columnas_por_tipo(df, tipos)
    st.write("Genera un informe técnico en Word con introducción, marco teórico (fórmulas), metodología, "
             "resultados (tablas y gráficos), interpretación, conclusiones y referencias.")
    c1, c2 = st.columns(2)
    titulo = c1.text_input("Título del informe", value=f"Análisis estadístico: {datos['nombre']}")
    autor = c2.text_input("Autor(es)")
    institucion = c1.text_input("Institución")
    asignatura = c2.text_input("Curso / asignatura (opcional)")
    objetivo = st.text_area("Objetivo general (opcional; si lo dejas vacío se redacta uno)", height=80)
    c3, c4 = st.columns(2)
    max_vars = c3.slider("Variables a detallar (cuantitativas y cualitativas, cada grupo)", 3, 15, 8)
    anexo = c4.checkbox("Incluir anexo con los datos organizados", value=True)
    usar_ia = False
    if api_key():
        usar_ia = st.checkbox("🤖 Añadir análisis ampliado redactado con IA (opcional)")
    else:
        st.caption("Opcional: con una ANTHROPIC_API_KEY en *Secrets* se puede añadir un análisis ampliado con IA. "
                   "El informe completo se genera igualmente sin ella.")

    if not cuant and not cual:
        st.warning("No hay variables cuantitativas ni cualitativas para analizar.")
    elif st.button("📝 Generar informe", type="primary"):
        with st.spinner("Calculando estadísticos, creando gráficos y redactando el informe..."):
            texto_ia = None
            if usar_ia:
                try:
                    texto_ia = ia.analisis_ampliado(api_key(), informe.resumen_texto(df, tipos, unidades),
                                                    objetivo or "Describir e interpretar los datos", modelo())
                except Exception as e:
                    st.warning(f"No se pudo obtener el análisis con IA ({e}). El informe se genera sin esa sección.")
            st.session_state["informe"] = informe.generar_informe(
                df, tipos, unidades, datos["log"],
                dict(titulo=titulo, autor=autor, institucion=institucion, asignatura=asignatura,
                     objetivo=objetivo, max_vars=max_vars, anexo=anexo), texto_ia)
    if st.session_state.get("informe"):
        st.success("✅ Informe listo.")
        st.download_button("⬇️ Descargar informe (Word)", st.session_state["informe"],
                           file_name=f"informe_tecnico_{datetime.now():%Y%m%d_%H%M}.docx",
                           mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        st.caption("Abre el archivo en Word y revisa el texto: las interpretaciones son automáticas y deben ser "
                   "validadas por el autor.")
