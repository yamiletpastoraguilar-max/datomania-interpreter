"""Excel con los datos organizados (todas las tablas en hojas separadas)."""
from io import BytesIO

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

import analisis as A
import limpieza as L


def _formato(ws, ancho_max=45):
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E78")
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for i, col in enumerate(ws.columns, start=1):
        largo = max((len(str(c.value)) for c in col if c.value is not None), default=8)
        ws.column_dimensions[get_column_letter(i)].width = min(max(10, largo + 2), ancho_max)
    ws.freeze_panes = "A2"
    if ws.max_row > 1:
        ws.auto_filter.ref = ws.dimensions


def excel_organizado(df: pd.DataFrame, tipos: dict, unidades: dict) -> bytes:
    cuant, cual, fechas = L.columnas_por_tipo(df, tipos)
    dic = pd.DataFrame({
        "Variable": df.columns,
        "Tipo": [tipos.get(c, "") for c in df.columns],
        "Unidad": [unidades.get(c, "") for c in df.columns],
        "Valores válidos": [int(df[c].notna().sum()) for c in df.columns],
        "Faltantes": [int(df[c].isna().sum()) for c in df.columns],
        "Valores distintos": [int(df[c].nunique()) for c in df.columns],
    })
    hojas = {"Datos organizados": df, "Cuantitativas": df[cuant], "Cualitativas": df[cual],
             "Diccionario de variables": dic}
    if cuant:
        hojas["Estadísticos descriptivos"] = A.tabla_descriptivos(df, cuant).reset_index(names="Variable")
    out = BytesIO()
    with pd.ExcelWriter(out, engine="openpyxl") as w:
        for nombre, t in hojas.items():
            t.to_excel(w, sheet_name=nombre[:31], index=False)
            _formato(w.sheets[nombre[:31]])
        fila = 0
        for c in cual:
            txt, orden = L.categorias(df, c, tipos)
            tf = A.frecuencias_cualitativa(txt, orden)
            tf.insert(0, "Variable", c)
            tf.to_excel(w, sheet_name="Frecuencias cualitativas", index=False, startrow=fila, header=fila == 0)
            fila += len(tf) + (1 if fila else 2)
        if cual:
            _formato(w.sheets["Frecuencias cualitativas"])
    return out.getvalue()
