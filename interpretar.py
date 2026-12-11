"""Redacción automática (reglas) de las interpretaciones del informe."""
import math

ALFA = 0.05


def num(x, nd=2):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    if abs(x) >= 1000:
        return f"{x:,.1f}"
    return f"{x:.{nd}f}"


def pval(p):
    if p is None or (isinstance(p, float) and math.isnan(p)):
        return "p = —"
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def _u(unidad):
    return f" {unidad}" if unidad else ""


def nivel_cv(cv):
    if math.isnan(cv):
        return None
    return "baja (datos homogéneos)" if cv < 15 else "moderada" if cv < 30 else "alta (datos heterogéneos)"


def forma(g1):
    if math.isnan(g1):
        return None
    if abs(g1) < 0.5:
        return "aproximadamente simétrica"
    return "asimétrica positiva (cola hacia valores altos)" if g1 > 0 else "asimétrica negativa (cola hacia valores bajos)"


def apuntamiento(g2):
    if math.isnan(g2):
        return None
    return "leptocúrtica (más concentrada que la normal)" if g2 > 1 else "platicúrtica (más aplanada que la normal)" if g2 < -1 else "mesocúrtica (similar a la normal)"


def interp_cuantitativa(nombre, d, unidad="", tabla_int=None):
    if d.get("n", 0) == 0:
        return f"La variable {nombre} no tiene datos válidos."
    u = _u(unidad)
    t = [f"Para la variable «{nombre}» se analizaron n = {d['n']} observaciones. La media aritmética fue "
         f"{num(d['media'])}{u} y la mediana {num(d['mediana'])}{u}; los valores oscilan entre {num(d['min'])} y "
         f"{num(d['max'])}{u} (rango = {num(d['rango'])})."]
    if not math.isnan(d["desv"]):
        t.append(f"La desviación estándar muestral es s = {num(d['desv'])}{u}, con un coeficiente de variación "
                 f"CV = {num(d['cv'], 1)} %, lo que indica una dispersión relativa {nivel_cv(d['cv']) or 'no evaluable'}.")
    if not math.isnan(d["media"]) and d["mediana"] != 0 and abs(d["media"] - d["mediana"]) / abs(d["mediana"]) > 0.1:
        t.append("La diferencia apreciable entre la media y la mediana sugiere influencia de valores extremos o asimetría; "
                 "en tal caso la mediana describe mejor el valor típico.")
    f = forma(d["asimetria"])
    if f:
        extra = f" y {apuntamiento(d['curtosis'])}" if apuntamiento(d["curtosis"]) else ""
        t.append(f"El coeficiente de asimetría g1 = {num(d['asimetria'])} indica una distribución {f}{extra} "
                 f"(g2 = {num(d['curtosis'])}).")
    if d["atipicos"]:
        t.append(f"Según el criterio de Tukey (límites {num(d['li'])} y {num(d['ls'])}) se identificaron "
                 f"{d['atipicos']} valor(es) atípico(s), que conviene verificar antes de aplicar técnicas sensibles a extremos.")
    else:
        t.append("No se detectaron valores atípicos con el criterio de Tukey (1.5·RIC).")
    if not math.isnan(d.get("shapiro_p", float("nan"))):
        if d["shapiro_p"] > ALFA:
            t.append(f"La prueba de Shapiro-Wilk (W = {num(d['shapiro_w'], 3)}, {pval(d['shapiro_p'])}) no rechaza la "
                     f"hipótesis de normalidad al nivel α = {ALFA}, por lo que son admisibles técnicas paramétricas.")
        else:
            t.append(f"La prueba de Shapiro-Wilk (W = {num(d['shapiro_w'], 3)}, {pval(d['shapiro_p'])}) rechaza la "
                     f"normalidad al nivel α = {ALFA}; se recomienda emplear estadísticos robustos (mediana, RIC) o pruebas no paramétricas.")
    if not math.isnan(d["ic_inf"]):
        t.append(f"Con 95 % de confianza, la media poblacional se encuentra entre {num(d['ic_inf'])} y {num(d['ic_sup'])}{u}.")
    if tabla_int is not None and len(tabla_int) > 1:
        i = tabla_int["fi"].idxmax()
        col = "Intervalo" if "Intervalo" in tabla_int.columns else "Valor"
        t.append(f"La mayor concentración ocurre en {tabla_int.loc[i, col]}, que agrupa el {num(tabla_int.loc[i, 'hi (%)'], 1)} % de los datos.")
    return " ".join(t)


def interp_cualitativa(nombre, tabla, ordinal=False):
    if tabla.empty:
        return f"La variable {nombre} no tiene datos válidos."
    n = int(tabla["fi"].sum())
    top = tabla.loc[tabla["fi"].idxmax()]
    low = tabla.loc[tabla["fi"].idxmin()]
    t = [f"La variable «{nombre}» posee {len(tabla)} categorías en n = {n} registros. La categoría modal es "
         f"«{top['Categoría']}» con {int(top['fi'])} casos ({num(top['hi (%)'], 1)} %)"]
    if len(tabla) > 1:
        t[0] += f", mientras que «{low['Categoría']}» es la menos frecuente ({num(low['hi (%)'], 1)} %)."
    else:
        t[0] += "."
    if top["hi (%)"] > 50 and len(tabla) > 1:
        t.append("Existe predominio de una categoría (más de la mitad de las observaciones).")
    elif len(tabla) > 2 and top["hi (%)"] - low["hi (%)"] < 15:
        t.append("La distribución es relativamente equilibrada entre categorías.")
    if ordinal:
        mitad = tabla[tabla["Hi (%)"] >= 50].iloc[0]
        t.append(f"Al tratarse de una escala ordinal, la categoría mediana es «{mitad['Categoría']}» "
                 f"(la frecuencia acumulada alcanza {num(mitad['Hi (%)'], 1)} % en ese nivel).")
    return " ".join(t)


def fuerza_r(r):
    a = abs(r)
    return "nula o despreciable" if a < 0.1 else "débil" if a < 0.3 else "moderada" if a < 0.5 else "fuerte" if a < 0.7 else "muy fuerte"


def interp_correlacion(c):
    sig = c["p"] < ALFA
    sentido = "positiva (directa)" if c["r"] > 0 else "negativa (inversa)"
    t = (f"Entre «{c['x']}» y «{c['y']}» (n = {c['n']}) el coeficiente de Pearson es r = {num(c['r'], 3)} ({pval(c['p'])}), "
         f"correlación {fuerza_r(c['r'])} y {sentido}; "
         f"{'estadísticamente significativa' if sig else 'no significativa'} al nivel α = {ALFA}. "
         f"El coeficiente de determinación r² = {num(c['r2'], 3)} indica que {num(c['r2'] * 100, 1)} % de la variabilidad de una variable se asocia linealmente con la otra. "
         f"El coeficiente de Spearman (ρ = {num(c['rho'], 3)}, {pval(c['p_rho'])}) {'confirma' if (c['p_rho'] < ALFA) == sig else 'difiere de'} este resultado.")
    if sig:
        t += (f" La recta ajustada es ŷ = {num(c['intercepto'], 3)} {'+' if c['pendiente'] >= 0 else '−'} "
              f"{num(abs(c['pendiente']), 3)}·x; por cada unidad que aumenta «{c['x']}», «{c['y']}» "
              f"{'aumenta' if c['pendiente'] > 0 else 'disminuye'} en promedio {num(abs(c['pendiente']), 3)} unidades. "
              "Una correlación significativa no implica causalidad.")
    return t


def fuerza_v(v):
    return "despreciable" if v < 0.1 else "débil" if v < 0.3 else "moderada" if v < 0.5 else "fuerte"


def interp_asociacion(a):
    sig = a["p"] < ALFA
    t = (f"Entre «{a['a']}» y «{a['b']}» (n = {a['n']}) la prueba χ² de independencia arrojó χ²({a['gl']}) = {num(a['chi2'])}, "
         f"{pval(a['p'])}: {'se rechaza' if sig else 'no se rechaza'} la hipótesis de independencia al nivel α = {ALFA}. "
         f"La V de Cramér = {num(a['v'], 3)} indica una asociación {fuerza_v(a['v'])}.")
    if a["bajo5"] > 0.2:
        t += " Advertencia: más del 20 % de las frecuencias esperadas son menores que 5, por lo que el resultado debe tomarse con cautela."
    return t


def interp_comparacion(c):
    sig = c["p"] < ALFA
    r = c["resumen"]
    mayor, menor = r["mean"].idxmax(), r["mean"].idxmin()
    t = (f"Al comparar «{c['q']}» según «{c['g']}» ({c['k']} grupos, N = {c['n']}), el ANOVA de un factor dio F = {num(c['f'])}, "
         f"{pval(c['p'])}; la prueba no paramétrica de Kruskal-Wallis dio H = {num(c['h'])}, {pval(c['p_h'])}. "
         f"{'Existen diferencias estadísticamente significativas entre grupos' if sig else 'No se evidencian diferencias significativas entre grupos'} "
         f"(η² = {num(c['eta2'], 3)}, es decir, {num(c['eta2'] * 100, 1)} % de la variabilidad se explica por el grupo).")
    if sig:
        t += f" El promedio más alto corresponde a «{mayor}» ({num(r.loc[mayor, 'mean'])}) y el más bajo a «{menor}» ({num(r.loc[menor, 'mean'])})."
    return t
