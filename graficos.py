"""Gráficos estáticos (matplotlib) para pantalla e informe."""
import io
import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

import limpieza as L

PAL = ["#2E75B6", "#ED7D31", "#70AD47", "#FFC000", "#7B5EA7", "#C00000", "#17A2B8", "#8C8C8C", "#E377C2", "#8C564B"]
AZUL = PAL[0]
plt.rcParams.update({
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25,
    "axes.titleweight": "bold", "axes.titlesize": 11, "axes.labelsize": 9.5, "font.size": 9.5,
    "figure.dpi": 100, "savefig.bbox": "tight",
})


def _fig(w=7, h=4.2):
    return plt.subplots(figsize=(w, h))


def _s(df, c):
    return df[c].dropna().astype(float)


def _k(n):
    return max(1, math.ceil(1 + 3.322 * math.log10(max(n, 1))))


def png(fig, dpi=170) -> bytes:
    b = io.BytesIO()
    fig.savefig(b, format="png", dpi=dpi)
    plt.close(fig)
    return b.getvalue()


# ----------------------------------------------------------------- 1 variable cuantitativa
def hist(df, x, kde=False):
    s = _s(df, x)
    fig, ax = _fig()
    ax.hist(s, bins=_k(len(s)), color=AZUL, edgecolor="white", alpha=0.85, density=kde)
    if kde and s.nunique() > 1:
        xs = np.linspace(s.min(), s.max(), 200)
        ax.plot(xs, stats.gaussian_kde(s)(xs), color=PAL[1], lw=2, label="Densidad (KDE)")
    ax.axvline(s.mean(), color=PAL[5], ls="--", lw=1.5, label=f"Media = {s.mean():.2f}")
    ax.axvline(s.median(), color=PAL[2], ls=":", lw=1.8, label=f"Mediana = {s.median():.2f}")
    ax.set(title=f"Distribución de {x}", xlabel=x, ylabel="Densidad" if kde else "Frecuencia")
    ax.legend(frameon=False)
    return fig


def hist_caja(df, x):
    s = _s(df, x)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(7, 4.8), sharex=True, gridspec_kw={"height_ratios": [3, 1]})
    a1.hist(s, bins=_k(len(s)), color=AZUL, edgecolor="white", alpha=0.85)
    a1.axvline(s.mean(), color=PAL[5], ls="--", label=f"Media = {s.mean():.2f}")
    a1.axvline(s.median(), color=PAL[2], ls=":", lw=1.8, label=f"Mediana = {s.median():.2f}")
    a1.set(title=f"Histograma y diagrama de caja de {x}", ylabel="Frecuencia")
    a1.legend(frameon=False)
    a2.boxplot(s, vert=False, patch_artist=True, boxprops=dict(facecolor="#BDD7EE"), medianprops=dict(color=PAL[5]))
    a2.set(xlabel=x, yticks=[])
    fig.tight_layout()
    return fig


def caja(df, x):
    s = _s(df, x)
    fig, ax = _fig(5, 4.2)
    ax.boxplot(s, patch_artist=True, boxprops=dict(facecolor="#BDD7EE"), medianprops=dict(color=PAL[5]), widths=0.5)
    ax.set(title=f"Diagrama de caja de {x}", ylabel=x, xticks=[])
    return fig


def violin(df, x):
    s = _s(df, x)
    fig, ax = _fig(5, 4.2)
    p = ax.violinplot(s, showmedians=True, showextrema=True)
    for b in p["bodies"]:
        b.set_facecolor(AZUL)
        b.set_alpha(0.6)
    ax.set(title=f"Gráfico de violín de {x}", ylabel=x, xticks=[])
    return fig


def qq(df, x):
    s = _s(df, x)
    fig, ax = _fig(5.5, 4.5)
    stats.probplot(s, plot=ax)
    ax.get_lines()[0].set(color=AZUL, markersize=4)
    ax.get_lines()[1].set(color=PAL[5])
    ax.set(title=f"Gráfico Q-Q de normalidad: {x}", xlabel="Cuantiles teóricos", ylabel="Cuantiles observados")
    return fig


def ojiva(df, x):
    s = np.sort(_s(df, x).values)
    fig, ax = _fig()
    ax.plot(s, np.arange(1, len(s) + 1) / len(s) * 100, color=AZUL, lw=2)
    ax.set(title=f"Ojiva (frecuencia acumulada) de {x}", xlabel=x, ylabel="Porcentaje acumulado (%)")
    return fig


def poligono(df, x):
    s = _s(df, x)
    cuentas, bordes = np.histogram(s, bins=_k(len(s)))
    marcas = (bordes[:-1] + bordes[1:]) / 2
    fig, ax = _fig()
    ax.plot(np.r_[bordes[0], marcas, bordes[-1]], np.r_[0, cuentas, 0], marker="o", color=AZUL, lw=2)
    ax.fill_between(np.r_[bordes[0], marcas, bordes[-1]], np.r_[0, cuentas, 0], alpha=0.2, color=AZUL)
    ax.set(title=f"Polígono de frecuencias de {x}", xlabel=x, ylabel="Frecuencia")
    return fig


def linea(df, x):
    s = _s(df, x).reset_index(drop=True)
    fig, ax = _fig()
    ax.plot(s.index + 1, s.values, marker="o", ms=3, color=AZUL)
    ax.set(title=f"{x} según el orden de registro", xlabel="N.º de registro", ylabel=x)
    return fig


def area(df, x):
    s = _s(df, x).reset_index(drop=True)
    fig, ax = _fig()
    ax.fill_between(s.index + 1, s.values, color=AZUL, alpha=0.35)
    ax.plot(s.index + 1, s.values, color=AZUL)
    ax.set(title=f"Gráfico de áreas de {x}", xlabel="N.º de registro", ylabel=x)
    return fig


# ----------------------------------------------------------------- 1 variable cualitativa
def _conteo(df, c, tipos):
    txt, orden = L.categorias(df, c, tipos)
    vc = txt.value_counts()
    cats = [o for o in orden if o in vc.index]
    return cats, vc.reindex(cats).values


def barras(df, c, tipos, horizontal=False):
    cats, v = _conteo(df, c, tipos)
    fig, ax = _fig(7, max(3.5, 0.4 * len(cats) + 1.5) if horizontal else 4.2)
    colores = [PAL[i % len(PAL)] for i in range(len(cats))]
    if horizontal:
        b = ax.barh(cats[::-1], v[::-1], color=colores[::-1])
        ax.set_xlabel("Frecuencia")
    else:
        b = ax.bar(cats, v, color=colores)
        ax.set_ylabel("Frecuencia")
        if max(len(str(x)) for x in cats) > 8 or len(cats) > 6:
            plt.setp(ax.get_xticklabels(), rotation=35, ha="right")
    ax.bar_label(b, padding=2)
    ax.set_title(f"Distribución de {c}")
    ax.grid(False)
    return fig


def circular(df, c, tipos, dona=False):
    cats, v = _conteo(df, c, tipos)
    if len(cats) > 8:
        o = np.argsort(v)[::-1]
        cats = [cats[i] for i in o[:7]] + ["Otros"]
        v = np.r_[v[o[:7]], v[o[7:]].sum()]
    fig, ax = _fig(6, 4.6)
    ax.pie(v, labels=cats, autopct="%1.1f%%", startangle=90, counterclock=False, colors=PAL[:len(cats)],
           wedgeprops=dict(width=0.45 if dona else 1, edgecolor="white"), pctdistance=0.78 if dona else 0.6)
    ax.set_title(f"Composición de {c}")
    ax.axis("equal")
    ax.grid(False)
    return fig


def pareto(df, c, tipos):
    txt, _ = L.categorias(df, c, tipos)
    vc = txt.value_counts()
    acum = vc.cumsum() / vc.sum() * 100
    fig, ax = _fig()
    ax.bar(vc.index, vc.values, color=AZUL)
    ax.set(title=f"Diagrama de Pareto de {c}", ylabel="Frecuencia")
    ax.grid(False)
    if len(vc) > 6 or max(len(str(i)) for i in vc.index) > 8:
        plt.setp(ax.get_xticklabels(), rotation=35, ha="right")
    ax2 = ax.twinx()
    ax2.plot(vc.index, acum.values, color=PAL[1], marker="o")
    ax2.axhline(80, color="gray", ls="--", lw=1)
    ax2.set_ylim(0, 105)
    ax2.set_ylabel("Porcentaje acumulado (%)")
    ax2.spines["right"].set_visible(True)
    return fig


# ----------------------------------------------------------------- cuantitativa vs cualitativa
def _grupos(df, y, g, tipos, maxg=10):
    txt, orden = L.categorias(df, g, tipos)
    d = pd.DataFrame({"y": df[y].astype(float), "g": txt}).dropna()
    cats = [o for o in orden if o in set(d["g"])][:maxg]
    return d, cats


def caja_grupo(df, y, g, tipos):
    d, cats = _grupos(df, y, g, tipos)
    fig, ax = _fig(7, 4.4)
    bp = ax.boxplot([d.loc[d["g"] == c, "y"] for c in cats], tick_labels=cats, patch_artist=True,
                    medianprops=dict(color="black"))
    for p, col in zip(bp["boxes"], PAL):
        p.set_facecolor(col)
        p.set_alpha(0.65)
    ax.set(title=f"{y} según {g}", ylabel=y, xlabel=g)
    return fig


def violin_grupo(df, y, g, tipos):
    d, cats = _grupos(df, y, g, tipos)
    cats = [c for c in cats if (d["g"] == c).sum() >= 2]
    fig, ax = _fig(7, 4.4)
    p = ax.violinplot([d.loc[d["g"] == c, "y"] for c in cats], showmedians=True)
    for b, col in zip(p["bodies"], PAL):
        b.set_facecolor(col)
        b.set_alpha(0.6)
    ax.set_xticks(range(1, len(cats) + 1), cats)
    ax.set(title=f"{y} según {g} (violín)", ylabel=y, xlabel=g)
    return fig


def media_grupo(df, y, g, tipos):
    d, cats = _grupos(df, y, g, tipos)
    m = d.groupby("g")["y"].agg(["mean", "std"]).reindex(cats)
    fig, ax = _fig(7, 4.4)
    ax.bar(cats, m["mean"], yerr=m["std"].fillna(0), capsize=4, color=PAL[:len(cats)])
    ax.set(title=f"Promedio de {y} por {g} (± desviación estándar)", ylabel=f"Media de {y}", xlabel=g)
    ax.grid(False)
    return fig


def hist_grupo(df, y, g, tipos):
    d, cats = _grupos(df, y, g, tipos, maxg=5)
    fig, ax = _fig()
    bins = np.histogram_bin_edges(d["y"], bins=_k(len(d)))
    for c, col in zip(cats, PAL):
        ax.hist(d.loc[d["g"] == c, "y"], bins=bins, alpha=0.55, color=col, label=str(c), edgecolor="white")
    ax.set(title=f"Distribución de {y} por {g}", xlabel=y, ylabel="Frecuencia")
    ax.legend(title=g, frameon=False)
    return fig


# ----------------------------------------------------------------- cuantitativa vs cuantitativa
def dispersion(df, x, y, reg=False):
    d = df[[x, y]].dropna().astype(float)
    fig, ax = _fig(6.2, 4.6)
    ax.scatter(d[x], d[y], color=AZUL, alpha=0.75, edgecolor="white", s=45)
    t = f"{y} vs {x}"
    if reg and len(d) > 2 and d[x].nunique() > 1:
        r = stats.linregress(d[x], d[y])
        xs = np.linspace(d[x].min(), d[x].max(), 50)
        ax.plot(xs, r.intercept + r.slope * xs, color=PAL[5], lw=2,
                label=f"ŷ = {r.intercept:.3g} + {r.slope:.3g}x\nr = {r.rvalue:.3f}, R² = {r.rvalue ** 2:.3f}")
        ax.legend(frameon=False)
    ax.set(title=t, xlabel=x, ylabel=y)
    return fig


def burbuja(df, x, y, z):
    d = df[[x, y, z]].dropna().astype(float)
    tam = 40 + 500 * (d[z] - d[z].min()) / ((d[z].max() - d[z].min()) or 1)
    fig, ax = _fig(6.5, 4.8)
    sc = ax.scatter(d[x], d[y], s=tam, c=d[z], cmap="viridis", alpha=0.7, edgecolor="white")
    fig.colorbar(sc, label=z)
    ax.set(title=f"Gráfico de burbujas: {y} vs {x} (tamaño = {z})", xlabel=x, ylabel=y)
    return fig


# ----------------------------------------------------------------- cualitativa vs cualitativa
def _ct(df, a, b, tipos):
    ta, oa = L.categorias(df, a, tipos)
    tb, ob = L.categorias(df, b, tipos)
    ct = pd.crosstab(ta, tb)
    return ct.reindex(index=[o for o in oa if o in ct.index], columns=[o for o in ob if o in ct.columns])


def barras_cc(df, a, b, tipos, modo="group"):
    ct = _ct(df, a, b, tipos)
    if modo == "stack100":
        ct = ct.div(ct.sum(axis=1), axis=0) * 100
    fig, ax = _fig(7.2, 4.4)
    ct.plot(kind="bar", stacked=modo != "group", ax=ax, color=PAL[:ct.shape[1]], width=0.8, rot=0)
    ax.set(title=f"{a} según {b}", xlabel=a, ylabel="Porcentaje (%)" if modo == "stack100" else "Frecuencia")
    ax.legend(title=b, frameon=False, bbox_to_anchor=(1.01, 1), loc="upper left")
    ax.grid(False)
    if ct.shape[0] > 6:
        plt.setp(ax.get_xticklabels(), rotation=35, ha="right")
    return fig


def calor_cc(df, a, b, tipos):
    ct = _ct(df, a, b, tipos)
    fig, ax = _fig(6.2, 4.8)
    im = ax.imshow(ct.values, cmap="Blues")
    ax.set_xticks(range(ct.shape[1]), ct.columns, rotation=35, ha="right")
    ax.set_yticks(range(ct.shape[0]), ct.index)
    for i in range(ct.shape[0]):
        for j in range(ct.shape[1]):
            v = ct.values[i, j]
            ax.text(j, i, v, ha="center", va="center", color="white" if v > ct.values.max() / 2 else "black")
    fig.colorbar(im, label="Frecuencia")
    ax.set(title=f"Tabla de contingencia: {a} × {b}", xlabel=b, ylabel=a)
    ax.grid(False)
    return fig


# ----------------------------------------------------------------- varias variables
def calor_corr(df, cols, metodo="pearson"):
    c = df[cols].astype(float).corr(method=metodo)
    n = len(cols)
    fig, ax = _fig(min(10, 2 + 0.9 * n), min(8.5, 1.6 + 0.8 * n))
    im = ax.imshow(c.values, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(n), cols, rotation=40, ha="right")
    ax.set_yticks(range(n), cols)
    for i in range(n):
        for j in range(n):
            ax.text(j, i, f"{c.values[i, j]:.2f}", ha="center", va="center", fontsize=8,
                    color="white" if abs(c.values[i, j]) > 0.6 else "black")
    fig.colorbar(im, label=f"Coeficiente de {metodo.capitalize()}")
    ax.set_title(f"Matriz de correlación ({metodo.capitalize()})")
    ax.grid(False)
    return fig


def matriz_dispersion(df, cols):
    cols = cols[:6]
    d = df[cols].dropna().astype(float)
    k = len(cols)
    fig, axs = plt.subplots(k, k, figsize=(1.9 * k + 1, 1.9 * k + 1))
    for i, a in enumerate(cols):
        for j, b in enumerate(cols):
            ax = axs[i, j]
            ax.grid(False)
            if i == j:
                ax.hist(d[a], bins=_k(len(d)), color=AZUL, edgecolor="white")
            else:
                ax.scatter(d[b], d[a], s=8, color=AZUL, alpha=0.6)
            if j == 0:
                ax.set_ylabel(a, fontsize=7)
            if i == k - 1:
                ax.set_xlabel(b, fontsize=7)
            ax.tick_params(labelsize=6)
    fig.suptitle("Matriz de dispersión", fontweight="bold")
    fig.tight_layout()
    return fig


def cajas_multi(df, cols):
    d = df[cols].astype(float)
    z = (d - d.mean()) / d.std(ddof=1)
    fig, ax = _fig(7.5, 4.4)
    bp = ax.boxplot([z[c].dropna() for c in cols], tick_labels=cols, patch_artist=True, medianprops=dict(color="black"))
    for p, col in zip(bp["boxes"], PAL):
        p.set_facecolor(col)
        p.set_alpha(0.65)
    ax.set(title="Comparación de variables (valores estandarizados z)", ylabel="Puntaje z")
    plt.setp(ax.get_xticklabels(), rotation=25, ha="right")
    return fig


def lineas_multi(df, cols):
    fig, ax = _fig(7.5, 4.4)
    for c, col in zip(cols, PAL):
        s = df[c].astype(float).reset_index(drop=True)
        ax.plot(s.index + 1, s.values, label=c, color=col, lw=1.6)
    ax.set(title="Variables según el orden de registro", xlabel="N.º de registro", ylabel="Valor")
    ax.legend(frameon=False)
    return fig


def serie_tiempo(df, f, y):
    d = df[[f, y]].dropna().sort_values(f)
    fig, ax = _fig(7.5, 4.2)
    ax.plot(d[f], d[y].astype(float), marker="o", ms=3, color=AZUL)
    ax.set(title=f"{y} a lo largo del tiempo", xlabel=f, ylabel=y)
    fig.autofmt_xdate()
    return fig


# ----------------------------------------------------------------- registro para la interfaz
# firma: q = 1 cuantitativa; c = 1 cualitativa; qc = cuantitativa + cualitativa; qq = dos cuantitativas;
# qqq = tres cuantitativas; cc = dos cualitativas; mq = varias cuantitativas; tq = fecha + cuantitativa
REGISTRO = {
    "Histograma": ("q", lambda df, t, x: hist(df, x)),
    "Histograma con curva de densidad": ("q", lambda df, t, x: hist(df, x, kde=True)),
    "Histograma + diagrama de caja": ("q", lambda df, t, x: hist_caja(df, x)),
    "Diagrama de caja (boxplot)": ("q", lambda df, t, x: caja(df, x)),
    "Gráfico de violín": ("q", lambda df, t, x: violin(df, x)),
    "Gráfico Q-Q (normalidad)": ("q", lambda df, t, x: qq(df, x)),
    "Ojiva (frecuencia acumulada)": ("q", lambda df, t, x: ojiva(df, x)),
    "Polígono de frecuencias": ("q", lambda df, t, x: poligono(df, x)),
    "Líneas por registro": ("q", lambda df, t, x: linea(df, x)),
    "Áreas por registro": ("q", lambda df, t, x: area(df, x)),
    "Barras": ("c", lambda df, t, x: barras(df, x, t)),
    "Barras horizontales": ("c", lambda df, t, x: barras(df, x, t, True)),
    "Circular (pastel)": ("c", lambda df, t, x: circular(df, x, t)),
    "Anillo (dona)": ("c", lambda df, t, x: circular(df, x, t, True)),
    "Diagrama de Pareto": ("c", lambda df, t, x: pareto(df, x, t)),
    "Cajas por grupo": ("qc", lambda df, t, y, g: caja_grupo(df, y, g, t)),
    "Violín por grupo": ("qc", lambda df, t, y, g: violin_grupo(df, y, g, t)),
    "Promedios por grupo (± DE)": ("qc", lambda df, t, y, g: media_grupo(df, y, g, t)),
    "Histogramas superpuestos por grupo": ("qc", lambda df, t, y, g: hist_grupo(df, y, g, t)),
    "Dispersión": ("qq", lambda df, t, x, y: dispersion(df, x, y)),
    "Dispersión con recta de regresión": ("qq", lambda df, t, x, y: dispersion(df, x, y, True)),
    "Burbujas (3 variables)": ("qqq", lambda df, t, x, y, z: burbuja(df, x, y, z)),
    "Barras agrupadas": ("cc", lambda df, t, a, b: barras_cc(df, a, b, t, "group")),
    "Barras apiladas": ("cc", lambda df, t, a, b: barras_cc(df, a, b, t, "stack")),
    "Barras apiladas 100 %": ("cc", lambda df, t, a, b: barras_cc(df, a, b, t, "stack100")),
    "Mapa de calor (contingencia)": ("cc", lambda df, t, a, b: calor_cc(df, a, b, t)),
    "Mapa de calor de correlación (Pearson)": ("mq", lambda df, t, cols: calor_corr(df, cols)),
    "Mapa de calor de correlación (Spearman)": ("mq", lambda df, t, cols: calor_corr(df, cols, "spearman")),
    "Matriz de dispersión": ("mq", lambda df, t, cols: matriz_dispersion(df, cols)),
    "Cajas comparativas (estandarizadas)": ("mq", lambda df, t, cols: cajas_multi(df, cols)),
    "Líneas múltiples": ("mq", lambda df, t, cols: lineas_multi(df, cols)),
    "Serie de tiempo": ("tq", lambda df, t, f, y: serie_tiempo(df, f, y)),
}
