"""Generación del informe técnico en Word (.docx) con fórmulas, tablas, gráficos e interpretación."""
import io
import math
import re
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from PIL import Image

import analisis as A
import graficos as G
import interpretar as I
import limpieza as L

AZUL = RGBColor(0x1F, 0x4E, 0x78)

REFERENCIAS = [
    "Cohen, J. (1988). *Statistical power analysis for the behavioral sciences* (2.ª ed.). Lawrence Erlbaum Associates.",
    "Cramér, H. (1946). *Mathematical methods of statistics*. Princeton University Press.",
    "Devore, J. L. (2016). *Probability and statistics for engineering and the sciences* (9.ª ed.). Cengage Learning.",
    "Kruskal, W. H., & Wallis, W. A. (1952). Use of ranks in one-criterion variance analysis. *Journal of the American Statistical Association, 47*(260), 583–621. https://doi.org/10.1080/01621459.1952.10483441",
    "Montgomery, D. C., & Runger, G. C. (2014). *Applied statistics and probability for engineers* (6.ª ed.). John Wiley & Sons.",
    "Shapiro, S. S., & Wilk, M. B. (1965). An analysis of variance test for normality (complete samples). *Biometrika, 52*(3–4), 591–611. https://doi.org/10.1093/biomet/52.3-4.591",
    "Spearman, C. (1904). The proof and measurement of association between two things. *The American Journal of Psychology, 15*(1), 72–101. https://doi.org/10.2307/1412159",
    "Sturges, H. A. (1926). The choice of a class interval. *Journal of the American Statistical Association, 21*(153), 65–66. https://doi.org/10.1080/01621459.1926.10502161",
    "Triola, M. F. (2018). *Elementary statistics* (13.ª ed.). Pearson.",
    "Tukey, J. W. (1977). *Exploratory data analysis*. Addison-Wesley.",
    "Walpole, R. E., Myers, R. H., Myers, S. L., & Ye, K. (2012). *Probability & statistics for engineers & scientists* (9.ª ed.). Pearson.",
]


def render_formula(latex: str, fs: int = 17):
    fig = plt.figure(figsize=(0.1, 0.1))
    fig.text(0, 0, f"${latex}$", fontsize=fs)
    b = io.BytesIO()
    fig.savefig(b, format="png", dpi=300, bbox_inches="tight", pad_inches=0.04, transparent=True)
    plt.close(fig)
    datos = b.getvalue()
    w, _ = Image.open(io.BytesIO(datos)).size
    return datos, w / 300


def fmt_df(df: pd.DataFrame, nd: int = 2) -> pd.DataFrame:
    def f(v):
        if v is None or (isinstance(v, float) and math.isnan(v)) or v is pd.NA:
            return "—"
        if isinstance(v, bool):
            return str(v)
        if isinstance(v, (int,)) or (hasattr(v, "dtype") and "int" in str(getattr(v, "dtype", ""))):
            return str(int(v))
        if isinstance(v, float):
            return f"{v:,.{nd}f}" if abs(v) >= 1000 else f"{v:.{nd}f}"
        return str(v)
    return df.map(f)


class Informe:
    def __init__(self):
        self.doc = Document()
        self.t = self.f = self.e = 0
        self._estilos()

    # ------------------------------------------------------------ formato base
    def _estilos(self):
        d = self.doc
        for s in d.sections:
            s.top_margin = s.bottom_margin = Cm(2.5)
            s.left_margin = s.right_margin = Cm(2.5)
        n = d.styles["Normal"]
        n.font.name, n.font.size = "Times New Roman", Pt(11)
        n.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        n.paragraph_format.space_after = Pt(6)
        n.paragraph_format.line_spacing = 1.15
        for nombre, size in (("Heading 1", 15), ("Heading 2", 13), ("Heading 3", 11.5)):
            h = d.styles[nombre]
            h.font.name, h.font.size, h.font.bold = "Calibri", Pt(size), True
            h.font.color.rgb = AZUL
            rf = h.element.rPr.rFonts
            for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                if rf.get(qn(a)) is not None:
                    del rf.attrib[qn(a)]
            h.paragraph_format.space_before = Pt(14 if nombre == "Heading 1" else 10)
            h.paragraph_format.space_after = Pt(6)
            h.paragraph_format.keep_with_next = True
        self._numero_pagina(d.sections[0])

    @staticmethod
    def _numero_pagina(section):
        p = section.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        for tipo, texto in (("begin", None), (None, " PAGE "), ("end", None)):
            if tipo:
                el = OxmlElement("w:fldChar")
                el.set(qn("w:fldCharType"), tipo)
            else:
                el = OxmlElement("w:instrText")
                el.set(qn("xml:space"), "preserve")
                el.text = texto
            run._r.append(el)

    def h(self, texto, nivel=1):
        return self.doc.add_heading(texto, level=nivel)

    def par(self, texto, lead=None, markup=False, align="justify", size=None, italic=False, bold=False):
        p = self.doc.add_paragraph()
        p.alignment = {"justify": WD_ALIGN_PARAGRAPH.JUSTIFY, "center": WD_ALIGN_PARAGRAPH.CENTER,
                       "left": WD_ALIGN_PARAGRAPH.LEFT}[align]
        if lead:
            r = p.add_run(lead + " ")
            r.bold = True
        trozos = re.split(r"(\*\*.+?\*\*|\*.+?\*)", texto) if markup else [texto]
        for t in trozos:
            if not t:
                continue
            if markup and t.startswith("**"):
                r = p.add_run(t[2:-2]); r.bold = True
            elif markup and t.startswith("*"):
                r = p.add_run(t[1:-1]); r.italic = True
            else:
                r = p.add_run(t)
                r.italic, r.bold = italic, bold
            if size:
                r.font.size = Pt(size)
        return p

    def vinetas(self, items):
        for it in items:
            p = self.doc.add_paragraph(style="List Bullet")
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.add_run(it)

    def formula(self, latex, nota=None):
        self.e += 1
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = bool(nota)
        try:
            datos, ancho = render_formula(latex)
            p.add_run().add_picture(io.BytesIO(datos), width=Inches(min(ancho * 0.72, 5.9)))
        except Exception:
            p.add_run(latex).italic = True
        p.add_run(f"      ({self.e})")
        if nota:
            self.par(nota, align="left", size=10, italic=True)

    def figura(self, png_bytes, titulo, ancho_cm=14.5):
        self.f += 1
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(io.BytesIO(png_bytes), width=Cm(ancho_cm))
        c = self.par("", align="center")
        r = c.add_run(f"Figura {self.f}. "); r.bold = True; r.font.size = Pt(9.5)
        r = c.add_run(titulo); r.italic = True; r.font.size = Pt(9.5)

    def tabla(self, df, titulo, nd=2, size=8.5, indice=False):
        self.t += 1
        cap = self.par("", align="left")
        cap.paragraph_format.keep_with_next = True
        r = cap.add_run(f"Tabla {self.t}. "); r.bold = True; r.font.size = Pt(10)
        r = cap.add_run(titulo); r.italic = True; r.font.size = Pt(10)
        d = fmt_df(df.rename_axis("Variable").reset_index() if indice else df, nd)
        t = self.doc.add_table(rows=1, cols=len(d.columns))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for j, c in enumerate(d.columns):
            cel = t.rows[0].cells[j]
            cel.text = ""
            run = cel.paragraphs[0].add_run(str(c))
            run.bold, run.font.size, run.font.color.rgb = True, Pt(size), RGBColor(255, 255, 255)
            cel.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            sh = OxmlElement("w:shd")
            sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), "1F4E78")
            cel._tc.get_or_add_tcPr().append(sh)
        trPr = t.rows[0]._tr.get_or_add_trPr()
        th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
        for i, fila in enumerate(d.itertuples(index=False)):
            cells = t.add_row().cells
            for j, v in enumerate(fila):
                cells[j].text = ""
                par = cells[j].paragraphs[0]
                run = par.add_run(str(v)); run.font.size = Pt(size)
                par.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
                if i % 2:
                    sh = OxmlElement("w:shd")
                    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), "EAF1F8")
                    cells[j]._tc.get_or_add_tcPr().append(sh)
        for row in t.rows:
            for cel in row.cells:
                for p in cel.paragraphs:
                    p.paragraph_format.space_after = Pt(1)
                    p.paragraph_format.line_spacing = 1.0
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def salto(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def portada(self, o):
        for _ in range(3):
            self.doc.add_paragraph()
        if o.get("institucion"):
            self.par(o["institucion"].upper(), align="center", bold=True, size=14)
        if o.get("asignatura"):
            self.par(o["asignatura"], align="center", size=12)
        for _ in range(3):
            self.doc.add_paragraph()
        p = self.par("INFORME TÉCNICO", align="center", size=13, bold=True)
        p = self.par(o["titulo"], align="center", size=22, bold=True)
        p.runs[0].font.color.rgb = AZUL
        for _ in range(4):
            self.doc.add_paragraph()
        if o.get("autor"):
            self.par("Elaborado por:", align="center", size=11)
            self.par(o["autor"], align="center", size=13, bold=True)
        self.par(o.get("fecha") or datetime.now().strftime("%d/%m/%Y"), align="center", size=11)
        self.salto()

    def bytes(self) -> bytes:
        b = io.BytesIO()
        self.doc.save(b)
        return b.getvalue()


# ====================================================================== resumen de resultados
def resumen_texto(df, tipos, unidades) -> str:
    cuant, cual, _ = L.columnas_por_tipo(df, tipos)
    t = [f"Registros: {len(df)}; variables: {df.shape[1]} ({len(cuant)} cuantitativas, {len(cual)} cualitativas)."]
    for c in cuant:
        d = A.descriptivos(df[c])
        t.append(f"{c} ({unidades.get(c, '')}): n={d['n']}, media={I.num(d['media'])}, mediana={I.num(d['mediana'])}, "
                 f"DE={I.num(d['desv'])}, CV={I.num(d['cv'], 1)}%, min={I.num(d['min'])}, max={I.num(d['max'])}, "
                 f"g1={I.num(d['asimetria'])}, atípicos={d['atipicos']}, Shapiro {I.pval(d['shapiro_p'])}.")
    for c in cual:
        txt, orden = L.categorias(df, c, tipos)
        tf = A.frecuencias_cualitativa(txt, orden)
        t.append(f"{c}: " + "; ".join(f"{r['Categoría']}={r['hi (%)']}%" for _, r in tf.iterrows()))
    for p in A.pares_correlacion(df, cuant, 5):
        t.append(f"Correlación {p['x']}–{p['y']}: r={I.num(p['r'], 3)}, {I.pval(p['p'])}.")
    for a in A.asociaciones(df, cual, tipos, 4):
        t.append(f"Asociación {a['a']}–{a['b']}: chi2={I.num(a['chi2'])}, {I.pval(a['p'])}, V={I.num(a['v'], 3)}.")
    for c in A.comparaciones(df, cuant, cual, tipos, 4):
        t.append(f"Comparación {c['q']} por {c['g']}: F={I.num(c['f'])}, {I.pval(c['p'])}, eta2={I.num(c['eta2'], 3)}.")
    return "\n".join(t)


# ====================================================================== generación
def generar_informe(df, tipos, unidades, log, opc, texto_ia=None) -> bytes:
    cuant, cual, fechas = L.columnas_por_tipo(df, tipos)
    maxv = int(opc.get("max_vars", 8))
    cuant_i, cual_i = cuant[:maxv], cual[:maxv]
    R = Informe()
    R.portada(opc)
    n = len(df)
    sec = 0

    # ---------------------------------------------------------------- 1. Introducción
    sec += 1
    R.h(f"{sec}. Introducción", 1)
    R.par(f"El presente informe técnico expone el análisis estadístico del conjunto de datos «{opc['titulo']}», "
          f"conformado por {n} registros y {df.shape[1]} variables, de las cuales {len(cuant)} son cuantitativas "
          f"y {len(cual)} cualitativas. Los datos fueron organizados y depurados automáticamente, se describieron "
          "mediante tablas de frecuencias, medidas de resumen y representaciones gráficas, y se interpretaron "
          "aplicando los fundamentos teóricos de la estadística descriptiva e inferencial básica.")
    R.h(f"{sec}.1 Objetivo general", 2)
    R.par(opc.get("objetivo") or "Organizar, describir e interpretar estadísticamente el conjunto de datos disponible, "
          "identificando sus características principales, patrones de comportamiento y posibles relaciones entre variables.")
    R.h(f"{sec}.2 Objetivos específicos", 2)
    R.vinetas([
        "Clasificar las variables según su naturaleza (cualitativas y cuantitativas) y escala de medición.",
        "Resumir cada variable mediante distribuciones de frecuencias, medidas de tendencia central, dispersión y forma.",
        "Representar gráficamente la distribución de las variables y sus relaciones.",
        "Evaluar la asociación entre variables y formular conclusiones y recomendaciones basadas en la evidencia.",
    ])

    # ---------------------------------------------------------------- 2. Marco teórico
    sec += 1
    R.h(f"{sec}. Marco teórico", 1)
    s2 = 0

    def sub(titulo):
        nonlocal s2
        s2 += 1
        R.h(f"{sec}.{s2} {titulo}", 2)

    sub("Variables y escalas de medición")
    R.par("Una variable es una característica observable que puede tomar distintos valores en las unidades de estudio. "
          "Las variables **cualitativas** expresan cualidades o categorías y se subdividen en nominales (sin orden "
          "natural) y ordinales (con jerarquía entre categorías). Las variables **cuantitativas** expresan cantidades "
          "numéricas y pueden ser discretas (valores enteros provenientes de conteos) o continuas (cualquier valor "
          "dentro de un intervalo) (Triola, 2018; Walpole et al., 2012).", markup=True)
    sub("Distribución de frecuencias")
    R.par("La frecuencia absoluta (f_i) es el número de observaciones de una categoría o intervalo y la frecuencia "
          "relativa porcentual (h_i) es su proporción respecto al total n. Las frecuencias acumuladas (F_i y H_i) "
          "suman progresivamente las anteriores.")
    R.formula(r"h_i=\frac{f_i}{n}\times 100\%")
    if cuant:
        R.par("Para variables cuantitativas continuas, los datos se agrupan en k intervalos de clase cuyo número se "
              "estima con la regla de Sturges (1926), y la amplitud A depende del rango de los datos.")
        R.formula(r"k=1+3.322\,\log_{10}(n)")
        R.formula(r"A=\frac{x_{max}-x_{min}}{k}")
        sub("Medidas de tendencia central y dispersión")
        R.par("La media aritmética es el promedio de los datos; la mediana es el valor central que divide la "
              "distribución en dos partes iguales y es robusta ante valores extremos. La variabilidad se mide con la "
              "varianza muestral, la desviación estándar y el coeficiente de variación (CV), que expresa la "
              "dispersión relativa a la media y permite comparar variables con distintas unidades (Montgomery & Runger, 2014).")
        R.formula(r"\bar{x}=\frac{1}{n}\sum_{i=1}^{n}x_i")
        R.formula(r"s^{2}=\frac{\sum_{i=1}^{n}\left(x_i-\bar{x}\right)^{2}}{n-1}\qquad s=\sqrt{s^{2}}")
        R.formula(r"CV=\frac{s}{\left|\bar{x}\right|}\times 100\%")
        R.par("El error estándar de la media y el intervalo de confianza del 95 % se calculan con la distribución t de Student:")
        R.formula(r"EE=\frac{s}{\sqrt{n}}\qquad IC_{95\%}=\bar{x}\pm t_{\alpha/2,\,n-1}\cdot\frac{s}{\sqrt{n}}")
        sub("Forma de la distribución y valores atípicos")
        R.par("El coeficiente de asimetría (g1) mide la simetría de la distribución: valores cercanos a 0 indican simetría, "
              "positivos una cola derecha y negativos una cola izquierda. La curtosis en exceso (g2) compara el "
              "apuntamiento con el de la distribución normal (g2 = 0). Los valores atípicos se detectan con el criterio "
              "de Tukey (1977), que considera atípico todo dato fuera de los límites de las vallas interiores.")
        R.formula(r"g_1=\frac{n}{(n-1)(n-2)}\sum_{i=1}^{n}\left(\frac{x_i-\bar{x}}{s}\right)^{3}")
        R.formula(r"g_2=\frac{n(n+1)}{(n-1)(n-2)(n-3)}\sum_{i=1}^{n}\left(\frac{x_i-\bar{x}}{s}\right)^{4}-\frac{3(n-1)^{2}}{(n-2)(n-3)}")
        R.formula(r"LI=Q_1-1.5\cdot RIC\qquad LS=Q_3+1.5\cdot RIC\qquad RIC=Q_3-Q_1")
        sub("Prueba de normalidad")
        R.par("La prueba de Shapiro-Wilk (1965) contrasta la hipótesis nula de que la muestra proviene de una "
              "distribución normal. Si el valor p es mayor que el nivel de significancia α = 0.05, no se rechaza la normalidad.")
        R.formula(r"W=\frac{\left(\sum_{i=1}^{n}a_i\,x_{(i)}\right)^{2}}{\sum_{i=1}^{n}\left(x_i-\bar{x}\right)^{2}}")
    if len(cuant) >= 2:
        sub("Correlación y regresión lineal simple")
        R.par("El coeficiente de correlación de Pearson (r) mide la intensidad y el sentido de la relación lineal entre "
              "dos variables cuantitativas (−1 ≤ r ≤ 1); su significancia se contrasta con el estadístico t. El "
              "coeficiente de Spearman (ρ), basado en rangos, evalúa relaciones monótonas y es menos sensible a "
              "atípicos (Spearman, 1904). El coeficiente de determinación r² indica la proporción de variabilidad compartida.")
        R.formula(r"r=\frac{\sum_{i=1}^{n}(x_i-\bar{x})(y_i-\bar{y})}{\sqrt{\sum_{i=1}^{n}(x_i-\bar{x})^{2}\,\sum_{i=1}^{n}(y_i-\bar{y})^{2}}}")
        R.formula(r"t=r\sqrt{\frac{n-2}{1-r^{2}}}\qquad \rho=1-\frac{6\sum d_i^{2}}{n\,(n^{2}-1)}")
        R.formula(r"\hat{y}=b_0+b_1x\qquad b_1=\frac{\sum(x_i-\bar{x})(y_i-\bar{y})}{\sum(x_i-\bar{x})^{2}}\qquad b_0=\bar{y}-b_1\bar{x}")
    if len(cual) >= 2:
        sub("Asociación entre variables cualitativas")
        R.par("La prueba χ² de independencia compara las frecuencias observadas (O) con las esperadas (E) bajo la "
              "hipótesis de independencia. La V de Cramér (1946) cuantifica la fuerza de la asociación en una escala de 0 a 1.")
        R.formula(r"\chi^{2}=\sum_{i,j}\frac{\left(O_{ij}-E_{ij}\right)^{2}}{E_{ij}}\qquad E_{ij}=\frac{F_i\cdot C_j}{n}")
        R.formula(r"V=\sqrt{\frac{\chi^{2}}{n\,\left(\min(r,c)-1\right)}}")
    if cuant and cual:
        sub("Comparación de grupos")
        R.par("Para evaluar si una variable cuantitativa difiere entre las categorías de una variable cualitativa se "
              "emplea el análisis de varianza (ANOVA) de un factor, cuyo estadístico F compara la variabilidad entre "
              "grupos con la variabilidad dentro de los grupos; η² estima la proporción de varianza explicada. La prueba "
              "de Kruskal-Wallis (1952) es su alternativa no paramétrica basada en rangos.")
        R.formula(r"F=\frac{SC_{entre}/(k-1)}{SC_{dentro}/(N-k)}\qquad \eta^{2}=\frac{SC_{entre}}{SC_{total}}")
        R.formula(r"H=\frac{12}{N(N+1)}\sum_{j=1}^{k}\frac{R_j^{2}}{n_j}-3(N+1)")

    # ---------------------------------------------------------------- 3. Metodología
    sec += 1
    R.h(f"{sec}. Metodología", 1)
    R.par("Los datos se procesaron con Python (pandas, SciPy y Matplotlib). El tratamiento automático incluyó: "
          "detección del encabezado, eliminación de filas y columnas vacías, conversión de formatos numéricos "
          "(separador decimal, unidades y símbolos), unificación de categorías escritas de forma distinta y "
          "tratamiento de valores faltantes. Las pruebas de hipótesis se evaluaron con un nivel de significancia α = 0.05.")
    if log:
        R.par("Bitácora de la organización de los datos:", align="left", bold=True)
        R.vinetas(log)

    # ---------------------------------------------------------------- 4. Resultados
    sec += 1
    R.h(f"{sec}. Resultados y discusión", 1)
    R.h(f"{sec}.1 Estructura del conjunto de datos y clasificación de variables", 2)
    est = pd.DataFrame({
        "Variable": df.columns,
        "Clasificación": [tipos.get(c, "") for c in df.columns],
        "Unidad": [unidades.get(c, "—") for c in df.columns],
        "Válidos": [int(df[c].notna().sum()) for c in df.columns],
        "Faltantes (%)": [round(df[c].isna().mean() * 100, 1) for c in df.columns],
        "Valores distintos": [int(df[c].nunique()) for c in df.columns],
    })
    R.tabla(est, "Clasificación de las variables del estudio", nd=1)

    s4 = 1
    if cuant:
        s4 += 1
        R.h(f"{sec}.{s4} Análisis de las variables cuantitativas", 2)
        td = A.tabla_descriptivos(df, cuant)
        ta = td[["n", "Media", "Mediana", "Desv. estándar", "CV (%)", "Mínimo", "Máximo"]].copy()
        ta["n"] = ta["n"].astype(int)
        R.par("Las Tablas siguientes resumen las medidas de tendencia central, dispersión y forma de cada variable cuantitativa.")
        R.tabla(ta, "Medidas de tendencia central y dispersión", indice=True)
        tb = td[["Q1", "Q3", "RIC", "Asimetría (g1)", "Curtosis (g2)", "Atípicos", "Shapiro-Wilk (p)"]].copy()
        tb["Atípicos"] = tb["Atípicos"].astype(int)
        R.tabla(tb, "Medidas de posición, forma y normalidad", nd=3, indice=True)
        for k, c in enumerate(cuant_i, start=1):
            R.h(f"{sec}.{s4}.{k} {c}", 3)
            d = A.descriptivos(df[c])
            disc = tipos.get(c) == "Cuantitativa discreta"
            tf, kk, amp = A.frecuencias_intervalos(df[c], discreta=disc)
            if len(tf) and "Intervalo" in tf.columns:
                R.par(f"Los datos se agruparon en k = {kk} intervalos con amplitud A = {I.num(amp, 3)}, según la regla de Sturges (ecuaciones anteriores).")
            if len(tf):
                R.tabla(tf, f"Distribución de frecuencias de {c}")
            try:
                R.figura(G.png(G.hist_caja(df, c)), f"Histograma y diagrama de caja de {c}.")
            except Exception:
                plt.close("all")
            R.par(I.interp_cuantitativa(c, d, unidades.get(c, ""), tf if len(tf) else None), lead="Interpretación.")
        if len(cuant) > len(cuant_i):
            R.par(f"Por brevedad se detallaron las primeras {len(cuant_i)} variables cuantitativas; las demás figuran en las tablas resumen.", italic=True)

    if cual:
        s4 += 1
        R.h(f"{sec}.{s4} Análisis de las variables cualitativas", 2)
        for k, c in enumerate(cual_i, start=1):
            R.h(f"{sec}.{s4}.{k} {c}", 3)
            txt, orden = L.categorias(df, c, tipos)
            tf = A.frecuencias_cualitativa(txt, orden)
            R.tabla(tf, f"Distribución de frecuencias de {c}")
            try:
                R.figura(G.png(G.barras(df, c, tipos)), f"Distribución de {c}.", ancho_cm=13)
            except Exception:
                plt.close("all")
            R.par(I.interp_cualitativa(c, tf, tipos.get(c) == "Cualitativa ordinal"), lead="Interpretación.")
        if len(cual) > len(cual_i):
            R.par(f"Por brevedad se detallaron las primeras {len(cual_i)} variables cualitativas.", italic=True)

    corr = A.pares_correlacion(df, cuant) if len(cuant) >= 2 else []
    aso = A.asociaciones(df, cual, tipos) if len(cual) >= 2 else []
    comp = A.comparaciones(df, cuant, cual, tipos) if cuant and cual else []

    if corr or aso or comp:
        s4 += 1
        R.h(f"{sec}.{s4} Relaciones entre variables", 2)
    if corr:
        R.h("Correlación entre variables cuantitativas", 3)
        cols = cuant[:10]
        try:
            R.figura(G.png(G.calor_corr(df, cols)), "Matriz de correlación de Pearson entre variables cuantitativas.", ancho_cm=13)
        except Exception:
            plt.close("all")
        tc = pd.DataFrame([{"Variable X": c["x"], "Variable Y": c["y"], "n": c["n"], "r": c["r"], "p (Pearson)": c["p"],
                            "ρ": c["rho"], "p (Spearman)": c["p_rho"], "r²": c["r2"]} for c in corr[:10]])
        R.tabla(tc, "Pares de variables ordenados por intensidad de correlación", nd=3)
        try:
            top = corr[0]
            R.figura(G.png(G.dispersion(df, top["x"], top["y"], True)),
                     f"Diagrama de dispersión de {top['y']} vs {top['x']} con recta de regresión.", ancho_cm=12)
        except Exception:
            plt.close("all")
        for c in corr[:3]:
            R.par(I.interp_correlacion(c), lead="Interpretación.")
    if aso:
        R.h("Asociación entre variables cualitativas", 3)
        ta = pd.DataFrame([{"Variable A": a["a"], "Variable B": a["b"], "n": a["n"], "χ²": a["chi2"], "gl": a["gl"],
                            "p": a["p"], "V de Cramér": a["v"]} for a in aso])
        R.tabla(ta, "Pruebas χ² de independencia", nd=3)
        try:
            R.figura(G.png(G.barras_cc(df, aso[0]["a"], aso[0]["b"], tipos, "stack100")),
                     f"Composición porcentual de {aso[0]['a']} según {aso[0]['b']}.", ancho_cm=13.5)
        except Exception:
            plt.close("all")
        for a in aso[:3]:
            R.par(I.interp_asociacion(a), lead="Interpretación.")
    if comp:
        R.h("Comparación de grupos", 3)
        tg = pd.DataFrame([{"Variable": c["q"], "Factor": c["g"], "k": c["k"], "N": c["n"], "F": c["f"], "p (ANOVA)": c["p"],
                            "H": c["h"], "p (K-W)": c["p_h"], "η²": c["eta2"]} for c in comp])
        R.tabla(tg, "ANOVA de un factor y Kruskal-Wallis", nd=3)
        top = comp[0]
        res = top["resumen"].reset_index().rename(columns={"g": top["g"], "count": "n", "mean": "Media", "std": "Desv. estándar"})
        R.tabla(res, f"Estadísticos de {top['q']} según {top['g']}", nd=2)
        try:
            R.figura(G.png(G.caja_grupo(df, top["q"], top["g"], tipos)), f"{top['q']} según {top['g']}.", ancho_cm=13.5)
        except Exception:
            plt.close("all")
        for c in comp[:3]:
            R.par(I.interp_comparacion(c), lead="Interpretación.")

    # ---------------------------------------------------------------- 5. Discusión integrada
    sec += 1
    R.h(f"{sec}. Discusión integrada de resultados", 1)
    hall = []
    if cuant:
        desc = {c: A.descriptivos(df[c]) for c in cuant}
        cvs = {c: d["cv"] for c, d in desc.items() if not math.isnan(d["cv"])}
        if cvs:
            mx, mn = max(cvs, key=cvs.get), min(cvs, key=cvs.get)
            hall.append(f"La variable cuantitativa más heterogénea fue «{mx}» (CV = {I.num(cvs[mx], 1)} %) y la más homogénea «{mn}» (CV = {I.num(cvs[mn], 1)} %).")
        nn = [c for c, d in desc.items() if d["shapiro_p"] == d["shapiro_p"] and d["shapiro_p"] < 0.05]
        ok = [c for c, d in desc.items() if d["shapiro_p"] == d["shapiro_p"] and d["shapiro_p"] >= 0.05]
        if ok:
            hall.append("No se rechaza la normalidad (Shapiro-Wilk, α = 0.05) en: " + ", ".join(ok) + ".")
        if nn:
            hall.append("Se rechaza la normalidad en: " + ", ".join(nn) + "; para estas variables se sugieren estadísticos robustos o pruebas no paramétricas.")
        at = [f"{c} ({d['atipicos']})" for c, d in desc.items() if d["atipicos"]]
        if at:
            hall.append("Se detectaron valores atípicos en: " + ", ".join(at) + ".")
    for c in cual:
        txt, orden = L.categorias(df, c, tipos)
        tf = A.frecuencias_cualitativa(txt, orden)
        if len(tf) > 1 and tf["hi (%)"].max() > 50:
            r = tf.loc[tf["fi"].idxmax()]
            hall.append(f"En «{c}» predomina la categoría «{r['Categoría']}» ({I.num(r['hi (%)'], 1)} %).")
    if corr and corr[0]["p"] < 0.05:
        c = corr[0]
        hall.append(f"La relación lineal más intensa se observa entre «{c['x']}» y «{c['y']}» (r = {I.num(c['r'], 3)}; {I.fuerza_r(c['r'])}).")
    elif corr:
        hall.append("No se encontraron correlaciones lineales estadísticamente significativas entre las variables cuantitativas.")
    sg = [a for a in aso if a["p"] < 0.05]
    if sg:
        hall.append("Existe asociación significativa entre: " + "; ".join(f"«{a['a']}» y «{a['b']}»" for a in sg[:3]) + ".")
    cg = [c for c in comp if c["p"] < 0.05]
    if cg:
        hall.append("Se hallaron diferencias significativas entre grupos en: " + "; ".join(f"«{c['q']}» según «{c['g']}»" for c in cg[:3]) + ".")
    falt = [c for c in df.columns if df[c].isna().mean() > 0.1]
    if falt:
        hall.append("Presentan más de 10 % de datos faltantes: " + ", ".join(falt) + ".")
    R.vinetas(hall or ["No se identificaron hallazgos adicionales relevantes."])
    if texto_ia:
        R.h(f"{sec}.1 Análisis ampliado asistido por IA", 2)
        R.par("Texto redactado con asistencia de inteligencia artificial a partir de los resultados anteriores; "
              "debe ser revisado por el autor.", italic=True, size=10)
        for bloque in [b.strip() for b in texto_ia.split("\n\n") if b.strip()]:
            R.par(bloque)

    # ---------------------------------------------------------------- 6. Conclusiones
    sec += 1
    R.h(f"{sec}. Conclusiones y recomendaciones", 1)
    R.h(f"{sec}.1 Conclusiones", 2)
    concl = [f"Se organizaron {n} registros y {df.shape[1]} variables ({len(cuant)} cuantitativas y {len(cual)} cualitativas) en tablas depuradas y clasificadas por su escala de medición."]
    concl += hall[:5]
    if n < 30:
        concl.append(f"El tamaño de muestra (n = {n}) es reducido; los resultados inferenciales son exploratorios.")
    R.vinetas(concl)
    R.h(f"{sec}.2 Recomendaciones", 2)
    rec = ["Verificar en la fuente original los valores atípicos y los datos faltantes antes de tomar decisiones."]
    if cuant and any(d["shapiro_p"] == d["shapiro_p"] and d["shapiro_p"] < 0.05 for d in desc.values()):
        rec.append("Para variables sin distribución normal, utilizar la mediana y pruebas no paramétricas, o evaluar transformaciones (logarítmica, raíz cuadrada).")
    if n < 30:
        rec.append("Ampliar el tamaño de muestra para aumentar la potencia y la precisión de las estimaciones.")
    rec.append("Complementar el análisis con modelos multivariados (regresión múltiple, análisis de componentes principales) si el objetivo es explicativo o predictivo.")
    R.vinetas(rec)

    # ---------------------------------------------------------------- 7. Referencias
    sec += 1
    R.h(f"{sec}. Referencias", 1)
    for ref in REFERENCIAS:
        p = R.par(ref, markup=True, align="left")
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.first_line_indent = Cm(-1.0)

    # ---------------------------------------------------------------- Anexo
    if opc.get("anexo", True):
        R.salto()
        R.h("Anexo A. Datos organizados", 1)
        cols = list(df.columns)[:9]
        R.par(f"Se muestran hasta 60 registros y {len(cols)} variables. El conjunto completo se encuentra en el archivo Excel generado.", italic=True, size=10)
        R.tabla(df[cols].head(60), "Datos organizados (extracto)", nd=2, size=7.5)
    return R.bytes()
