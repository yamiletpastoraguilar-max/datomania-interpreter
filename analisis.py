"""Estadística descriptiva e inferencial básica."""
import math
from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats

import limpieza as L


def descriptivos(s: pd.Series) -> dict:
    s = s.dropna().astype(float)
    n = len(s)
    d = {"n": n}
    if n == 0:
        return d
    media = s.mean()
    sd = s.std(ddof=1) if n > 1 else float("nan")
    q1, med, q3 = s.quantile([0.25, 0.5, 0.75])
    vc = s.value_counts()
    iqr = q3 - q1
    li, ls = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    d.update(
        media=media, mediana=med, moda=(vc.index[0] if len(vc) and vc.iloc[0] > 1 else float("nan")),
        desv=sd, varianza=sd ** 2 if n > 1 else float("nan"),
        cv=(sd / abs(media) * 100) if n > 1 and media != 0 else float("nan"),
        min=s.min(), q1=q1, q3=q3, max=s.max(), rango=s.max() - s.min(), iqr=iqr,
        asimetria=stats.skew(s, bias=False) if n > 2 and sd > 0 else float("nan"),
        curtosis=stats.kurtosis(s, bias=False) if n > 3 and sd > 0 else float("nan"),
        ee=sd / math.sqrt(n) if n > 1 else float("nan"),
        li=li, ls=ls, atipicos=int(((s < li) | (s > ls)).sum()),
    )
    if n > 1 and sd > 0:
        d["ic_inf"], d["ic_sup"] = stats.t.interval(0.95, n - 1, loc=media, scale=sd / math.sqrt(n))
    else:
        d["ic_inf"] = d["ic_sup"] = float("nan")
    if 3 <= n <= 5000 and s.nunique() > 2:
        w, p = stats.shapiro(s)
        d["shapiro_w"], d["shapiro_p"] = w, p
    else:
        d["shapiro_w"] = d["shapiro_p"] = float("nan")
    return d


ETQ_DESC = {
    "n": "n", "media": "Media", "mediana": "Mediana", "moda": "Moda", "desv": "Desv. estándar",
    "varianza": "Varianza", "cv": "CV (%)", "min": "Mínimo", "q1": "Q1", "q3": "Q3", "max": "Máximo",
    "rango": "Rango", "iqr": "RIC", "asimetria": "Asimetría (g1)", "curtosis": "Curtosis (g2)",
    "ee": "Error estándar", "ic_inf": "IC95% inf.", "ic_sup": "IC95% sup.", "atipicos": "Atípicos",
    "shapiro_p": "Shapiro-Wilk (p)",
}


def tabla_descriptivos(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    filas = {}
    for c in cols:
        d = descriptivos(df[c])
        filas[c] = {ETQ_DESC[k]: d.get(k, float("nan")) for k in ETQ_DESC}
    return pd.DataFrame(filas).T.round(3)


def frecuencias_cualitativa(txt: pd.Series, orden: list) -> pd.DataFrame:
    vc = txt.value_counts()
    cats = [c for c in orden if c in vc.index]
    fi = vc.reindex(cats).astype(int)
    n = int(fi.sum())
    t = pd.DataFrame({"Categoría": cats, "fi": fi.values})
    t["hi (%)"] = (t["fi"] / n * 100).round(2)
    t["Fi"] = t["fi"].cumsum()
    t["Hi (%)"] = t["hi (%)"].cumsum().round(2)
    return t


def _f(x):
    return f"{x:.4g}" if abs(x) < 1e5 else f"{x:.3e}"


def frecuencias_intervalos(s: pd.Series, discreta: bool = False):
    """Tabla por intervalos (regla de Sturges) o por valores si es discreta con pocos valores."""
    s = s.dropna().astype(float)
    n = len(s)
    if n == 0:
        return pd.DataFrame(), 0, 0
    if discreta and s.nunique() <= 12:
        vc = s.value_counts().sort_index()
        t = pd.DataFrame({"Valor": [_f(v) for v in vc.index], "fi": vc.values})
        k, amp = len(vc), 1
    else:
        k = max(1, math.ceil(1 + 3.322 * math.log10(n)))
        lo, hi = s.min(), s.max()
        if hi == lo:
            k, amp, edges = 1, 0, np.array([lo, lo + 1])
        else:
            amp = (hi - lo) / k
            edges = np.linspace(lo, hi, k + 1)
        cuentas, _ = np.histogram(s, bins=edges)
        etiquetas = [f"[{_f(edges[i])} – {_f(edges[i + 1])}{']' if i == k - 1 else ')'}" for i in range(len(cuentas))]
        t = pd.DataFrame({"Intervalo": etiquetas,
                          "xi (marca)": [_f((edges[i] + edges[i + 1]) / 2) for i in range(len(cuentas))],
                          "fi": cuentas})
    t["hi (%)"] = (t["fi"] / n * 100).round(2)
    t["Fi"] = t["fi"].cumsum()
    t["Hi (%)"] = t["hi (%)"].cumsum().round(2)
    return t, k, amp


def pares_correlacion(df: pd.DataFrame, cols: list[str], limite: int = 15) -> list[dict]:
    out = []
    for a, b in combinations(cols, 2):
        d = df[[a, b]].dropna().astype(float)
        if len(d) < 3 or d[a].nunique() < 2 or d[b].nunique() < 2:
            continue
        r, p = stats.pearsonr(d[a], d[b])
        rho, pr = stats.spearmanr(d[a], d[b])
        reg = stats.linregress(d[a], d[b])
        out.append(dict(x=a, y=b, n=len(d), r=r, p=p, rho=rho, p_rho=pr, r2=r ** 2,
                        pendiente=reg.slope, intercepto=reg.intercept))
    out.sort(key=lambda z: -abs(z["r"]))
    return out[:limite]


def matriz_correlacion(df: pd.DataFrame, cols: list[str], metodo="pearson") -> pd.DataFrame:
    return df[cols].astype(float).corr(method=metodo).round(3)


def asociaciones(df: pd.DataFrame, cols: list[str], tipos: dict, limite: int = 10) -> list[dict]:
    out = []
    cats = {c: L.categorias(df, c, tipos)[0] for c in cols}
    for a, b in combinations(cols, 2):
        d = pd.DataFrame({a: cats[a], b: cats[b]}).dropna()
        if len(d) < 10 or not (2 <= d[a].nunique() <= 10 and 2 <= d[b].nunique() <= 10):
            continue
        ct = pd.crosstab(d[a], d[b])
        if ct.shape[0] < 2 or ct.shape[1] < 2:
            continue
        chi2, p, dof, esp = stats.chi2_contingency(ct)
        v = math.sqrt(chi2 / (len(d) * (min(ct.shape) - 1)))
        out.append(dict(a=a, b=b, n=len(d), chi2=chi2, p=p, gl=dof, v=v,
                        bajo5=float((esp < 5).mean()), tabla=ct))
    out.sort(key=lambda z: -z["v"])
    return out[:limite]


def comparaciones(df: pd.DataFrame, cuant: list[str], cual: list[str], tipos: dict, limite: int = 10) -> list[dict]:
    out = []
    cats = {c: L.categorias(df, c, tipos)[0] for c in cual}
    for q in cuant:
        for g in cual:
            d = pd.DataFrame({"y": df[q].astype(float), "g": cats[g]}).dropna()
            conteo = d["g"].value_counts()
            d = d[d["g"].isin(conteo[conteo >= 3].index)]
            grupos = [x["y"].values for _, x in d.groupby("g")]
            if not (2 <= len(grupos) <= 8) or d["y"].nunique() < 2:
                continue
            f, p = stats.f_oneway(*grupos)
            h, ph = stats.kruskal(*grupos)
            gm = d["y"].mean()
            ssb = sum(len(x) * (x.mean() - gm) ** 2 for x in grupos)
            sst = ((d["y"] - gm) ** 2).sum()
            res = d.groupby("g")["y"].agg(["count", "mean", "std"]).round(3)
            out.append(dict(q=q, g=g, k=len(grupos), n=len(d), f=f, p=p, h=h, p_h=ph,
                            eta2=ssb / sst if sst else float("nan"), resumen=res))
    out.sort(key=lambda z: z["p"])
    return out[:limite]
